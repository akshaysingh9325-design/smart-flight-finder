import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import engine, Base, SessionLocal
import app.models  # Register all SQLAlchemy models
from app.routers import health, airports, flights, users, history, bookings

# Path to built React frontend
FRONTEND_DIST_DIR = Path(
    os.getenv(
        "FRONTEND_DIST",
        str(Path(__file__).resolve().parent.parent.parent / "frontend" / "dist")
    )
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup & shutdown lifecycle management:
    - Verifies tables
    - Auto-seeds airports & airlines if database is freshly deployed
    """
    # 1. Create tables
    Base.metadata.create_all(bind=engine)

    # 2. Check if database needs initial seeding
    try:
        with SessionLocal() as db:
            count = db.execute(text("SELECT count(*) FROM airports;")).scalar() or 0
            if count == 0:
                print("Fresh database detected (0 airports). Running automatic initial seed...")
                from scripts.import_airports import import_airports_and_airlines
                import_airports_and_airlines()
                print("Auto-seeding completed successfully!")
            else:
                db_label = "PostgreSQL" if engine.dialect.name == "postgresql" else "SQLite"
                print(f"{db_label} database connected. Indexed airports: {count}")
    except Exception as e:
        print(f"Database check warning during startup: {e}")

    yield

app = FastAPI(
    title="Smart Flight Finder API",
    description="Global flight ticket comparison, airport search, and intelligent recommendation platform.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS - allow any localhost/127.0.0.1 port for dev + configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS or ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(health.router)
app.include_router(airports.router)
app.include_router(flights.router)
app.include_router(flights.api_router)
app.include_router(users.router)
app.include_router(history.router)
app.include_router(bookings.router)

# Mount static assets if frontend dist directory exists
if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    # Serve index.html for root and SPA routes (excluding API routes and docs)
    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        # Allow FastAPI docs and OpenAPI json to proceed
        if full_path in ("docs", "redoc", "openapi.json"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        
        # Check if a specific file exists in dist (e.g. favicon, robots.txt)
        file_path = FRONTEND_DIST_DIR / full_path
        if full_path and file_path.is_file():
            return FileResponse(file_path)

        # Fallback to index.html for client-side routing
        index_file = FRONTEND_DIST_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)

        return JSONResponse(
            status_code=404,
            content={"message": "Frontend build not found. Run 'npm run build' in frontend folder."}
        )
else:
    @app.get("/")
    def root():
        return {
            "message": "Welcome to Smart Flight Finder API",
            "documentation": "/docs",
            "health": "/health",
            "frontend": "Build frontend with 'npm run build' to enable unified SPA hosting.",
            "status": "online"
        }
