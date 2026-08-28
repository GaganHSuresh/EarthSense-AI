import requests
import os
import base64
from datetime import datetime, timedelta
from PIL import Image
import io


def get_access_token() -> str:
    """Get OAuth token from Copernicus Data Space."""
    client_id     = os.getenv("COPERNICUS_CLIENT_ID", "")
    client_secret = os.getenv("COPERNICUS_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        raise ValueError(
            "COPERNICUS_CLIENT_ID and COPERNICUS_CLIENT_SECRET "
            "must be set in .env file. "
            "Register free at https://dataspace.copernicus.eu/"
        )

    response = requests.post(
        "https://identity.dataspace.copernicus.eu/auth/realms/"
        "CDSE/protocol/openid-connect/token",
        data={
            "grant_type":    "client_credentials",
            "client_id":     client_id,
            "client_secret": client_secret,
        },
        timeout=15
    )
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_sentinel2_image(
    lat: float,
    lon: float,
    size_km: float = 10
) -> tuple:
    """
    Downloads a real Sentinel-2 true colour image
    centred on the given coordinates.
    size_km controls the area side length in km.
    Returns a PIL Image ready for AI analysis.
    """
    token = get_access_token()

    # Convert km to degrees (approximate)
    delta = size_km / 111.0

    bbox = [
        lon - delta, lat - delta,
        lon + delta, lat + delta
    ]

    # Date range — last 10 days for best chance of cloud-free image
    end_date   = datetime.utcnow().strftime("%Y-%m-%dT00:00:00Z")
    start_date = (datetime.utcnow() - timedelta(days=10)
                  ).strftime("%Y-%m-%dT00:00:00Z")

    payload = {
        "input": {
            "bounds": {
                "bbox": bbox,
                "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"}
            },
            "data": [{
                "type": "sentinel-2-l2a",
                "dataFilter": {
                    "timeRange": {
                        "from": start_date,
                        "to":   end_date
                    },
                    "mosaickingOrder": "leastCC"   # least cloud cover
                }
            }]
        },
        "output": {
            "width":  512,
            "height": 512,
            "responses": [{
                "identifier": "default",
                "format": {"type": "image/jpeg"}
            }]
        },
        "evalscript": """
            //VERSION=3
            function setup() {
                return {
                    input: ["B04", "B03", "B02"],
                    output: { bands: 3, sampleType: "AUTO" }
                };
            }
            function evaluatePixel(sample) {
                return [
                    2.5 * sample.B04,
                    2.5 * sample.B03,
                    2.5 * sample.B02
                ];
            }
        """
    }

    response = requests.post(
        "https://sh.dataspace.copernicus.eu/api/v1/process",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json"
        },
        json=payload,
        timeout=30
    )
    response.raise_for_status()

    image = Image.open(io.BytesIO(response.content)).convert("RGB")
    
    # DIAGNOSTIC — save every fetched image so we can inspect it directly
    debug_path = os.path.join(os.path.dirname(__file__), "../data/last_fetched_satellite.png")
    image.save(debug_path)
    print(f"[DEBUG] Saved fetched image to {debug_path} — size: {image.size}, mode: {image.mode}")
    print(f"[INFO] Image date range searched: {start_date} to {end_date}")
    
    return image, start_date, end_date


def fetch_and_encode(lat: float, lon: float) -> dict:
    """
    Fetches real satellite image and returns it as
    base64 string (for sending to frontend) plus PIL Image.
    """
    image, start_date, end_date = fetch_sentinel2_image(lat, lon)
    buf       = io.BytesIO()
    image.save(buf, format="JPEG", quality=85)
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("utf-8")
    return {"image": image, "base64": b64, "image_date_range": f"{start_date} to {end_date}"}