"""
MedFed FastAPI Application
Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import connect_db, disconnect_db
from app.logging_config import setup_logging

# Auth + API routes
from app.auth.routes import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.hospitals import router as hospitals_router
from app.api.training import router as training_router
from app.api.predictions import router as predictions_router
from app.api.security import router as security_router
from app.api.analytics import router as analytics_router
from app.api.experiments import router as experiments_router
from app.api.datasets import router as datasets_router
from app.api.audit import router as audit_router
from app.api.admin import router as admin_router

setup_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("=== MedFed Server Starting ===")
    logger.info("Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI")
    logger.info("For Educational and Research Purposes Only.")
    try:
        await connect_db()
        await _seed_demo_users()
        # Restore previous training sessions from MongoDB
        from app.federated.server import get_federated_server
        await get_federated_server().load_sessions_from_db()
    except Exception as e:
        logger.warning(f"DB startup issue (non-fatal): {e}")
    yield
    # Shutdown
    await disconnect_db()
    logger.info("=== MedFed Server Stopped ===")


app = FastAPI(
    title="MedFed API",
    description=(
        "Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI. "
        "Simulated Federated Healthcare Environment. For Educational and Research Purposes Only."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
# CORS — allow frontend origins explicitly (wildcard + credentials is rejected by browsers)
# Using relative-URL axios calls through Vite proxy, but keeping direct calls allowed too
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
        "http://127.0.0.1:3000",
    ] + [o.strip() for o in settings.CORS_ORIGINS if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please check server logs."},
    )


# Include routers
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(hospitals_router)
app.include_router(training_router)
app.include_router(predictions_router)
app.include_router(security_router)
app.include_router(analytics_router)
app.include_router(experiments_router)
app.include_router(datasets_router)
app.include_router(audit_router)
app.include_router(admin_router)


@app.get("/")
async def root():
    return {
        "name": "MedFed",
        "title": "Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI",
        "tagline": "Secure Healthcare AI Without Sharing Patient Data",
        "version": "1.0.0",
        "status": "running",
        "disclaimer": "Simulated Federated Healthcare Environment. For Educational and Research Purposes Only.",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "medfed-api"}


async def _seed_demo_users():
    """Create demo accounts if they don't exist. Passwords from env or secure defaults."""
    import os
    import uuid
    from datetime import datetime, timezone
    from app.database import get_db
    from app.auth.security import hash_password

    db = get_db()
    demo_users = [
        {
            "email": os.getenv("ADMIN_EMAIL", "admin@medfed.ai"),
            "password": os.getenv("ADMIN_PASSWORD", "MedFed@Admin2024"),
            "full_name": "MedFed Administrator",
            "role": "admin",
        },
        {
            "email": os.getenv("RESEARCHER_EMAIL", "researcher@medfed.ai"),
            "password": os.getenv("RESEARCHER_PASSWORD", "MedFed@Research2024"),
            "full_name": "Research Scientist",
            "role": "researcher",
        },
        {
            "email": os.getenv("HOSPITAL_EMAIL", "hospital@medfed.ai"),
            "password": os.getenv("HOSPITAL_PASSWORD", "MedFed@Hospital2024"),
            "full_name": "Hospital Client",
            "role": "hospital_client",
        },
    ]

    for u in demo_users:
        existing = await db.users.find_one({"email": u["email"]})
        if not existing:
            await db.users.insert_one({
                "user_id": str(uuid.uuid4()),
                "email": u["email"],
                "password_hash": hash_password(u["password"]),
                "full_name": u["full_name"],
                "role": u["role"],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "is_active": True,
            })
            logger.info(f"Demo user created: {u['email']} (role: {u['role']})")
