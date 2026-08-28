from fastapi import APIRouter, HTTPException, Query
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../models"))
sys.path.append(os.path.join(os.path.dirname(__file__), "../utils"))
sys.path.append(os.path.dirname(__file__)) 

from lulc_classifier    import load_model as load_lulc,    predict as predict_lulc
from disaster_detector  import load_model as load_disaster, predict as predict_disaster
from ndvi_calculator    import calculate_ndvi_from_rgb
from satellite_fetcher  import fetch_and_encode
from osm_fetcher        import fetch_civilian_infrastructure
from risk_calculator    import calculate_proximity_score, calculate_civilian_risk_score
from alert_sender       import send_risk_alert
from datetime import datetime
from damage_heatmap import analyze_damage_grid

router = APIRouter(
    prefix="/api/protection",
    tags=["Civilian Protection Mapping"]
)

BASE           = os.path.join(os.path.dirname(__file__), "../data")
lulc_model     = load_lulc(os.path.join(BASE, "lulc_resnet50.pth"))
disaster_model = load_disaster(os.path.join(BASE, "disaster_efficientnet_b4.pth"))


@router.get("/analyze")
async def analyze_location(
    lat:       float = Query(..., description="Latitude"),
    lon:       float = Query(..., description="Longitude"),
    radius_km: float = Query(50,  description="Infrastructure search radius km")
):
    """
    Phase 2 main endpoint — NO image upload needed.
    User provides coordinates only.
    System fetches the real Sentinel-2 satellite image
    of that location, runs all AI modules on it,
    fetches civilian infrastructure from OpenStreetMap,
    calculates risk score, and sends alert if critical.
    """
    try:
        # ── Step 1: Fetch real satellite image ───────────────────────
        print(f"Fetching Sentinel-2 image for {lat}, {lon}...")
        fetched = fetch_and_encode(lat, lon)
        image   = fetched["image"]
        img_b64 = fetched["base64"]
        print("Satellite image fetched successfully")

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Could not fetch satellite image: {str(e)}. "
                "Check COPERNICUS_CLIENT_ID and COPERNICUS_CLIENT_SECRET in .env"
            )
        )

    # ── Step 2: Run all AI modules on the real image ─────────────────
    lulc_result     = predict_lulc(image, lulc_model)
    disaster_result = predict_disaster(image, disaster_model)
    # KNOWN LIMITATION (documented in report): disaster-type classifier was
    # trained on ground-level AIDER photos; does not generalize to satellite
    # imagery (confirmed via testing — collapses to "flood" on all inputs
    # regardless of actual location). Disabled here. Path B (retraining on
    # xBD/xView2 satellite-specific damage dataset) documented as future work.
    disaster_result["is_disaster"] = False
    disaster_result["confidence"] = 0.0
    ndvi_result     = calculate_ndvi_from_rgb(image)

    # Real AI-based damage analysis using trained EfficientNet-B4 on 4x4 grid
    from damage_heatmap import analyze_damage_grid
    damage_analysis = analyze_damage_grid(image, disaster_model, grid_size=4)
    damage_pct      = damage_analysis["damage_percent"]
    heatmap_b64     = damage_analysis["damage_heatmap_base64"]

    # ── Step 3: Fetch civilian infrastructure from OSM ────────────────
    print(f"Fetching OSM infrastructure within {radius_km}km...")
    infrastructure = fetch_civilian_infrastructure(lat, lon, radius_km)
    print(f"Found: {infrastructure['total_count']} infrastructure items")

    # ── Step 4: Calculate proximity and risk score ────────────────────
    proximity   = calculate_proximity_score(lat, lon, infrastructure)
    risk_result = calculate_civilian_risk_score(
        lulc_class      = lulc_result["predicted_class"],
        lulc_confidence = lulc_result["confidence"],
        proximity_score = proximity["proximity_score"]
    )

    print(f"[DEBUG PROTECTION] alert_required={risk_result['alert_required']}, score={risk_result['civilian_risk_score']}")

    # ── Step 5: Auto alert + auto PDF report if critical ─────────────
    alert_result = None
    auto_report_sent = False

    if risk_result["alert_required"]:
        print("[DEBUG PROTECTION] Entering alert block...")
        api_key_check = os.getenv("SENDGRID_API_KEY", "")
        print(f"[DEBUG ENV] api_key value: '{api_key_check[:15]}...'")
        print(f"[DEBUG ENV] MILITARY_EMAIL: '{os.getenv('MILITARY_EMAIL', '')}'") 
        print(f"[DEBUG ENV] ALERT_FROM_EMAIL: '{os.getenv('ALERT_FROM_EMAIL', '')}'") 
        # Send text alert
        alert_result = send_risk_alert(
            risk_score     = risk_result["civilian_risk_score"],
            risk_level     = risk_result["risk_level"],
            coordinates    = {"lat": lat, "lon": lon},
            lulc_class     = lulc_result["predicted_class"],
            disaster_type  = disaster_result["predicted_class"],
            infrastructure = infrastructure,
            proximity      = proximity
        )

        # Auto-generate and email PDF report
        api_key  = os.getenv("SENDGRID_API_KEY", "")
        military = os.getenv("MILITARY_EMAIL", "")
        ngo      = os.getenv("NGO_EMAIL", "")

        if api_key and "your-sendgrid" not in api_key:
            try:
                from report import build_unosat_style_pdf
                full_result = {
                    "coordinates":        {"lat": lat, "lon": lon},
                    "civilian_risk":      risk_result,
                    "satellite_analysis": {
                        "land_cover":          lulc_result["predicted_class"],
                        "lulc_confidence":     lulc_result["confidence"],
                        "disaster_type":       disaster_result["predicted_class"],
                        "is_disaster":         disaster_result["is_disaster"],
                        "disaster_confidence": disaster_result["confidence"],
                        "ndvi":                ndvi_result["mean_ndvi"],
                        "vegetation_status":   ndvi_result["health_status"],
                        "damage_estimate":     damage_pct
                    },
                    "infrastructure": infrastructure,
                    "proximity":      proximity
                }
                pdf_bytes = build_unosat_style_pdf(full_result, img_b64)   # use img_b64, not heatmap_b64
                import base64 as b64mod, requests as req
                b64_pdf = b64mod.b64encode(pdf_bytes).decode()
                ts      = datetime.utcnow().strftime("%d %B %Y %H:%M UTC")

                recipients = list(dict.fromkeys([e for e in [military, ngo] if e]))
                print(f"[DEBUG PDF] recipients={recipients}, pdf_size={len(pdf_bytes)}")
                if recipients:
                    response = req.post(
                        "https://api.sendgrid.com/v3/mail/send",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type":  "application/json"
                        },
                        json={
                            "personalizations": [{
                                "to": [{"email": e} for e in recipients],
                                "subject":
                                    f"[EARTHSENSE AI — CRITICAL ALERT] "
                                    f"Civilian Risk Score "
                                    f"{risk_result['civilian_risk_score']}/100 "
                                    f"at {lat:.3f}°N {lon:.3f}°E — {ts}"
                            }],
                            "from": {
                                "email": os.getenv("ALERT_FROM_EMAIL",
                                                   "alerts@earthsense.ai")
                            },
                            "content": [{
                                "type":  "text/plain",
                                "value": (
                                    f"CRITICAL CIVILIAN RISK ALERT\n"
                                    f"Score: {risk_result['civilian_risk_score']}/100\n"
                                    f"Level: {risk_result['risk_level']}\n"
                                    f"Location: {lat:.4f}°N, {lon:.4f}°E\n"
                                    f"Time: {ts}\n\n"
                                    f"UNOSAT-style PDF report attached.\n"
                                    f"Immediate humanitarian response recommended."
                                )
                            }],
                            "attachments": [{
                                "content":  b64_pdf,
                                "type":     "application/pdf",
                                "filename": f"EarthSense_CivProtection_CRITICAL_{int(datetime.utcnow().timestamp())}.pdf"
                            }]
                        },
                        timeout=20
                    )
                    print(f"[DEBUG PDF] SendGrid status={response.status_code}, body={response.text[:200]}")
                    auto_report_sent = True
            except Exception as e:
                import traceback
                print(f"[DEBUG PDF ERROR] {e}")
                traceback.print_exc()

    return {
        "status":      "success",
        "coordinates": {"lat": lat, "lon": lon},

        # Real satellite image returned to frontend
        "satellite_image_base64": img_b64,

        # AI damage heatmap — disabled as the model does not generalize to satellite imagery
        "damage_heatmap_base64": None,
        "damage_grid": {
            "tiles_flagged": damage_analysis["tiles_flagged"],
            "total_tiles":   damage_analysis["total_tiles"]
        },
        "civilian_risk": {
            "score":              risk_result["civilian_risk_score"],
            "level":              risk_result["risk_level"],
            "color":              risk_result["risk_color"],
            "recommended_action": risk_result["recommended_action"],
            "alert_required":     risk_result["alert_required"],
            "components":         risk_result["components"]
        },

        "satellite_analysis": {
            "image_date_range": fetched.get("image_date_range"),
            "land_cover":       lulc_result["predicted_class"],
            "lulc_confidence":  lulc_result["confidence"],
            "lulc_color":       lulc_result["color"],
            "disaster_type":    disaster_result["predicted_class"],
            "is_disaster":      disaster_result["is_disaster"],
            "disaster_confidence": disaster_result["confidence"],
            "ndvi":             ndvi_result["mean_ndvi"],
            "vegetation_status": ndvi_result["health_status"],
            "damage_estimate":  damage_pct
        },

        "infrastructure": {
            "hospitals":     infrastructure["hospitals"],
            "schools":       infrastructure["schools"],
            "refugee_camps": infrastructure["refugee_camps"],
            "total_found":   infrastructure["total_count"]
        },

        "proximity": proximity,
        "alert":     alert_result
    }


@router.get("/info")
def get_info():
    return {
        "feature": "Real-Time Civilian Protection Mapping",
        "how_it_works": [
            "1. User types any location coordinates",
            "2. System fetches real Sentinel-2 satellite image of that location",
            "3. AI analyses that real image (LULC + disaster + NDVI)",
            "4. OpenStreetMap provides hospital/school/camp locations",
            "5. Risk score calculated from damage + proximity + disaster",
            "6. If score >= 75, auto alert sent to military and NGO"
        ],
        "data_sources": {
            "satellite": "Sentinel-2 via Copernicus Data Space (free)",
            "infrastructure": "OpenStreetMap (free, global)"
        }
    }