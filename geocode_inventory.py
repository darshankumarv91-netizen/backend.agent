import pandas as pd
import json
from geopy.geocoders import Nominatim
import time

df = pd.read_excel('/Users/dxrshn/Downloads/agentpools2.xlsx')
unique_locations = df['Location'].unique()

geolocator = Nominatim(user_agent="bng_re_app")
location_coords = {}

# Fallback coordinates for Bangalore macro regions if exact fails
fallbacks = {
    "North": [13.15, 77.65], "East": [12.9698, 77.7499], 
    "South": [12.92, 77.59], "West": [12.98, 77.55], "Central": [12.9716, 77.5946]
}

print(f"Geocoding {len(unique_locations)} unique locations...")
for loc in unique_locations:
    query = str(loc) + ", Bangalore, India"
    try:
        location = geolocator.geocode(query, timeout=10)
        if location:
            location_coords[str(loc)] = [location.latitude, location.longitude]
            print(f"Found: {loc} -> {location.latitude}, {location.longitude}")
        else:
            # try just the first part
            query_short = str(loc).split(',')[0] + ", Bangalore"
            location = geolocator.geocode(query_short, timeout=10)
            if location:
                location_coords[str(loc)] = [location.latitude, location.longitude]
                print(f"Found (Short): {loc} -> {location.latitude}, {location.longitude}")
            else:
                print(f"Failed: {loc}")
                location_coords[str(loc)] = fallbacks["Central"] # Default
    except Exception as e:
        print(f"Error on {loc}: {e}")
        location_coords[str(loc)] = fallbacks["Central"]
    time.sleep(1) # respect rate limit

with open('/Users/dxrshn/Desktop/Python/backend/data/location_coords.json', 'w') as f:
    json.dump(location_coords, f)

print("Saved coordinates!")
