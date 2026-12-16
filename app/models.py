from datetime import date, datetime
from pydantic import BaseModel, ValidationError
from app.log_handler import print_debug

class DroneEvent(BaseModel):
    timestamp: datetime
    drone_id: str
    latitude: float
    longitude: float
    altitude_m: float
    speed: float
    speed_unit: str
    battery_pct: float
    pilot_notes: str

class Position(BaseModel):
    lat: float
    lon: float

class Rules(BaseModel):
    max_altitude_m: float = 100
    max_speed_mps: float = 15
    waypoint_radius_m: float = 20
    return_home_battery_pct: float = 20

class WayPoint(BaseModel):
    id: str
    order: int
    lat: float
    lon: float

class GeoFence(BaseModel):
    description: str
    points: list[Position]

class NoFlyZone(BaseModel):
    name: str
    center: Position
    radius_m: float

class MissionPlan(BaseModel):
    mission_id: str
    drone_id: str
    date: date
    home: Position
    planned_altitude_m: float
    rules: Rules
    waypoints:list[WayPoint]
    geofence: GeoFence
    no_fly_zones: list[NoFlyZone]

def validate_event(cls, data):
    try:
        return cls(**data), None

    except ValidationError as e:
        errors = []
        for error in e.errors():
            field = ".".join(str(x) for x in error["loc"])
            reason = error["msg"]
            errors.append(f"{field} - {reason}")
        return None, f"{", ".join(errors)}"

    except Exception as e:
        return None, f"{e}"