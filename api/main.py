"""
Main FastAPI application entry point.
Configures CORS middleware, registers API routers, and mounts the frontend dashboard.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.routes import router as api_router

app = FastAPI(
    title="Household Energy Predictor & Recommender (Agentic AI PBL)",
    description="Collaborative Multi-Agent System for residential load forecasting and energy optimization. "
                "Context: Bharati Vidyapeeth (DU) College of Engineering, Pune - B.Tech (CSBS) Practical List (AY 2026-27).",
    version="1.0.0"
)

# CORS configuration to support external or local frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API endpoints
app.include_router(api_router)

# Mount frontend static directory
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_index():
        index_file = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "Frontend static file index.html not found"}

    @app.get("/dashboard")
    async def serve_dashboard():
        return await serve_index()
