from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import time

geolocator = Nominatim(user_agent="kgs_project_geo_final", timeout=10)
geocode_service = RateLimiter(geolocator.geocode, min_delay_seconds=1.1) # Tăng delay lên 1.1s để chắc chắn không bị chặn IP

def get_lat_long_smart(address):
    try:

        location = geocode_service(address)

        if location is None and ',' in str(address):
            parts = str(address).split(',')
            if len(parts) > 2: 
                short_address = ",".join(parts[1:]).strip()
                location = geocode_service(short_address)
        
        if location:
            return location.latitude, location.longitude
        return None, None
    except:
        return None, None

