"""Performance and concurrency tests for M05 Environmental Monitoring."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from sqlalchemy import event, select

from app.models.device import Device, RobotDeviceAssociation
from app.models.environment import EnvironmentReading
from app.models.robot import Robot, RobotUserAssignment
from app.models.user import User
from app.permissions.dependencies import AuthContext
from app.services import dashboard_service, environment_service
from tests.conftest import PASSWORD, auth_headers, login


def _context(session, username: str) -> AuthContext:
    user = session.scalars(select(User).where(User.username == username)).one()
    role = user.role_links[0].role
    return AuthContext(
        user=user,
        session=None,  # type: ignore[arg-type]
        role=role,
        permissions=set(role.permission_names),
        claims={},
    )


def _add_device_with_env(
    session,
    index: int,
    *,
    viewer_id: int | None = None,
    readings: int = 1,
) -> Device:
    robot = Robot(
        robot_uid=f"rb-envperf-{index:04d}", name=f"Env Perf Rover {index}"
    )
    session.add(robot)
    session.flush()
    device = Device(
        device_id=f"dev-envperf-{index:04d}", name=f"Env Perf Node {index}"
    )
    session.add(device)
    session.flush()
    session.add(RobotDeviceAssociation(robot_id=robot.id, device_id=device.id))
    if viewer_id is not None:
        session.add(RobotUserAssignment(robot_id=robot.id, user_id=viewer_id))
    base = datetime.now(timezone.utc) - timedelta(minutes=5)
    for offset in range(readings):
        session.add(
            EnvironmentReading(
                device_id=device.id,
                message_id=f"msg-envperf-{index:04d}-{offset:04d}",
                schema_version="1",
                recorded_at=base + timedelta(seconds=offset),
                received_at=base + timedelta(seconds=offset),
                source="measured",
                temperature_c=25.0 + (offset % 10),
                humidity_percent=60.0,
                rain_status="dry",
            )
        )
    return device


def _count_queries(db_factory, username: str, call) -> tuple[int, object]:
    count = 0

    def before_execute(_conn, _cursor, statement, _parameters, _context, _many):
        nonlocal count
        if statement.lstrip().upper().startswith("SELECT"):
            count += 1

    with db_factory() as session:
        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", before_execute)
        try:
            ctx = _context(session, username)
            result = call(session, ctx)
        finally:
            event.remove(engine, "before_cursor_execute", before_execute)
    return count, result


def test_environment_query_count_does_not_grow_with_rows(db_factory, seed_users):
    viewer_id = seed_users["viewer"]["id"]
    with db_factory() as session:
        device = _add_device_with_env(session, 0, viewer_id=viewer_id, readings=1)
        session.commit()
        device_id = device.device_id
    calls = {
        "latest": lambda db, ctx: environment_service.list_latest_readings(
            db, actor=ctx.user, limit=100, offset=0
        ),
        "history": lambda db, ctx: environment_service.get_device_history(
            db,
            actor=ctx.user,
            device_id=device_id,
            recorded_from=None,
            recorded_to=None,
            limit=100,
            offset=0,
        ),
        "overview": lambda db, ctx: dashboard_service.get_environment_overview(
            db, ctx=ctx
        ),
    }
    baseline: dict[tuple[str, str], int] = {}
    for username in ("adminuser", "vieweruser"):
        for name, call in calls.items():
            query_count, result = _count_queries(db_factory, username, call)
            baseline[(username, name)] = query_count
            if name == "latest":
                assert result.total == 1
            elif name == "history":
                assert result.total == 1
            else:
                assert result.total == 1

    with db_factory() as session:
        for index in range(1, 26):
            _add_device_with_env(session, index, viewer_id=viewer_id, readings=10)
        session.commit()
    for username in ("adminuser", "vieweruser"):
        for name, call in calls.items():
            query_count, result = _count_queries(db_factory, username, call)
            assert query_count == baseline[(username, name)], (
                username,
                name,
                baseline[(username, name)],
                query_count,
            )
            assert query_count <= 15, (username, name, query_count)
            if name == "latest":
                assert result.total == 26
                assert len(result.items) <= 100
            elif name == "history":
                assert result.total == 1
            else:
                assert result.total == 26


def test_environment_pagination_caps_apply(client, seed_users):
    login_response = login(client, "adminuser")
    assert login_response.status_code == 200
    admin = auth_headers(login_response.json()["access_token"])
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": "Cap Env Node", "current_password": PASSWORD},
    ).json()
    latest = client.get("/api/v1/environment/latest?limit=100&offset=0", headers=admin)
    assert latest.status_code == 200, latest.text
    assert latest.json()["limit"] == 100
    history = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=100&offset=0",
        headers=admin,
    )
    assert history.status_code == 200, history.text
    assert history.json()["limit"] == 100
    for path in (
        "/api/v1/environment/latest",
        f"/api/v1/devices/{device['device_id']}/environment/readings",
    ):
        for bad in (f"{path}?limit=0", f"{path}?limit=101", f"{path}?offset=-1"):
            assert client.get(bad, headers=admin).status_code == 422, bad


def test_concurrent_environment_reads_are_consistent(db_factory, seed_users):
    viewer_id = seed_users["viewer"]["id"]
    with db_factory() as session:
        for index in range(10):
            _add_device_with_env(
                session, 100 + index, viewer_id=viewer_id, readings=5
            )
        session.commit()

    def worker(_index: int):
        with db_factory() as session:
            ctx = _context(session, "vieweruser")
            latest = environment_service.list_latest_readings(
                session, actor=ctx.user, limit=100, offset=0
            )
            first = latest.items[0]
            history = environment_service.get_device_history(
                session,
                actor=ctx.user,
                device_id=first.device_id,
                recorded_from=None,
                recorded_to=None,
                limit=100,
                offset=0,
            )
            overview = dashboard_service.get_environment_overview(
                session, ctx=ctx
            )
            return (
                latest.total,
                len(latest.items),
                history.total,
                overview.total,
                first.freshness_status,
            )

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker, range(12)))
    assert len(set(results)) == 1, results
    assert results[0] == (10, 10, 5, 10, "stale")
