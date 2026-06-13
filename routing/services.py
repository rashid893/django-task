import os
import requests


ORS_KEY = os.environ.get("ORS_API_KEY", "")


class RoutingError(Exception):
    pass


def get_coordinates(place):
    url = "https://api.openrouteservice.org/geocode/search"
    params = {
        "api_key": ORS_KEY,
        "text": place,
        "size": 1
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        raise RoutingError(f"Geocoding request failed: {e}")

    features = data.get("features", [])
    if not features:
        raise RoutingError(f"Could not find coordinates for '{place}'.")

    return features[0]["geometry"]["coordinates"]


def get_route(start, end):
    start_coords = get_coordinates(start)
    end_coords = get_coordinates(end)

    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {
        "Authorization": ORS_KEY,
        "Content-Type": "application/json"
    }
    body = {
        "coordinates": [start_coords, end_coords]
    }

    try:
        response = requests.post(url, json=body, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        raise RoutingError(f"Routing request failed: {e}")

    routes = data.get("routes", [])
    if not routes:
        raise RoutingError("No route found between the given locations.")

    route = routes[0]
    distance_meters = route["summary"]["distance"]
    distance_miles = distance_meters * 0.000621371

    return {
        "distance": distance_miles,
        "geometry": route["geometry"]
    }
