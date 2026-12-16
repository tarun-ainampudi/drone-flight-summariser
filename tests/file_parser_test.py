import pytest
from app.file_parser import parse_plan_file

def test_parse_plan():
    plan_path = 'data/MW mission plan.json'
    plan = parse_plan_file(plan_path)
    assert plan.mission_id == "MW-M-2026-118"
    assert plan.date.isoformat() == '2026-12-10'
    assert plan.rules.max_altitude_m == 120
    assert plan.waypoints[0].id == "WP1"
    assert plan.geofence.points[0].lat == 6.51362
    assert plan.geofence.points[0].lon == 3.374679
    assert plan.no_fly_zones[0].name == "Hospital helipad"
    