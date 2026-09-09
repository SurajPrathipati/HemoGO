from fastapi import FastAPI
from sqlalchemy import text

from auth.router import router as auth_router
from donor_router import router as donor_router
from request_router import router as request_router

from database import engine

from models import (
    User,
    DonorProfile,
    DonorAvailability,
    RecipientProfile,
    Hospital,
    HospitalStaff,
    BloodBank,
    BloodBankStaff,
    BloodRequest,
    RequestApproval,
    Donation,
    DonorMatch,
    DonorResponse,
    Conversation,
    ConversationParticipant,
    Message,
    Notification,
    ContactAccessLog,
    DonorContactConsent,
    AuditLog,
)


app = FastAPI(
    title="HemoGo API",
    description="Intelligent Emergency Blood Response Ecosystem",
    version="1.0.0",
)


# ==========================================
# API ROUTERS
# ==========================================

# Authentication
app.include_router(auth_router)

# Donor
app.include_router(donor_router)

# Blood Requests
app.include_router(request_router)


# ==========================================
# ROOT
# ==========================================

@app.get("/")
def root():
    return {
        "success": True,
        "message": "Welcome to HemoGo API",
        "service": "HemoGo API",
        "version": "1.0.0",
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/api/health")
def health():
    return {
        "success": True,
        "message": "HemoGo backend is running",
        "service": "HemoGo API",
    }


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

@app.get("/api/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            database = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

        return {
            "success": True,
            "message": "MySQL database connection is working",
            "database": database,
        }

    except Exception as e:
        return {
            "success": False,
            "message": "MySQL database connection failed",
            "error": str(e),
        }