import requests

GEOAPIFY_API_KEY = "fe1c7de0d4564ef29cdee3c586182a67"

def geocode_location(location_str):
    """
    Given a string location (city name or lat,lon), return tuple:
    (latitude, longitude, city_name)
    """

    # Check if location_str is in 'lat,lon' format
    try:
        lat_str, lon_str = map(str.strip, location_str.split(','))
        lat = float(lat_str)
        lon = float(lon_str)
        # Use reverse geocoding to get city name
        city = reverse_geocode(lat, lon)
        return lat, lon, city
    except Exception:
        # Not lat,lon; assume city name - use geocoding to get lat, lon, city
        return forward_geocode(location_str)

def forward_geocode(query):
    url = f"https://api.geoapify.com/v1/geocode/search?text={query}&apiKey={GEOAPIFY_API_KEY}"
    response = requests.get(url)
    data = response.json()
    if data.get('features'):
        feature = data['features'][0]
        lat = feature['properties']['lat']
        lon = feature['properties']['lon']
        city = feature['properties'].get('city') or feature['properties'].get('county') or query
        return lat, lon, city
    else:
        raise ValueError(f"Unable to geocode location: {query}")

def reverse_geocode(lat, lon):
    url = f"https://api.geoapify.com/v1/geocode/reverse?lat={lat}&lon={lon}&apiKey={GEOAPIFY_API_KEY}"
    response = requests.get(url)
    data = response.json()
    if data.get('features'):
        feature = data['features'][0]
        city = feature['properties'].get('city') or feature['properties'].get('county') or "Unknown"
        return city
    else:
        return "Unknown"
