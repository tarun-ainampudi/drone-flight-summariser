# Drone Flight Summariser

A Python based application that analyses drone flight logs against a mission plan. It tracks flight activity, monitors mission progress, and identifies potential safety violations.

## Features

- Parses drone flight logs (CSV) and mission plans (JSON).
- Tracks flight phases such as takeoff, ascending, descending, and landing.
- Calculates distance travelled and distance from the home location.
- Monitors waypoint visits and detects waypoint order violations.
- Detects geofence breaches and no-fly zone entries.
- Checks altitude, speed, and battery limits.
- Identifies missing, duplicate, outdated, and delayed log events.
- Generates a flight summary with warnings and statistics.

## Project Structure

```text
drone-flight-summariser/
├── app/
│   ├── main.py
│   ├── models.py
│   ├── file_parser.py
│   ├── log_parser.py
│   ├── drone_tracker.py
│   ├── round_trip.py
│   └── log_handler.py
├── data/
│   ├── MW mission plan.json
│   └── MW_flight_log_assignment.csv
├── tests/
│   ├── file_parser_test.py
│   └── drone_tracker_test.py
├── requirements.txt
├── start.sh
└── start.bat
```

## Requirements

- Python
- pip (Python package installer)

## Running the Project

The startup scripts automatically create a virtual environment if one does not exist, install the required dependencies, and run the application.

### Clone the project

```bash
git clone https://github.com/tarun-ainampudi/drone-flight-summariser.git
cd drone-flight-summariser
```

### Linux

```bash
chmod +x start.sh
./start.sh
```
#### OR
```bash
export PYTHONPATH="$(pwd)"
python app/main.py
```

### Windows

```bat
start.bat
```
#### CMD
```bat
set "PYTHONPATH=%CD%"
python app\main.py
```
#### PowerShell
```ps
$env:PYTHONPATH = (Get-Location).Path
python app/main.py
```

## Using Custom Input Files

You can provide custom mission plan and flight log paths as command-line arguments.

```bash
./start.sh path/to/mission_plan.json path/to/flight_log.csv
```

On Windows:

```bat
start.bat path\to\mission_plan.json path\to\flight_log.csv
```
Python:

```bash
python app/main.py path\to\mission_plan.json path\to\flight_log.csv
```

If no arguments are provided, the application uses the default files inside the `data/` directory.

## Running Tests

Run the test suite from the project root:

```bash
python -m pytest
```

## Input Files

**Mission Plan (JSON)**

Contains:
- Mission and drone details
- Home location
- Planned altitude
- Flight rules and limits
- Ordered waypoints
- Geofence boundary
- No-fly zones

**Flight Log (CSV)**

Contains:
- Timestamp
- Drone ID
- Latitude and longitude
- Altitude
- Speed and speed unit
- Battery percentage
- Pilot notes

## Output

The application displays:
- Flight activity and current phase
- Distance from home and next waypoint
- Altitude, speed, and battery information
- Safety warnings and detected violations
- Waypoint completion and order violations
- Geofence and no-fly zone statistics
- Overall flight statistics
