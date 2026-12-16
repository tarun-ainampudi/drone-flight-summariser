from app.models import MissionPlan, DroneEvent, Position
from shapely.geometry import Point, Polygon
from haversine import haversine, Unit

class DroneTracker:

    def __init__(self, plan: MissionPlan):
        self.plan = plan

    def check_altitude(self, curr_altitude):
        return curr_altitude - self.plan.planned_altitude_m

    def check_speed(self, curr_speed, curr_speed_unit):
        if curr_speed_unit == "km/h":
            max_speed_kmh = (self.plan.rules.max_speed_mps * 18) / 5
            return curr_speed - max_speed_kmh
        return curr_speed - self.plan.rules.max_speed_mps

    def check_battery(self, curr_battery_pct):
        return curr_battery_pct - self.plan.rules.return_home_battery_pct

    def distance(self, point_a, point_b):
        return haversine(point1=point_a, point2=point_b, unit=Unit.METERS)

    def is_in_geofence(self, curr_position):
        geofence = []
        for i in self.plan.geofence.points:
            geofence.append((i.lat, i.lon))
        boundary = Polygon(geofence)
        point = Point(curr_position[0], curr_position[1])
        # True when only inside
        return boundary.contains(point)

    def distance_to_noflyzones(self, curr_position):
        data = []
        threshold_distance = self.plan.rules.max_speed_mps * 5
        for i in self.plan.no_fly_zones:
            center = (i.center.lat, i.center.lon)
            distance = self.distance(curr_position, center) - i.radius_m
            if distance <= threshold_distance:
                data.append({
                    "name": i.name,
                    "distance": distance
                })
        return data

    def distance_to_waypoints(self, curr_position):
        radius = self.plan.rules.waypoint_radius_m
        threshold_distance = self.plan.rules.max_speed_mps * 10
        data = []
        for i in self.plan.waypoints:
            center = (i.lat, i.lon)
            distance = self.distance(curr_position, center) - radius
            if distance < threshold_distance:
                data.append({
                    "id": i.id,
                    "distance": distance
                })
        return data

    def distance_from_home(self, curr_position):
        home = (self.plan.home.lat, self.plan.home.lon)
        return self.distance(home, curr_position)




    
    