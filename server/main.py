from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text, select, func
from sqlalchemy.orm import Session

from auth.router import router as auth_router
from donor_router import router as donor_router
from request_router import router as request_router
from hospital_router import router as hospital_router
from notification_router import router as notification_router
from user_router import router as user_router

from database import engine, get_db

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

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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

# Hospitals
app.include_router(hospital_router)

# Notifications
app.include_router(notification_router)

# User Profile & Settings
app.include_router(user_router)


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


# ==========================================
# SYSTEM METRICS & STATS
# ==========================================

@app.get("/api/stats")
def get_system_stats(db: Session = Depends(get_db)):
    """
    Returns live database metrics for the HemoGO response ecosystem.
    """
    total_hospitals = db.scalar(select(func.count(Hospital.id)).where(Hospital.is_active == True)) or 0
    total_requests = db.scalar(select(func.count(BloodRequest.id))) or 0
    active_requests = db.scalar(
        select(func.count(BloodRequest.id))
        .where(BloodRequest.status.notin_(["COMPLETED", "REJECTED", "CANCELLED"]))
    ) or 0
    completed_requests = db.scalar(
        select(func.count(BloodRequest.id)).where(BloodRequest.status == "COMPLETED")
    ) or 0
    available_donors = db.scalar(
        select(func.count(DonorAvailability.id))
        .join(DonorProfile, DonorAvailability.donor_id == DonorProfile.id)
        .where(
            DonorAvailability.is_available == True,
            DonorAvailability.dnd_enabled == False,
            DonorProfile.donor_status == "ACTIVE",
        )
    ) or 0

    return {
        "success": True,
        "hospitals_count": total_hospitals,
        "total_requests": total_requests,
        "active_requests": active_requests,
        "completed_requests": completed_requests,
        "available_donors": available_donors,
    }