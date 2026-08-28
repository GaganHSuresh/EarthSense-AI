def calculate_health_score(
    lulc_result:     dict,
    ndvi_result:     dict,
    disaster_result: dict
) -> dict:
    """
    Combines LULC, NDVI, and Disaster results into a single
    Environmental Health Score from 0 to 100.

    Weights:
      NDVI score      → 40%
      LULC score      → 40%
      Disaster score  → 20%
    """

    # ── NDVI component (0–40) ─────────────────────────────────────────
    mean_ndvi  = ndvi_result.get("mean_ndvi", 0.0)
    ndvi_score = max(0.0, min(1.0, (mean_ndvi + 1.0) / 2.0))
    ndvi_component = round(ndvi_score * 40, 2)

    # ── LULC component (0–40) ─────────────────────────────────────────
    # Healthy classes score high, urban/industrial score low
    LULC_WEIGHTS = {
        "Forest":               1.00,
        "HerbaceousVegetation": 0.90,
        "Pasture":              0.85,
        "PermanentCrop":        0.75,
        "AnnualCrop":           0.70,
        "SeaLake":              0.65,
        "River":                0.60,
        "Residential":          0.35,
        "Highway":              0.20,
        "Industrial":           0.10,
    }
    predicted_class = lulc_result.get("predicted_class", "Residential")
    lulc_weight     = LULC_WEIGHTS.get(predicted_class, 0.5)
    lulc_confidence = lulc_result.get("confidence", 50.0) / 100.0
    lulc_component  = round(lulc_weight * lulc_confidence * 40, 2)

    # ── Disaster component (0–20) ─────────────────────────────────────
    is_disaster    = disaster_result.get("is_disaster", False)
    dis_confidence = disaster_result.get("confidence", 0.0) / 100.0

    if is_disaster:
        disaster_component = round((1.0 - dis_confidence) * 20, 2)
    else:
        disaster_component = round(20.0, 2)

    # ── Final score ───────────────────────────────────────────────────
    total_score = round(
        ndvi_component + lulc_component + disaster_component, 1
    )
    total_score = max(0.0, min(100.0, total_score))

    # ── Grade ─────────────────────────────────────────────────────────
    if total_score >= 80:
        grade = "A"
        grade_label = "Excellent"
        grade_color = "#27AE60"
    elif total_score >= 65:
        grade = "B"
        grade_label = "Good"
        grade_color = "#82E0AA"
    elif total_score >= 50:
        grade = "C"
        grade_label = "Moderate"
        grade_color = "#F4D03F"
    elif total_score >= 35:
        grade = "D"
        grade_label = "Poor"
        grade_color = "#E67E22"
    else:
        grade = "F"
        grade_label = "Critical"
        grade_color = "#E74C3C"

    return {
        "total_score":        total_score,
        "grade":              grade,
        "grade_label":        grade_label,
        "grade_color":        grade_color,
        "components": {
            "ndvi_component":     ndvi_component,
            "lulc_component":     lulc_component,
            "disaster_component": disaster_component
        },
        "summary": (
            f"Environmental Health Score: {total_score}/100 "
            f"(Grade {grade} — {grade_label})"
        ),
        "recommendation": _recommend(grade, predicted_class, is_disaster)
    }


def _recommend(grade: str,
               lulc_class: str,
               is_disaster: bool) -> str:
    if is_disaster:
        return ("Immediate attention required. "
                "Disaster activity detected in this region. "
                "Emergency response and damage assessment recommended.")
    if grade == "A":
        return ("This region has excellent environmental health. "
                "Continue monitoring to maintain current conditions.")
    if grade == "B":
        return ("Good environmental health with minor concerns. "
                "Monitor vegetation trends and land use changes.")
    if grade == "C":
        if lulc_class in ["Residential", "Industrial", "Highway"]:
            return ("Moderate health score driven by urban land use. "
                    "Consider green space development initiatives.")
        return ("Moderate environmental health. "
                "Vegetation stress or land degradation detected.")
    if grade == "D":
        return ("Poor environmental health. "
                "Significant vegetation loss or land degradation. "
                "Intervention and restoration planning recommended.")
    return ("Critical environmental condition. "
            "Immediate investigation and restoration required.")