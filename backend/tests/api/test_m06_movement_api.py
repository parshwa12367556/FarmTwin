from __future__ import annotations

from datetime import datetime, timezone

from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    r = login(client, username)
    assert r.status_code == 200, r.text
    return auth_headers(r.json()["access_token"])


def _robot(client, admin, name="M06 Rover"):
    r = client.post("/api/v1/robots", headers=admin, json={"name": name, "current_password": PASSWORD})
    assert r.status_code == 201, r.text
    return r.json()


def _device(client, admin, name="M06 Node", robot_uid=None):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid is not None:
        payload["robot_uid"] = robot_uid
    r = client.post("/api/v1/devices", headers=admin, json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_smoke_submit_and_stop(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    # heartbeat to make device online
    hb = client.post(f"/api/v1/devices/{did}/heartbeat", headers={"X-Device-Id": did, "X-Device-Secret": device["device_secret"]}, json={"message_id":"hb-00000001"})
    print("HB", hb.status_code, hb.text)
    r = client.post(f"/api/v1/devices/{did}/movement-commands", headers=admin, json={
        "action": "forward", "speed_percent": 50, "duration_seconds": 5
    })
    print("SUBMIT", r.status_code, r.text)
    assert r.status_code == 201
    cmd = r.json()
    cid = cmd["command_id"]
    assert cmd["status"] == "accepted"
    assert cmd["dispatch_status"] == "not_integrated"
    assert cmd["execution_confirmed"] is False
    cs = client.get(f"/api/v1/devices/{did}/control-state", headers=admin)
    print("STATE", cs.status_code, cs.text)
    s = client.post(f"/api/v1/devices/{did}/movement-stop", headers=admin, json={})
    print("STOP", s.status_code, s.text)
    e = client.post(f"/api/v1/devices/{did}/emergency-stop", headers=admin, json={"reason": "test"})
    print("E", e.status_code, e.text)
    reset = client.post(f"/api/v1/devices/{did}/emergency-stop/reset", headers=admin, json={"current_password": PASSWORD, "reason": "reset"})
    print("RESET", reset.status_code, reset.text)
    st = client.get(f"/api/v1/devices/{did}/movement-commands/{cid}", headers=admin)
    print("STATUS", st.status_code, st.text)
    hist = client.get(f"/api/v1/robots/{robot['robot_uid']}/movement-commands", headers=admin)
    print("HIST", hist.status_code, hist.text)
    ack = client.post(f"/api/v1/devices/{did}/movement-commands/{cid}/ack", headers={"X-Device-Id": did, "X-Device-Secret": device["device_secret"]}, json={
        "schema_version": "1", "msg_id": "ack-00000001", "ts": datetime.now(timezone.utc).isoformat(), "status": "accepted"
    })
    print("ACK", ack.status_code, ack.text)
