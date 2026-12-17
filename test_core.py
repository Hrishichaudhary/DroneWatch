import core
from scenarios import SCENARIOS

def run(name):
    keys = ("time", "location", "description", "altitude", "battery")
    frames = [dict(zip(keys, r)) for r in SCENARIOS[name]]
    events, alerts = core.analyse(frames)
    return frames, events, " | ".join(a["alert"] for a in alerts)

def test_truck_logged_and_repeat_flagged():
    _, events, alerts = run("Repeat truck")
    assert events[0]["log"] == "Blue truck spotted at garage, 09:00."
    assert "returned a second time" in alerts

def test_midnight_alerts():
    alerts = run("Midnight intruder")[2]
    for expected in ("at night", "loitering", "climbing"):
        assert expected in alerts

def test_no_false_alarm():
    assert run("Normal day (false alarm check)")[2] == ""

def test_emergency():
    alerts = run("Emergency")[2]
    for expected in ("Smoke", "Fire", "battery"):
        assert expected in alerts

def test_index_by_object_and_time():
    frames, events, _ = run("Repeat truck")
    db = core.build_index(frames, events)
    assert [r["frame"] for r in core.search(db, "truck")] == [1, 3]
    assert [r["frame"] for r in core.search(db, "truck", "11:00", "13:00")] == [3]
