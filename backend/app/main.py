
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import engine
from app.api.auth import router as auth_router


app = FastAPI(
    title="PlacementPilot API",
    description="Backend API for the PlacementPilot platform",
    version="1.0.0",
)


app.include_router(auth_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to PlacementPilot API!",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
    }


@app.get("/health/database")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "placementpilot_db",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed. Check backend configuration.",
        )
