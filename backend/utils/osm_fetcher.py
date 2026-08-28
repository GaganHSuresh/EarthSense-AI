import requests
import time

# Removed the Russian mirror (timed out from India).
# Added proper headers Overpass requires.
OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

HEADERS = {
    "User-Agent": "EarthSenseAI-StudentProject/1.0 (contact: student@parul.edu)",
    "Content-Type": "application/x-www-form-urlencoded"
}


def _get_english_name(tags: dict) -> str:
    if tags.get("name:en"):
        return tags["name:en"]
    if tags.get("int_name"):
        return tags["int_name"]
    name = tags.get("name", "")
    if name:
        try:
            name.encode("ascii")
            return name
        except UnicodeEncodeError:
            amenity = tags.get("amenity", tags.get("social_facility", "facility"))
            return f"Unnamed {amenity.replace('_', ' ').title()}"
    amenity = tags.get("amenity", tags.get("social_facility", "facility"))
    return f"Unnamed {amenity.replace('_', ' ').title()}"


def fetch_civilian_infrastructure(
    lat: float,
    lon: float,
    radius_km: float = 50
) -> dict:
    # Cap radius — very large radius queries are more likely to be
    # rejected or timeout on free Overpass servers
    radius_km = min(radius_km, 60)
    radius_m  = int(radius_km * 1000)

    query = f"""
    [out:json][timeout:30];
    (
      nwr["amenity"="hospital"](around:{radius_m},{lat},{lon});
      nwr["amenity"="clinic"](around:{radius_m},{lat},{lon});
      nwr["healthcare"="hospital"](around:{radius_m},{lat},{lon});
      nwr["amenity"="school"](around:{radius_m},{lat},{lon});
      nwr["amenity"="university"](around:{radius_m},{lat},{lon});
      nwr["amenity"="college"](around:{radius_m},{lat},{lon});
      nwr["camp_type"="refugee_camp"](around:{radius_m},{lat},{lon});
      nwr["social_facility"="refugee"](around:{radius_m},{lat},{lon});
    );
    out center tags;
    """

    data = None
    last_error = None

    for attempt in range(2):  # try each mirror twice with a short delay
        for mirror in OVERPASS_MIRRORS:
            try:
                print(f"Trying Overpass mirror: {mirror} (attempt {attempt+1})")
                response = requests.post(
                    mirror,
                    data={"data": query},
                    headers=HEADERS,
                    timeout=35
                )
                print(f"  -> Status: {response.status_code}")

                if response.status_code == 200:
                    data = response.json()
                    print(f"  -> SUCCESS: {len(data.get('elements', []))} elements found")
                    break
                elif response.status_code == 429:
                    print("  -> Rate limited, waiting 3s before next mirror...")
                    time.sleep(3)
                else:
                    last_error = f"{mirror} returned {response.status_code}: {response.text[:200]}"
                    print(f"  -> {last_error}")

            except Exception as e:
                last_error = f"{mirror} failed: {e}"
                print(f"  -> {last_error}")
                continue

        if data is not None:
            break
        time.sleep(2)  # brief pause before retrying all mirrors again

    if data is None:
        print(f"ALL OVERPASS MIRRORS FAILED after retries. Last error: {last_error}")
        return _empty_result(error=last_error)

    hospitals, schools, refugee_camps = [], [], []

    for element in data.get("elements", []):
        tags = element.get("tags", {})

        if element.get("type") == "node":
            lat_e = element.get("lat")
            lon_e = element.get("lon")
        else:
            center = element.get("center", {})
            lat_e  = center.get("lat")
            lon_e  = center.get("lon")

        if lat_e is None or lon_e is None:
            continue

        name       = _get_english_name(tags)
        amenity    = tags.get("amenity", "")
        social     = tags.get("social_facility", "")
        camp       = tags.get("camp_type", "")
        healthcare = tags.get("healthcare", "")

        if amenity in ["hospital", "clinic"] or healthcare == "hospital":
            hospitals.append({"name": name, "lat": lat_e, "lon": lon_e, "type": amenity or "hospital"})
        elif amenity in ["school", "university", "college"]:
            schools.append({"name": name, "lat": lat_e, "lon": lon_e, "type": amenity})
        elif social == "refugee" or camp == "refugee_camp":
            refugee_camps.append({"name": name, "lat": lat_e, "lon": lon_e, "type": "refugee_camp"})

    return {
        "hospitals":     hospitals,
        "schools":       schools,
        "refugee_camps": refugee_camps,
        "total_count":   len(hospitals) + len(schools) + len(refugee_camps),
        "search_center": {"lat": lat, "lon": lon},
        "radius_km":     radius_km,
        "error":         None
    }


def _empty_result(error: str = None) -> dict:
    return {
        "hospitals": [], "schools": [], "refugee_camps": [],
        "total_count": 0, "search_center": {}, "radius_km": 0,
        "error": error
    }