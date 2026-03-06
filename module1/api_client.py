import requests
from config import GEOAPIFY_API_KEY
from thread_executor import submit_task

class GeoapifyClient:
    ROUTE_MATRIX_URL = "https://api.geoapify.com/v1/routematrix"
    REVERSE_GEOCODE_URL = "https://api.geoapify.com/v1/geocode/reverse"
    FORWARD_GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"

    def __init__(self, api_key=GEOAPIFY_API_KEY):
        self.api_key = api_key

    def get_route(self, origin, destination, mode="drive"):
        url = f"{self.ROUTE_MATRIX_URL}?apiKey={self.api_key}"
        payload = {
            "mode": mode,
            "sources": [{"lat": origin[0], "lon": origin[1]}],
            "targets": [{"lat": destination[0], "lon": destination[1]}]
        }
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def reverse_geocode(self, lat, lon):
        url = f"{self.REVERSE_GEOCODE_URL}?lat={lat}&lon={lon}&apiKey={self.api_key}"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get("features") and len(data["features"]) > 0:
            props = data["features"][0]["properties"]
            city = props.get("city") or props.get("town") or props.get("village") or props.get("county")
            return city or "Unknown Location"
        return "Unknown Location"

    def forward_geocode(self, place_name):
        url = f"{self.FORWARD_GEOCODE_URL}?text={place_name}&apiKey={self.api_key}"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get("features") and len(data["features"]) > 0:
            coords = data["features"][0]["geometry"]["coordinates"]
            lon, lat = coords[0], coords[1]
            return (lat, lon)
        else:
            raise ValueError(f"Could not find coordinates for '{place_name}'.")

    # Async wrappers
    def get_route_async(self, origin, destination, mode="drive"):
        return submit_task(self.get_route, origin, destination, mode)
    def reverse_geocode_async(self, lat, lon):
        return submit_task(self.reverse_geocode, lat, lon)
    def forward_geocode_async(self, place_name):
        return submit_task(self.forward_geocode, place_name)
