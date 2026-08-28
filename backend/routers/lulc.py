from fastapi import APIRouter, File, UploadFile, HTTPException
from PIL import Image
import io
import sys
import os

from models.lulc_classifier import load_model, predict

router = APIRouter(prefix="/api/lulc", tags=["LULC Classification"])

# Load model once when server starts
WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "../data/lulc_resnet50.pth")
model = load_model(WEIGHTS_PATH)


@router.post("/classify")
async def classify_image(file: UploadFile = File(...)):
    """
    Upload a satellite image and get LULC classification.
    """
    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400,
                            detail="File must be an image")

    try:
        contents = await file.read()
        image    = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400,
                            detail="Could not read image file")

    result = predict(image, model)

    return {
        "status":          "success",
        "filename":        file.filename,
        "predicted_class": result["predicted_class"],
        "confidence":      result["confidence"],
        "color":           result["color"],
        "all_scores":      result["all_scores"],
        "low_confidence":  result["low_confidence"],
        "message": (
            f"This area is classified as {result['predicted_class']} "
            f"with {result['confidence']:.1f}% confidence"
        )
    }


@router.get("/classes")
def get_classes():
    """Return all available LULC classes."""
    from models.lulc_classifier import LULC_CLASSES, CLASS_COLORS
    return {
        "classes": LULC_CLASSES,
        "colors":  CLASS_COLORS,
        "total":   len(LULC_CLASSES)
    }