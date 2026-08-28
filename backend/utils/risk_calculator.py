import math

def calculate_distance_km(
    lat1: float, lon1: float,
    lat2: float, lon2: float
) -> float:
    """
    Haversine formula — straight-line distance between
    two GPS coordinates in kilometres.
    """
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(d_lon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def calculate_proximity_score(
    center_lat: float,
    center_lon: float,
    infrastructure: dict
) -> dict:
    """
    For each infrastructure type, find the nearest item
    and calculate a proximity danger score.

    Closer = higher danger score (civilian in danger zone).
    Score 0-100:
      distance <= 1km  → 100  (critical)
      distance <= 5km  → 80   (high)
      distance <= 10km → 60   (moderate)
      distance <= 20km → 40   (low)
      distance >  20km → 20   (minimal)
    """
    def nearest(items):
        if not items:
            return None, 999.0
        nearest_item = None
        min_dist     = 999.0
        for item in items:
            if item.get("lat") and item.get("lon"):
                d = calculate_distance_km(
                    center_lat, center_lon,
                    item["lat"], item["lon"]
                )
                if d < min_dist:
                    min_dist    = d
                    nearest_item = item
        return nearest_item, min_dist

    def dist_to_score(dist_km: float) -> float:
        if dist_km <= 1:   return 100.0
        if dist_km <= 5:   return 80.0
        if dist_km <= 10:  return 60.0
        if dist_km <= 20:  return 40.0
        return 20.0

    hosp, hosp_dist   = nearest(infrastructure.get("hospitals", []))
    school, sch_dist  = nearest(infrastructure.get("schools", []))
    camp, camp_dist   = nearest(infrastructure.get("refugee_camps", []))

    hosp_score   = dist_to_score(hosp_dist)
    school_score = dist_to_score(sch_dist)
    camp_score   = dist_to_score(camp_dist)

    # Weighted: hospitals matter most, then refugee camps, then schools
    proximity_score = round(
        hosp_score * 0.5 + camp_score * 0.3 + school_score * 0.2, 2
    )

    return {
        "proximity_score": proximity_score,
        "nearest_hospital": {
            "name":        hosp["name"] if hosp else "None found",
            "distance_km": round(hosp_dist, 2),
            "score":       hosp_score
        },
        "nearest_school": {
            "name":        school["name"] if school else "None found",
            "distance_km": round(sch_dist, 2),
            "score":       school_score
        },
        "nearest_refugee_camp": {
            "name":        camp["name"] if camp else "None found",
            "distance_km": round(camp_dist, 2),
            "score":       camp_score
        }
    }


LULC_RISK_WEIGHTS = {
    "Industrial":           1.00,
    "Residential":          0.85,
    "Highway":              0.60,
    "AnnualCrop":           0.40,
    "PermanentCrop":        0.40,
    "Pasture":              0.30,
    "HerbaceousVegetation": 0.25,
    "Forest":               0.15,
    "River":                0.20,
    "SeaLake":              0.10,
}

def calculate_civilian_risk_score(
    lulc_class: str,
    lulc_confidence: float,
    proximity_score: float
) -> dict:
    """
    PATH A formula: Land Cover Risk (50%) + Infrastructure Proximity (50%)
    Disaster component removed — documented limitation (domain mismatch).
    """
    land_risk_weight = LULC_RISK_WEIGHTS.get(lulc_class, 0.5)
    land_component = round(land_risk_weight * (lulc_confidence / 100) * 50, 2)
    proximity_component = round(proximity_score * 0.5, 2)

    total = round(land_component + proximity_component, 1)
    total = min(100.0, max(0.0, total))

    if total >= 75:
        risk_level, risk_color = "CRITICAL", "#DC2626"
        action = "Immediate review required. High civilian infrastructure exposure."
    elif total >= 50:
        risk_level, risk_color = "HIGH", "#EA580C"
        action = "Elevated civilian risk. Recommend monitoring and contingency planning."
    elif total >= 35:
        risk_level, risk_color = "MODERATE", "#D97706"
        action = "Moderate risk. Periodic monitoring advised."
    elif total >= 15:
        risk_level, risk_color = "LOW", "#65A30D"
        action = "Low risk. Routine monitoring sufficient."
    else:
        risk_level, risk_color = "MINIMAL", "#16A34A"
        action = "Minimal civilian risk detected."

    print(f"[DEBUG RISK] score={total}, alert_required={total >= 50}")
    return {
        "civilian_risk_score": total,
        "risk_level": risk_level,
        "risk_color": risk_color,
        "recommended_action": action,
        "alert_required": total >= 75,
        "components": {
            "land_cover_component": land_component,
            "proximity_component": proximity_component
        }
    }