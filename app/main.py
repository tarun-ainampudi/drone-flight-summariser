from app.models import DroneEvent
from app.drone_tracker import DroneTracker
from app.log_handler import print_warn, print_info
from app.file_parser import parse_log_file, parse_plan_file
import time
import sys
import os


def parse_args():
    plan_path = "data/MW mission plan.json"
    log_path = "data/MW_flight_log_assignment.csv"

    if len(sys.argv) > 1:
        plan_path = sys.argv[1]

    if len(sys.argv) > 2:
        log_path = sys.argv[2]

    return plan_path, log_path


def event_summary(tracker: DroneTracker, evt: DroneEvent):

    if not tracker.plan.drone_id == evt.drone_id:
        return

    altitude = tracker.check_altitude(evt.altitude_m)
    if altitude - 10 > 0:
        max_alt_diff = tracker.plan.rules.max_altitude_m - altitude
        print_warn(f"Flying {max_alt_diff:.2f}m above the planned height")
    elif altitude > -10 and altitude < 10:
        print_info("Flying at planned height")
    else:
        print_info(f"Flying {abs(altitude):.2f}m below the planned height")

    speed_unit = evt.speed_unit
    speed = tracker.check_speed(evt.speed, speed_unit)
    if speed > 0:
        print_warn(f"Flying {speed:.2f}{speed_unit} above the maximum speed")

    battery = tracker.check_battery(evt.battery_pct)
    if battery <= 0:
        battery = tracker.plan.rules.return_home_battery_pct + battery
        print_info(f"Returing home since battery is {battery:.2f}%")

    position = (evt.latitude, evt.longitude)

    if not tracker.is_in_geofence(position):
        print_warn(f"Outside the geofence, Move back to the geofence")

    nfz_data = tracker.distance_to_noflyzones(position)
    if len(nfz_data) > 0:
        nfz_data = sorted(nfz_data, key=lambda data: data["distance"])
        print_info(f"{nfz_data[0]["name"]}(NoFlyZone) in {nfz_data[0]["distance"]:.2f}m")

    waypoints = tracker.distance_to_waypoints(position)
    if len(waypoints) > 0:
        waypoints = sorted(waypoints, key=lambda data: data["distance"])
        print(waypoints)
        print_info(f"{waypoints[0]["id"]}(WayPoint) in {waypoints[0]["distance"]:.2f}m")

    distance_from_home = tracker.distance_from_home(position)
    if distance_from_home > 25:
        print_info(f"{distance_from_home:.2f}m away from home") 

    pt_notes = evt.pilot_notes
    if pt_notes != "":
        print_info(f"Pilot Notes: {pt_notes}")


def main():

    plan_path, log_path = parse_args()

    plan = parse_plan_file(plan_path)
    if plan is None:
        return

    parse_result = parse_log_file(log_path)
    if parse_result is None:
        return

    events, errors = parse_result[0], parse_result[1]

    print_info(f"Error log lines count: {len(errors)}")

    drone_tracker = DroneTracker(plan)
    for event in events:
        event_summary(drone_tracker, event)
        time.sleep(1)


if __name__ == "__main__":
    main()
