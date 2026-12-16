import pytest
from app.drone_tracker import DroneTracker
from app.file_parser import parse_plan_file

def get_drone_tracker():
    plan_path = 'data/MW mission plan.json'
    plan = parse_plan_file(plan_path)
    return DroneTracker(plan)

def test_distnace():
    point_a = (6.5244, 3.3792)
    point_b = (6.551349, 3.397283)
    distance = get_drone_tracker().distance(point_a, point_b)
    assert int(distance) == 3601

def test_is_in_geofence():

    point_a = (6.5244, 3.3792)
    result_a = get_drone_tracker().is_in_geofence(point_a)
    assert result_a == True

    point_b = (6.529219, 3.416948)
    result_b = get_drone_tracker().is_in_geofence(point_b)
    assert result_b == True

    point_c = (6.51362, 3.415367)
    result_c = get_drone_tracker().is_in_geofence(point_c)
    assert result_c == False

    point_d = (6.7362, 3.415367)
    result_d = get_drone_tracker().is_in_geofence(point_d)
    assert result_d == False