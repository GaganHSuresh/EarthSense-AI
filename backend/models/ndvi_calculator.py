import numpy as np
from PIL import Image
import io
import base64
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors


def calculate_ndvi_from_rgb(image: Image.Image) -> dict:
    """
    Approximate NDVI from RGB satellite image.
    Uses Red channel as Red, Green channel approximates NIR.
    For real multispectral data, replace with actual NIR band.
    Formula: NDVI = (NIR - Red) / (NIR + Red)
    """
    img_array = np.array(image.convert("RGB"), dtype=np.float32)

    red   = img_array[:, :, 0] / 255.0
    green = img_array[:, :, 1] / 255.0  # approximates NIR in RGB-only images
    blue  = img_array[:, :, 2] / 255.0  # noqa: F841

    # Avoid division by zero
    denominator = green + red
    denominator = np.where(denominator == 0, 1e-10, denominator)

    ndvi = (green - red) / denominator
    ndvi = np.clip(ndvi, -1.0, 1.0)

    # ── Statistics ─────────────────────────────────────────────────────
    mean_ndvi = float(np.mean(ndvi))
    max_ndvi  = float(np.max(ndvi))
    min_ndvi  = float(np.min(ndvi))

    # ── Pixel-level category counts ────────────────────────────────────
    total_pixels = ndvi.size
    water_pct     = float(np.sum(ndvi < -0.1)  / total_pixels * 100)
    barren_pct    = float(np.sum((ndvi >= -0.1) & (ndvi < 0.2)) / total_pixels * 100)
    sparse_pct    = float(np.sum((ndvi >= 0.2)  & (ndvi < 0.4)) / total_pixels * 100)
    moderate_pct  = float(np.sum((ndvi >= 0.4)  & (ndvi < 0.6)) / total_pixels * 100)
    dense_pct     = float(np.sum(ndvi >= 0.6)   / total_pixels * 100)

    # ── Health classification ──────────────────────────────────────────
    if mean_ndvi >= 0.6:
        health_status = "Excellent"
        health_color  = "#27AE60"
    elif mean_ndvi >= 0.4:
        health_status = "Good"
        health_color  = "#82E0AA"
    elif mean_ndvi >= 0.2:
        health_status = "Moderate"
        health_color  = "#F4D03F"
    elif mean_ndvi >= 0.0:
        health_status = "Poor"
        health_color  = "#E67E22"
    else:
        health_status = "Water / Barren"
        health_color  = "#2980B9"

    # ── Generate colour map image ──────────────────────────────────────
    colormap_b64 = _generate_ndvi_colormap(ndvi)

    return {
        "mean_ndvi":       round(mean_ndvi, 4),
        "max_ndvi":        round(max_ndvi,  4),
        "min_ndvi":        round(min_ndvi,  4),
        "health_status":   health_status,
        "health_color":    health_color,
        "vegetation_breakdown": {
            "water_or_snow_pct":     round(water_pct,    2),
            "barren_land_pct":       round(barren_pct,   2),
            "sparse_vegetation_pct": round(sparse_pct,   2),
            "moderate_vegetation_pct": round(moderate_pct, 2),
            "dense_vegetation_pct":  round(dense_pct,    2)
        },
        "ndvi_colormap_base64": colormap_b64,
        "interpretation": _interpret_ndvi(mean_ndvi)
    }


def _generate_ndvi_colormap(ndvi_array: np.ndarray) -> str:
    """Create a colour-mapped NDVI image and return as base64 PNG."""
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "ndvi",
        ["#2980B9", "#F0F3F4", "#ABEBC6", "#27AE60", "#1E8449"],
        N=256
    )

    fig, ax = plt.subplots(figsize=(4, 4), dpi=80)
    im = ax.imshow(ndvi_array, cmap=cmap, vmin=-1, vmax=1)
    plt.colorbar(im, ax=ax, label="NDVI")
    ax.set_title("NDVI Map", fontsize=10)
    ax.axis("off")
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)

    return base64.b64encode(buf.read()).decode("utf-8")


def _interpret_ndvi(mean_ndvi: float) -> str:
    if mean_ndvi >= 0.6:
        return ("Dense healthy vegetation detected. "
                "This area has strong plant growth and good ecosystem health.")
    elif mean_ndvi >= 0.4:
        return ("Moderate to good vegetation cover. "
                "Most vegetation is healthy with some sparse areas.")
    elif mean_ndvi >= 0.2:
        return ("Sparse or stressed vegetation. "
                "Plants may be dry, degraded, or partially cleared.")
    elif mean_ndvi >= 0.0:
        return ("Very sparse vegetation. "
                "Mostly bare soil, urban surfaces, or dry land.")
    else:
        return ("Water bodies, snow, or barren land dominate this area. "
                "Little to no vegetation present.")