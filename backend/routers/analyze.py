from fastapi import APIRouter, File, UploadFile, HTTPException
from PIL import Image
import io, sys, os

from models.lulc_classifier  import load_model as load_lulc,  predict as predict_lulc
from models.disaster_detector import load_model as load_disaster, predict as predict_disaster
from models.ndvi_calculator   import calculate_ndvi_from_rgb
from models.health_score      import calculate_health_score
from models.gradcam           import generate_gradcam_overlay
from models.lulc_classifier   import LULC_CLASSES

router = APIRouter(
    prefix="/api/analyze",
    tags=["Full Analysis"]
)

# ── Load both models once at startup ─────────────────────────────────
BASE = os.path.join(os.path.dirname(__file__), "../data")

lulc_model     = load_lulc(os.path.join(BASE, "lulc_resnet50.pth"))
disaster_model = load_disaster(
    os.path.join(BASE, "disaster_efficientnet_b4.pth")
)


@router.post("/full")
async def full_analysis(file: UploadFile = File(...)):
    """
    Single endpoint that runs ALL modules:
    LULC + Disaster Detection + NDVI + Health Score + Grad-CAM.
    This is the main endpoint the frontend calls.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400,
                            detail="File must be an image")
    try:
        contents = await file.read()
        image    = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400,
                            detail="Could not read image file")

    # ── Run all modules ───────────────────────────────────────────────
    lulc_result     = predict_lulc(image, lulc_model)
    disaster_result = predict_disaster(image, disaster_model)
    ndvi_result     = calculate_ndvi_from_rgb(image)
    health_result   = calculate_health_score(
        lulc_result, ndvi_result, disaster_result
    )

    # Grad-CAM
    try:
        class_idx    = LULC_CLASSES.index(lulc_result["predicted_class"])
        gradcam_b64  = generate_gradcam_overlay(
            image, lulc_model, class_idx
        )
    except Exception:
        gradcam_b64  = None

    return {
        "status":   "success",
        "filename": file.filename,
        "lulc": {
            "predicted_class": lulc_result["predicted_class"],
            "confidence":      lulc_result["confidence"],
            "color":           lulc_result["color"],
            "all_scores":      lulc_result["all_scores"],
            "low_confidence":  lulc_result["low_confidence"]
        },
        "disaster": {
            "predicted_class": disaster_result["predicted_class"],
            "confidence":      disaster_result["confidence"],
            "is_disaster":     disaster_result["is_disaster"],
            "alert_required":  disaster_result["alert_required"],
            "description":     disaster_result["description"],
            "color":           disaster_result["color"]
        },
        "ndvi": {
            "mean_ndvi":            ndvi_result["mean_ndvi"],
            "health_status":        ndvi_result["health_status"],
            "health_color":         ndvi_result["health_color"],
            "vegetation_breakdown": ndvi_result["vegetation_breakdown"],
            "interpretation":       ndvi_result["interpretation"],
            "colormap_base64":      ndvi_result["ndvi_colormap_base64"]
        },
        "health_score": {
            "total_score":     health_result["total_score"],
            "grade":           health_result["grade"],
            "grade_label":     health_result["grade_label"],
            "grade_color":     health_result["grade_color"],
            "components":      health_result["components"],
            "summary":         health_result["summary"],
            "recommendation":  health_result["recommendation"]
        },
        "gradcam_base64":  gradcam_b64,
        "alert_required":  disaster_result["alert_required"]
    }