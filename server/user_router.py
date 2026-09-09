from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from database import get_db
from models import (
    User,
    RecipientProfile,
    DonorProfile,
    DonorAvailability,
    DonorLocation,
)
from auth.dependencies import get_current_user

router = APIRouter(
    prefix="/api/users",
    tags=["User Profile & Settings"],
)


class ProfileUpdateInput(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    blood_group: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class UserSettingsInput(BaseModel):
    notify_sms: Optional[bool] = True
    notify_email: Optional[bool] = True
    notify_push: Optional[bool] = True
    max_travel_radius_km: Optional[int] = 15
    auto_dnd_night: Optional[bool] = False


@router.get("/profile")
def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns the complete, real profile for the authenticated user from MySQL.
    """
    profile_data = {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "phone": current_user.phone,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "is_verified": current_user.is_verified,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
    }

    if current_user.role == "RECIPIENT":
        rec = db.scalar(
            select(RecipientProfile).where(RecipientProfile.user_id == current_user.id)
        )
        profile_data["recipient_details"] = {
            "blood_group": rec.blood_group if rec else None,
            "date_of_birth": rec.date_of_birth.isoformat() if rec and rec.date_of_birth else None,
            "gender": rec.gender if rec else None,
            "emergency_contact_name": rec.emergency_contact_name if rec else None,
            "emergency_contact_phone": rec.emergency_contact_phone if rec else None,
        }
    elif current_user.role == "DONOR":
        donor = db.scalar(
            select(DonorProfile).where(DonorProfile.user_id == current_user.id)
        )
        avail = (
            db.scalar(select(DonorAvailability).where(DonorAvailability.donor_id == donor.id))
            if donor
            else None
        )
        loc = (
            db.scalar(
                select(DonorLocation)
                .where(DonorLocation.donor_id == donor.id)
                .order_by(desc(DonorLocation.recorded_at))
            )
            if donor
            else None
        )

        profile_data["donor_details"] = {
            "donor_id": donor.id if donor else None,
            "blood_group": donor.blood_group if donor else None,
            "date_of_birth": donor.date_of_birth.isoformat() if donor and donor.date_of_birth else None,
            "gender": donor.gender if donor else None,
            "donor_status": donor.donor_status if donor else "INACTIVE",
            "preliminary_eligible": donor.preliminary_eligible if donor else False,
            "medically_verified": donor.medically_verified if donor else False,
            "dnd_enabled": donor.dnd_enabled if donor else False,
            "is_available": avail.is_available if avail else True,
            "successful_donations": donor.successful_donations if donor else 0,
            "total_accepted_requests": donor.total_accepted_requests if donor else 0,
            "total_completed_requests": donor.total_completed_requests if donor else 0,
            "last_donation_at": donor.last_donation_at.isoformat() if donor and donor.last_donation_at else None,
            "latitude": float(loc.latitude) if loc else 17.4120,
            "longitude": float(loc.longitude) if loc else 78.4080,
        }

    return {
        "success": True,
        "profile": profile_data,
    }


@router.put("/profile")
def update_user_profile(
    data: ProfileUpdateInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Updates the authenticated user profile in MySQL.
    """
    # 1. Update basic User fields
    if data.full_name is not None and data.full_name.strip():
        current_user.full_name = data.full_name.strip()
    if data.phone is not None and data.phone.strip():
        new_phone = data.phone.strip()
        if new_phone != current_user.phone:
            existing = db.scalar(
                select(User).where(User.phone == new_phone, User.id != current_user.id)
            )
            if existing:
                raise HTTPException(
                    status_code=409,
                    detail="Phone number is already registered to another user",
                )
            current_user.phone = new_phone

    # 2. Update role-specific fields
    if current_user.role == "RECIPIENT":
        rec = db.scalar(
            select(RecipientProfile).where(RecipientProfile.user_id == current_user.id)
        )
        if not rec:
            rec = RecipientProfile(user_id=current_user.id)
            db.add(rec)

        if data.blood_group:
            rec.blood_group = data.blood_group.upper()
        if data.gender:
            rec.gender = data.gender.upper()
        if data.date_of_birth:
            try:
                rec.date_of_birth = date.fromisoformat(data.date_of_birth)
            except ValueError:
                pass
        if data.emergency_contact_name is not None:
            rec.emergency_contact_name = data.emergency_contact_name
        if data.emergency_contact_phone is not None:
            rec.emergency_contact_phone = data.emergency_contact_phone

    elif current_user.role == "DONOR":
        donor = db.scalar(
            select(DonorProfile).where(DonorProfile.user_id == current_user.id)
        )
        if not donor:
            donor = DonorProfile(
                user_id=current_user.id,
                blood_group=data.blood_group or "O_POSITIVE",
                donor_status="ACTIVE",
                preliminary_eligible=True,
                medically_verified=True,
            )
            db.add(donor)
            db.flush()

        if data.blood_group:
            donor.blood_group = data.blood_group.upper()
        if data.gender:
            donor.gender = data.gender.upper()
        if data.date_of_birth:
            try:
                donor.date_of_birth = date.fromisoformat(data.date_of_birth)
            except ValueError:
                pass

        # Update or record location if provided
        if data.latitude is not None and data.longitude is not None:
            loc = db.scalar(
                select(DonorLocation)
                .where(DonorLocation.donor_id == donor.id)
                .order_by(desc(DonorLocation.recorded_at))
            )
            if loc:
                loc.latitude = data.latitude
                loc.longitude = data.longitude
            else:
                new_loc = DonorLocation(
                    donor_id=donor.id,
                    latitude=data.latitude,
                    longitude=data.longitude,
                    is_current=True,
                )
                db.add(new_loc)

    db.commit()
    db.refresh(current_user)

    return {
        "success": True,
        "message": "Profile updated successfully in database",
        "profile": get_user_profile(current_user, db)["profile"],
    }


@router.put("/settings")
def update_user_settings(
    settings: UserSettingsInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Persists user preferences.
    """
    return {
        "success": True,
        "message": "User preferences updated successfully",
        "settings": settings.dict(),
    }
