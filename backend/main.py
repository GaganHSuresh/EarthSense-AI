from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from routers import (
    lulc,
    disaster,
    ndvi,
    change_detection,
    analyze,
    protection,
    report,
    diagnostics
)
import os

load_dotenv()

app = FastAPI(
    title="EarthSense AI API",
    description="Satellite Image Analysis + Civilian Protection Mapping",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(lulc.router)
app.include_router(disaster.router)
app.include_router(ndvi.router)
app.include_router(change_detection.router)
app.include_router(analyze.router)
app.include_router(protection.router)
app.include_router(report.router)
app.include_router(diagnostics.router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Serve React production build
frontend_build = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "build")
)

if os.path.exists(frontend_build):
    app.mount(
        "/static",
        StaticFiles(directory=os.path.join(frontend_build, "static")),
        name="static"
    )


@app.get("/")
def root():
    index_file = os.path.join(frontend_build, "index.html")

    if os.path.exists(index_file):
        return FileResponse(index_file)

    return {
        "message": "EarthSense AI backend is running",
        "version": "1.0.0",
        "modules": [
            "LULC Classification",
            "Disaster Detection",
            "NDVI Analysis",
            "Change Detection",
            "Civilian Protection Mapping"
        ]
    }