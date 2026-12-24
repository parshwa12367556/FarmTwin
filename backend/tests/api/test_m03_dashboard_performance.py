"""Performance and concurrency tests for M03 Main Dashboard."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import event, select

from app.database.base import utcnow
from app.models.device import Device, RobotDeviceAssociation
from app.models.robot import Robot, RobotUserAssignment
from app.models.user import User
from app.permissions.dependencies import AuthContext
from app.services import audit_service, dashboard_service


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


def _add_robot_with_device(
    session, index: int, *, viewer_id: int | None = None
) -> None:
    robot = Robot(robot_uid=f"rb-perf-{index:04d}", name=f"Perf Rover {index}")
    session.add(robot)
    session.flush()
    device = Device(
        device_id=f"dev-perf-{index:04d}",
        name=f"Perf Node {index}",
        last_seen_at=utcnow(),
    )
    session.add(device)
    session.flush()
    session.add(RobotDeviceAssociation(robot_id=robot.id, device_id=device.id))
    if viewer_id is not None:
        session.add(RobotUserAssignment(robot_id=robot.id, user_id=viewer_id))
    audit_service.record_event(
        session,
        "robot_registered",
        metadata={"robot_uid": robot.robot_uid},
    )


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


def test_overview_query_count_does_not_grow_with_rows(db_factory, seed_users):
    viewer_id = seed_users["viewer"]["id"]
    with db_factory() as session:
        _add_robot_with_device(session, 0, viewer_id=viewer_id)
        session.commit()

    calls = {
        "summary": lambda db, ctx: dashboard_service.get_summary(db, ctx=ctx),
        "robots": lambda db, ctx: dashboard_service.list_robot_overview(
            db, ctx=ctx, limit=100, offset=0
        ),
        "devices": lambda db, ctx: dashboard_service.list_device_overview(
            db, ctx=ctx, limit=100, offset=0
        ),
        "activities": lambda db, ctx: dashboard_service.list_recent_activities(
            db, ctx=ctx, limit=100, offset=0
        ),
    }
    baseline: dict[tuple[str, str], int] = {}
    for username in ("adminuser", "vieweruser"):
        for name, call in calls.items():
            query_count, result = _count_queries(db_factory, username, call)
            baseline[(username, name)] = query_count
            if name == "summary":
                assert result.counts.robots_total == 1
            elif name in ("robots", "devices"):
                assert result.total == 1
            else:
                assert result.total == 1

    with db_factory() as session:
        for index in range(1, 26):
            _add_robot_with_device(session, index, viewer_id=viewer_id)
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
            if name == "summary":
                assert result.counts.robots_total == 26
                assert result.counts.devices_total == 26
            elif name in ("robots", "devices"):
                assert result.total == 26
                assert len(result.items) <= 100
            else:
                assert result.total == 26


def test_pagination_caps_apply(client, seed_users):
    from tests.conftest import PASSWORD, auth_headers, login

    login_response = login(client, "adminuser")
    assert login_response.status_code == 200
    admin = auth_headers(login_response.json()["access_token"])
    for index in range(3):
        robot = client.post(
            "/api/v1/robots",
            headers=admin,
            json={"name": f"Cap Rover {index}", "current_password": PASSWORD},
        ).json()
        device = client.post(
            "/api/v1/devices",
            headers=admin,
            json={
                "name": f"Cap Node {index}",
                "robot_uid": robot["robot_uid"],
                "current_password": PASSWORD,
            },
        ).json()
        assert device["device_id"]
    for path in (
        "/api/v1/dashboard/robot-overview",
        "/api/v1/dashboard/device-overview",
        "/api/v1/dashboard/recent-activities",
        "/api/v1/dashboard/alerts-overview",
    ):
        capped = client.get(f"{path}?limit=100&offset=0", headers=admin)
        assert capped.status_code == 200, (path, capped.text)
        assert capped.json()["limit"] == 100
        for bad in (f"{path}?limit=0", f"{path}?limit=101", f"{path}?offset=-1"):
            assert client.get(bad, headers=admin).status_code == 422, bad


def test_concurrent_dashboard_reads_are_consistent(db_factory, seed_users):
    viewer_id = seed_users["viewer"]["id"]
    with db_factory() as session:
        for index in range(10):
            _add_robot_with_device(session, 100 + index, viewer_id=viewer_id)
        session.commit()

    def worker(_index: int):
        with db_factory() as session:
            ctx = _context(session, "vieweruser")
            summary = dashboard_service.get_summary(session, ctx=ctx)
            devices = dashboard_service.list_device_overview(
                session, ctx=ctx, limit=100, offset=0
            )
            activities = dashboard_service.list_recent_activities(
                session, ctx=ctx, limit=100, offset=0
            )
            return (
                summary.counts.robots_total,
                summary.counts.devices_total,
                summary.counts.robots_online,
                summary.counts.devices_online,
                devices.total,
                activities.total,
            )

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker, range(12)))
    assert len(set(results)) == 1, results
    assert results[0][:5] == (10, 10, 10, 10, 10)
