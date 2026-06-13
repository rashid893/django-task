import math
import polyline as polyline_lib
from .models import FuelStation

MPG = 10.0
MAX_RANGE_MILES = 500.0   # must refuel every 500 miles

# Approximate geographic centroid of each US state
STATE_CENTROIDS = {
    "AL": (32.8, -86.8), "AK": (64.2, -153.4), "AZ": (34.3, -111.1),
    "AR": (34.9, -92.4), "CA": (36.8, -119.4), "CO": (39.0, -105.5),
    "CT": (41.6, -72.7), "DE": (39.0, -75.5),  "FL": (27.8, -81.6),
    "GA": (32.7, -83.4), "HI": (20.8, -156.3), "ID": (44.4, -114.6),
    "IL": (40.0, -89.2), "IN": (39.9, -86.3),  "IA": (42.1, -93.5),
    "KS": (38.5, -98.4), "KY": (37.7, -84.9),  "LA": (31.2, -91.8),
    "ME": (44.7, -69.4), "MD": (39.1, -76.8),  "MA": (42.2, -71.5),
    "MI": (44.3, -85.4), "MN": (46.4, -93.1),  "MS": (32.7, -89.7),
    "MO": (38.5, -92.5), "MT": (47.0, -109.6), "NE": (41.5, -99.9),
    "NV": (39.3, -116.6),"NH": (43.5, -71.6),  "NJ": (40.1, -74.5),
    "NM": (34.5, -105.9),"NY": (42.9, -75.5),  "NC": (35.5, -79.4),
    "ND": (47.5, -100.5),"OH": (40.4, -82.8),  "OK": (35.6, -96.9),
    "OR": (44.6, -120.5),"PA": (40.6, -77.2),  "RI": (41.7, -71.5),
    "SC": (33.9, -80.9), "SD": (44.4, -100.2), "TN": (35.9, -86.7),
    "TX": (31.5, -99.3), "UT": (39.3, -111.1), "VT": (44.1, -72.7),
    "VA": (37.8, -78.2), "WA": (47.4, -120.5), "WV": (38.6, -80.6),
    "WI": (44.3, -89.6), "WY": (43.0, -107.5), "DC": (38.9, -77.0),
}


def haversine(lat1, lon1, lat2, lon2):
    """Distance in miles between two lat/lon points."""
    R = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def decode_route_to_points(encoded_geometry):
    """
    Decode ORS encoded polyline into list of (lat, lon) tuples
    with cumulative distance in miles.
    Returns: [(lat, lon, cumulative_miles), ...]
    """
    coords = polyline_lib.decode(encoded_geometry)  # [(lat, lon), ...]
    points = [(coords[0][0], coords[0][1], 0.0)]
    cum = 0.0
    for i in range(1, len(coords)):
        d = haversine(coords[i-1][0], coords[i-1][1], coords[i][0], coords[i][1])
        cum += d
        points.append((coords[i][0], coords[i][1], cum))
    return points


def point_at_mile(points, target_mile):
    """Return the (lat, lon) on the route closest to target_mile."""
    for i, (lat, lon, cum) in enumerate(points):
        if cum >= target_mile:
            return lat, lon
    return points[-1][0], points[-1][1]


def nearest_state_to_point(lat, lon):
    """Find the US state whose centroid is closest to the given lat/lon."""
    best_state, best_dist = None, float("inf")
    for state, (slat, slon) in STATE_CENTROIDS.items():
        d = haversine(lat, lon, slat, slon)
        if d < best_dist:
            best_dist = d
            best_state = state
    return best_state


def cheapest_station_in_state(state, stations_by_state):
    """Return cheapest FuelStation dict for a state, or nearest available."""
    if state in stations_by_state:
        return stations_by_state[state][0]  # already sorted by price
    # fallback: find cheapest across all states
    all_stations = [s for lst in stations_by_state.values() for s in lst]
    if all_stations:
        return min(all_stations, key=lambda s: s["retail_price"])
    return None


def calculate_fuel_plan(distance_miles, encoded_geometry):
    """
    Calculate optimal (cheapest) fuel stops along the route.
    - Stops every 500 miles max
    - Picks cheapest station in the state nearest to each stop point
    - Returns fuel_stops list and total_cost
    """
    # Build state → sorted stations lookup (cheapest first)
    all_stations = list(
        FuelStation.objects.order_by("retail_price").values(
            "name", "city", "state", "retail_price"
        )
    )

    stations_by_state = {}
    for s in all_stations:
        stations_by_state.setdefault(s["state"], []).append(s)

    # Decode the route geometry into mile-marked points
    route_points = decode_route_to_points(encoded_geometry)

    fuel_stops = []
    total_cost = 0.0
    miles_covered = 0.0
    stop_number = 1

    while miles_covered + MAX_RANGE_MILES < distance_miles:
        stop_mile = miles_covered + MAX_RANGE_MILES

        # Find location on route at this mile mark
        lat, lon = point_at_mile(route_points, stop_mile)
        state = nearest_state_to_point(lat, lon)
        station = cheapest_station_in_state(state, stations_by_state)

        gallons = MAX_RANGE_MILES / MPG  # 50 gallons per 500-mile leg
        cost = gallons * (station["retail_price"] if station else 3.50)
        total_cost += cost

        fuel_stops.append({
            "stop_number": stop_number,
            "station_name": station["name"] if station else "Unknown",
            "city": station["city"] if station else "",
            "state": state,
            "price_per_gallon": station["retail_price"] if station else 3.50,
            "gallons_needed": round(gallons, 2),
            "cost_at_stop": round(cost, 2),
            "miles_into_trip": round(stop_mile, 2),
            "lat": round(lat, 5),
            "lon": round(lon, 5),
        })

        miles_covered = stop_mile
        stop_number += 1

    # Final leg
    final_miles = distance_miles - miles_covered
    if final_miles > 0:
        lat, lon = route_points[-1][0], route_points[-1][1]
        state = nearest_state_to_point(lat, lon)
        station = cheapest_station_in_state(state, stations_by_state)
        gallons = final_miles / MPG
        cost = gallons * (station["retail_price"] if station else 3.50)
        total_cost += cost

        fuel_stops.append({
            "stop_number": stop_number,
            "station_name": station["name"] if station else "Unknown",
            "city": station["city"] if station else "",
            "state": state,
            "price_per_gallon": station["retail_price"] if station else 3.50,
            "gallons_needed": round(gallons, 2),
            "cost_at_stop": round(cost, 2),
            "miles_into_trip": round(distance_miles, 2),
            "lat": round(lat, 5),
            "lon": round(lon, 5),
        })

    return {
        "fuel_stops": fuel_stops,
        "total_cost": round(total_cost, 2),
    }
