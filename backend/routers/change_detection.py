from fastapi import APIRouter, File, UploadFile, HTTPException
from PIL import Image
import io, sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../models"))
from change_detector import load_model, predict

router = APIRouter(
    prefix="/api/change",
    tags=["Change Detection"]
)

WEIGHTS_PATH = os.path.join(
    os.path.dirname(__file__),
    "../data/siamese_cnn.pth"
)
model = load_model(WEIGHTS_PATH)


@router.post("/detect")
async def detect_change(
    before_image: UploadFile = File(...),
    after_image:  UploadFile = File(...)
):
    """
    Upload two satellite images (before and after) of the same
    location to detect land cover changes.
    """
    for f in [before_image, after_image]:
        if not f.content_type.startswith("image/"):
            raise HTTPException(status_code=400,
                                detail="Both files must be images")
    try:
        before_bytes = await before_image.read()
        after_bytes  = await after_image.read()
        img1 = Image.open(io.BytesIO(before_bytes)).convert("RGB")
        img2 = Image.open(io.BytesIO(after_bytes)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400,
        detail="Could not read one or both image files")

    result = predict(img1, img2, model)

    return {
        "status":        "success",
        "before_image":  before_image.filename,
        "after_image":   after_image.filename,
        **result
    }