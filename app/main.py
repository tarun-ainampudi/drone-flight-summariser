from app.round_trip import RoundTrip
from app.log_handler import print_info
from app.file_parser import parse_log_file, parse_plan_file
import sys


def parse_args():
    plan_path = "data/MW mission plan.json"
    log_path = "data/MW_flight_log_assignment.csv"

    if len(sys.argv) > 1:
        plan_path = sys.argv[1]

    if len(sys.argv) > 2:
        log_path = sys.argv[2]

    return plan_path, log_path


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

    round_trip = RoundTrip(plan, events)
    round_trip.analyse()
    round_trip.print_summary()


if __name__ == "__main__":
    main()