from app.log_handler import print_error, check_exists, print_debug, print_info
from app.models import MissionPlan, validate_event, DroneEvent
from app.log_parser import LogParser
import csv
import json


def parse_plan_file(file_path):
    if not check_exists(file_path):
        print_error(f"{file_path} is missing")
        return
    if not file_path.endswith(".json"):
        print_error("Expected JSON file")
        return

    with open(file_path, "r") as f:
        data = f.read()
        obj, reason = validate_event(MissionPlan, json.loads(data))
        if reason:
            print_error(reason)
            return
        else:
            print_info(f"Parsed JSON Plan: {file_path}")
            return obj

def parse_log_file(file_path):
    if not check_exists(file_path):
        print_error(f"{file_path} is missing")
        return

    if not file_path.endswith(".csv"):
        print_error("Expected CSV file")
        return

    with open(file_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        log_parser = LogParser()
        for row in reader:
            log_parser.parse_log(row)
    print_info(f"Parsed Log's CSV: {file_path}")
    return log_parser.events, log_parser.errors
