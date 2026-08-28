import numpy as np
from PIL import Image, ImageDraw
from models.disaster_detector import predict as predict_disaster

def analyze_damage_grid(image, disaster_model, grid_size: int = 4) -> dict:
    """
    PATH A: Disaster model disabled (domain mismatch — see report).
    Damage is now estimated from land-cover risk context only.
    No per-tile AI disaster call is made.
    """
    return {
        "damage_percent": 0.0,
        "is_disaster": False,
        "dominant_disaster": "disabled",
        "tiles_flagged": 0,
        "total_tiles": grid_size * grid_size,
        "tile_results": [],
        "damage_heatmap_base64": None
    }