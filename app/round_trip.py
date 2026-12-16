from datetime import timezone
import time

from app.drone_tracker import DroneTracker
from app.log_handler import print_warn, print_info
from app.models import DroneEvent, MissionPlan

MAX_TIME_GAP_S = 5
GROUND_ALTITUDE_M = 5
SPEED_UNITS = {"m/s": 1, "km/h": 5 / 18}


class RoundTrip:

    def __init__(self, plan: MissionPlan, events: list[DroneEvent]):
        self.plan = plan
        self.tracker = DroneTracker(plan)
        self.events = events

        self.prev_time = None
        self.prev_position = None

        self.event_count = len(events)
        self.phase = None
        self.airborne = None  # unknown until the first event
        self.taking_off = False
        self.prev_altitude = None
        self.speed = 0  # current speed in m/s
        self.max_altitude = None
        self.max_speed = None
        self.max_battery = None
        self.min_battery = None
        self.max_home_distance = 0

        self.unknown_drones = {}  # drone_id -> event count
        self.time_gaps = []
        self.stale_events = []
        self.altitude_breaches = []
        self.speed_breaches = []

        self.visited_waypoints = []
        self.order_violations = []

        self.no_fly = {
            zone.name: {
                "closest": None,
                "inside": False,
                "entries": [],
                "time": 0,
                "distance": 0,
            }
            for zone in plan.no_fly_zones
        }
        self.geofence = {"outside": False, "exits": [], "time": 0, "distance": 0}

    def analyse(self):
        for event in self.events:
            self.analyse_event(event)
            time.sleep(0.5)

    def analyse_event(self, evt: DroneEvent):
        """Analyse one event and print its summary. Ignored events have no summary."""
        if evt.drone_id != self.plan.drone_id:
            self.unknown_drones[evt.drone_id] = (
                self.unknown_drones.get(evt.drone_id, 0) + 1
            )
            print_warn(
                f"Unknown drone {evt.drone_id} at {evt.timestamp}, expected {self.plan.drone_id}. Ignored"
            )
            return

        timestamp = evt.timestamp
        if timestamp.tzinfo:
            timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)

        elapsed = 0
        if self.prev_time is not None:
            elapsed = (timestamp - self.prev_time).total_seconds()
            if elapsed <= 0:
                self.stale_events.append(timestamp)
                print_warn(
                    f"Timestamp {timestamp} is not newer than {self.prev_time}. Ignored"
                )
                return
            if elapsed > MAX_TIME_GAP_S:
                self.time_gaps.append({"at": timestamp, "seconds": elapsed})
                print_warn(f"Delay of {elapsed:.0f}s before {timestamp}")

        position = (evt.latitude, evt.longitude)
        travelled = 0
        if self.prev_position is not None:
            travelled = self.tracker.distance(self.prev_position, position)

        self._check_limits(evt, timestamp)
        self._check_waypoints(position, timestamp)
        self._check_no_fly_zones(position, timestamp, elapsed, travelled)
        self._check_geofence(position, timestamp, elapsed, travelled)

        self.prev_time = timestamp
        self.prev_position = position

        self._update_phase(evt.altitude_m)
        self._print_event_summary(evt, timestamp, position)

    def _check_limits(self, evt, timestamp):
        rules = self.plan.rules

        factor = SPEED_UNITS.get(evt.speed_unit.strip().lower())
        if factor is None:
            print_warn(f"Unknown speed unit {evt.speed_unit}, assuming m/s")
            factor = 1
        speed = evt.speed * factor
        self.speed = speed

        if self.max_altitude is None or evt.altitude_m > self.max_altitude:
            self.max_altitude = evt.altitude_m
        if self.max_speed is None or speed > self.max_speed:
            self.max_speed = speed
        if self.max_battery is None:
            self.max_battery = evt.battery_pct
        if self.min_battery is None or evt.battery_pct < self.min_battery:
            self.min_battery = evt.battery_pct
        home_distance = self.tracker.distance_from_home((evt.latitude, evt.longitude))
        self.max_home_distance = max(self.max_home_distance, home_distance)

        if evt.altitude_m > rules.max_altitude_m:
            self.altitude_breaches.append({"at": timestamp, "value": evt.altitude_m})
            print_warn(
                f"Altitude limit broken: {evt.altitude_m:.2f}m > {rules.max_altitude_m}m"
            )
        if speed > rules.max_speed_mps:
            self.speed_breaches.append({"at": timestamp, "value": speed})
            print_warn(f"Speed limit broken: {speed:.2f}m/s > {rules.max_speed_mps}m/s")

    def _check_waypoints(self, position, timestamp):
        for waypoint in sorted(self.plan.waypoints, key=lambda w: w.order):
            distance = self.tracker.distance(position, (waypoint.lat, waypoint.lon))
            if (
                distance > self.plan.rules.waypoint_radius_m
                or waypoint.id in self.visited_waypoints
            ):
                continue

            expected = self._pending_waypoints()[0]
            if waypoint.id != expected:
                self.order_violations.append(
                    {"at": timestamp, "visited": waypoint.id, "expected": expected}
                )
                print_warn(
                    f"Waypoint order broken: reached {waypoint.id}, expected {expected}"
                )
            self.visited_waypoints.append(waypoint.id)

    def _pending_waypoints(self):
        ordered = sorted(self.plan.waypoints, key=lambda w: w.order)
        return [w.id for w in ordered if w.id not in self.visited_waypoints]

    def _check_no_fly_zones(self, position, timestamp, elapsed, travelled):
        for zone in self.plan.no_fly_zones:
            stats = self.no_fly[zone.name]
            # distance to the zone edge, negative means inside
            distance = (
                self.tracker.distance(position, (zone.center.lat, zone.center.lon))
                - zone.radius_m
            )
            if stats["closest"] is None or distance < stats["closest"]:
                stats["closest"] = distance

            # the step since the previous event counts if it started inside
            if stats["inside"]:
                stats["time"] += elapsed
                stats["distance"] += travelled

            inside = distance <= 0
            if inside and not stats["inside"]:
                stats["entries"].append(timestamp)
                print_warn(f"Entered NoFlyZone {zone.name} at {timestamp}")
            stats["inside"] = inside

    def _check_geofence(self, position, timestamp, elapsed, travelled):
        stats = self.geofence
        if stats["outside"]:
            stats["time"] += elapsed
            stats["distance"] += travelled

        outside = not self.tracker.is_in_geofence(position)
        if outside and not stats["outside"]:
            stats["exits"].append(timestamp)
            print_warn(f"Left the geofence at {timestamp}")
        stats["outside"] = outside

    def _update_phase(self, altitude):
        if self.airborne is None:
            self.airborne = altitude > self.plan.planned_altitude_m
            self.prev_altitude = altitude

        rising = altitude > self.prev_altitude
        falling = altitude < self.prev_altitude
        change = altitude - self.prev_altitude
        self.prev_altitude = altitude

        if not self.airborne:
            if rising and altitude > GROUND_ALTITUDE_M:
                self.phase = "TAKEOFF"
                self.airborne = self.taking_off = True
            else:
                self.phase = (
                    "LANDED" if self.phase in ("LANDING", "LANDED") else "ON GROUND"
                )
            return

        if altitude <= GROUND_ALTITUDE_M:
            self.phase = "LANDED"
            self.airborne = self.taking_off = False
        elif falling and altitude <= 20:
            self.phase = "LANDING"
            self.taking_off = False
        elif rising and self.taking_off and change > 1:
            self.phase = "ASCENDING"
        elif rising and change > 3:
            self.phase = "ASCENDING"
        elif falling and change < -2:
            self.phase = "DESCENDING"
            self.taking_off = False
        else:
            self.phase = "MAINTAINING ALTITUDE"

        reached_altitude = self.tracker.check_altitude(altitude)
        if reached_altitude > -5 and reached_altitude < 5:
            self.taking_off = False

    def _height_status(self, altitude):
        # not meaningful on the ground, during takeoff or landing
        if not self.airborne or self.taking_off or self.phase == "LANDING":
            return None

        diff = self.tracker.check_altitude(altitude)
        if diff > 10:
            return f"FLYING HIGH ({diff:.1f}m above plan)"
        if diff < -10:
            return f"FLYING LOW ({-diff:.1f}m below plan)"
        return "AT PLANNED HEIGHT"

    def _alerts(self, evt, timestamp, position):
        alerts = []

        if evt.altitude_m > self.plan.rules.max_altitude_m:
            alerts.append("ABOVE ALTITUDE LIMIT")
        if self.speed > self.plan.rules.max_speed_mps:
            alerts.append("OVERSPEED")
        if self.tracker.check_battery(evt.battery_pct) <= 0:
            alerts.append("LOW BATTERY, RETURN HOME")

        if self.geofence["outside"]:
            seconds = (timestamp - self.geofence["exits"][-1]).total_seconds()
            alerts.append(f"OUTSIDE GEOFENCE for {seconds:.0f}s")

        for zone in self.tracker.distance_to_noflyzones(position):
            if zone["distance"] <= 0:
                alerts.append(f"INSIDE NO-FLY ZONE {zone['name']}")
            else:
                alerts.append(
                    f"NEAR NO-FLY ZONE {zone['name']} ({zone['distance']:.0f}m)"
                )

        return alerts

    def _next_waypoint(self, position):
        pending = self._pending_waypoints()
        if not pending:
            return "all waypoints visited"

        waypoint = next(w for w in self.plan.waypoints if w.id == pending[0])
        distance = self.tracker.distance(position, (waypoint.lat, waypoint.lon))
        return f"next {waypoint.id} in {distance:.0f}m"

    def _print_event_summary(self, evt, timestamp, position):
        status = [self.phase, self._height_status(evt.altitude_m)]
        details = [
            f"alt {evt.altitude_m:.1f}m",
            f"speed {self.speed:.1f}m/s",
            f"battery {evt.battery_pct:.0f}%",
            f"home {self.tracker.distance_from_home(position):.0f}m",
            self._next_waypoint(position),
        ]
        message = f"{timestamp:%H:%M:%S} {', '.join(x for x in status if x)} | {', '.join(details)}"

        alerts = self._alerts(evt, timestamp, position)
        if alerts:
            print_warn(f"{message} | {'; '.join(alerts)}")
        else:
            print_info(message)

    def print_summary(self):
        print_info(
            f"----- Round trip summary: {self.plan.mission_id} ({self.plan.drone_id}) -----"
        )
        if self.event_count == 0:
            print_info("No valid events")
        else:
            print_info(
                f"Events: {self.event_count}, max altitude: {self.max_altitude:.1f}m, "
                f"max speed: {self.max_speed:.1f}m/s, battery usage: {self.max_battery - self.min_battery:.1f}%"
            )
            print_info(f"Max distance from home: {self.max_home_distance:.2f}m")

        print_info(f"Unknown drones: {self.unknown_drones}")
        print_info(
            f"Delays over {MAX_TIME_GAP_S}s: {len(self.time_gaps)}, ignored old/duplicate events: {len(self.stale_events)}"
        )
        for gap in self.time_gaps:
            print_info(f"  {gap['seconds']:.0f}s delay before {gap['at']}")
        print_info(
            f"Altitude breaches: {len(self.altitude_breaches)}, speed breaches: {len(self.speed_breaches)}"
        )

        print_info(
            f"Waypoints visited: {self.visited_waypoints}, missed: {self._pending_waypoints()}"
        )
        for item in self.order_violations:
            print_info(
                f"  Out of order at {item['at']}: reached {item['visited']}, expected {item['expected']}"
            )

        for name, stats in self.no_fly.items():
            if stats["closest"] is None:
                continue
            if stats["entries"]:
                print_info(
                    f"NoFlyZone {name}: entered {len(stats['entries'])} time(s), first at {stats['entries'][0]}, "
                    f"{stats['time']:.0f}s and {stats['distance']:.2f}m inside, "
                    f"deepest {-stats['closest']:.2f}m past the edge"
                )
            else:
                print_info(
                    f"NoFlyZone {name}: closest {stats['closest']:.2f}m from the edge"
                )

        exits = [str(t) for t in self.geofence["exits"]]
        print_info(
            f"Geofence: left {len(exits)} time(s) at {exits}, "
            f"{self.geofence['time']:.0f}s and {self.geofence['distance']:.2f}m outside"
        )
