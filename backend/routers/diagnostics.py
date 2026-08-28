from fastapi import APIRouter, Query
import os

router = APIRouter(prefix="/api/diagnostics", tags=["Diagnostics"])


@router.get("/check-osm")
def check_osm(
    lat: float = Query(15.5527),
    lon: float = Query(32.5324),
    radius_km: float = Query(50)
):
    import requests

    radius_m = int(radius_km * 1000)
    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="hospital"](around:{radius_m},{lat},{lon});
      node["amenity"="school"](around:{radius_m},{lat},{lon});
    );
    out body;
    """

    try:
        response = requests.post(
            "http://overpass-api.de/api/interpreter",
            data={"data": query},
            timeout=30
        )
        try:
            element_count = len(response.json().get("elements", []))
        except Exception:
            element_count = "N/A — could not parse JSON"

        return {
            "status_code":     response.status_code,
            "response_length": len(response.text),
            "raw_preview":     response.text[:500],
            "element_count":   element_count
        }
    except requests.exceptions.Timeout:
        return {"error": "OVERPASS API TIMEOUT"}
    except requests.exceptions.ConnectionError as e:
        return {"error": f"CONNECTION FAILED — {str(e)}"}
    except Exception as e:
        return {"error": f"UNKNOWN ERROR — {str(e)}"}


@router.get("/check-satellite")
def check_satellite():
    client_id     = os.getenv("COPERNICUS_CLIENT_ID", "")
    client_secret = os.getenv("COPERNICUS_CLIENT_SECRET", "")

    if not client_id or not client_secret or "your-client" in client_id:
        return {
            "configured": False,
            "error": "COPERNICUS_CLIENT_ID / SECRET not set properly in .env"
        }

    import requests
    try:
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
        return {
            "configured":     True,
            "status_code":    response.status_code,
            "token_received": "access_token" in response.text,
            "raw_preview":    response.text[:300]
        }
    except Exception as e:
        return {"configured": True, "error": str(e)}