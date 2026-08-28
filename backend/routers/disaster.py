from fastapi import APIRouter, File, UploadFile, HTTPException
from PIL import Image
import io, sys, os

from models.disaster_detector import load_model, predict

router = APIRouter(
    prefix="/api/disaster",
    tags=["Disaster Detection"]
)

WEIGHTS_PATH = os.path.join(
    os.path.dirname(__file__),
    "../data/disaster_efficientnet_b4.pth"
)
model = load_model(WEIGHTS_PATH)


@router.post("/detect")
async def detect_disaster(file: UploadFile = File(...)):
    """
    Upload a satellite image and detect disaster type.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="File must be an image"
        )
    try:
        contents = await file.read()
        image    = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read image file"
        )

    result = predict(image, model)

    return {
        "status":          "success",
        "filename":        file.filename,
        "predicted_class": result["predicted_class"],
        "confidence":      result["confidence"],
        "color":           result["color"],
        "description":     result["description"],
        "is_disaster":     result["is_disaster"],
        "alert_required":  result["alert_required"],
        "all_scores":      result["all_scores"],
        "low_confidence":  result["low_confidence"]
    }


@router.get("/classes")
def get_classes():
    from models.disaster_detector import (
        DISASTER_CLASSES,
        CLASS_COLORS,
        CLASS_DESCRIPTIONS
    )
    return {
        "classes":      DISASTER_CLASSES,
        "colors":       CLASS_COLORS,
        "descriptions": CLASS_DESCRIPTIONS,
        "total":        len(DISASTER_CLASSES)
    }