from fastapi import APIRouter, File, UploadFile, HTTPException
from PIL import Image
import io, sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../models"))
from ndvi_calculator import calculate_ndvi_from_rgb

router = APIRouter(prefix="/api/ndvi", tags=["NDVI Analysis"])


@router.post("/analyze")
async def analyze_ndvi(file: UploadFile = File(...)):
    """Upload a satellite image and get NDVI vegetation health analysis."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400,
                            detail="File must be an image")
    try:
        contents = await file.read()
        image    = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400,
                            detail="Could not read image file")

    result = calculate_ndvi_from_rgb(image)

    return {
        "status":   "success",
        "filename": file.filename,
        **result
    }