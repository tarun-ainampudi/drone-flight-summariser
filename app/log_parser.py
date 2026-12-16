import math
from datetime import datetime

from app.log_handler import print_debug
from app.models import DroneEvent, validate_event


class LogParser:

    def __init__(
        self,
        default_timestamp=None,
        default_drone_id=None,
        default_latitude=None,
        default_longitude=None,
        default_altitude_m=None,
        default_speed=None,
        default_speed_unit="m/s",
        default_battery_pct=None,
        default_pilot_notes="",
    ):
        self.default_timestamp = default_timestamp
        self.default_drone_id = default_drone_id
        self.default_latitude = default_latitude
        self.default_longitude = default_longitude
        self.default_altitude_m = default_altitude_m
        self.default_speed = default_speed
        self.default_speed_unit = default_speed_unit
        self.default_battery_pct = default_battery_pct
        self.default_pilot_notes = default_pilot_notes
        self.errors = []
        self.events = []

    def parse_timestamp(self, value):
        if not value:
            return (
                self.default_timestamp,
                None if self.default_timestamp is not None else "timestamp is missing",
            )

        value = str(value)

        try:
            timestamp = datetime.fromisoformat(value)
            return timestamp, None
        except ValueError:
            try:
                timestamp = datetime.strptime(value, "%d/%m/%Y %H:%M:%S")
                return timestamp, None
            except ValueError as e:
                return self.default_timestamp, "can't parse timestamp"

    def parse_drone_id(self, value):
        if value is None or value == "":
            return (
                self.default_drone_id,
                None if self.default_drone_id is not None else "drone_id is missing",
            )

        try:
            return str(value), None
        except (TypeError, ValueError) as e:
            return self.default_drone_id, "can't parse drone_id"

    def _parse_float(self, value, field, default):
        if value is None or value == "":
            return default, None if default is not None else f"{field} is missing"

        try:
            number = float(value)

            if not math.isfinite(number):
                raise ValueError(f"{value} is not a finite number")

            return number, None

        except (TypeError, ValueError) as e:
            return default, f"can't parse {field}"

    def parse_latitude(self, value):
        return self._parse_float(value, "latitude", self.default_latitude)

    def parse_longitude(self, value):
        return self._parse_float(value, "longitude", self.default_longitude)

    def parse_altitude_m(self, value):
        return self._parse_float(value, "altitude_m", self.default_altitude_m)

    def parse_speed(self, value):
        return self._parse_float(value, "speed", self.default_speed)

    def parse_speed_unit(self, value):
        if value is None or value == "":
            return (
                self.default_speed_unit,
                (
                    None
                    if self.default_speed_unit is not None
                    else "speed_unit is missing"
                ),
            )

        return str(value), None

    def parse_battery_pct(self, value):
        return self._parse_float(value, "battery_pct", self.default_battery_pct)

    def parse_pilot_notes(self, value):
        if value is None:
            return self.default_pilot_notes, None

        return str(value), None

    def parse_log(self, obj):
        data = {}
        errors = []

        for field in DroneEvent.model_fields:
            value = obj.get(field)
            data[field], error = getattr(self, f"parse_{field}")(value)
            if error:
                errors.append(error)

        if len(errors) == 0:
            event, reason = validate_event(DroneEvent, data)
            if not reason:
                self.events.append(event)
            else:
                print_debug(f"Unhandled parsing: {obj}, Reason: {reason}")
        else:
            error_msg = f"Message: {", ".join(errors)}, Object: {obj}"
            self.errors.append({
                "message": ", ".join(errors),
                "data": obj
            })
