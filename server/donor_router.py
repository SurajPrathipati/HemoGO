from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import DonorProfile, DonorAvailability
from auth.dependencies import get_current_user


router = APIRouter(
    prefix="/api/donor",
    tags=["Donor"],
)


@router.get("/profile")
def get_donor_profile(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "DONOR":
        raise HTTPException(
            status_code=403,
            detail="Only donors can access this profile",
        )

    donor = db.scalar(
        select(DonorProfile).where(
            DonorProfile.user_id == current_user.id
        )
    )

    if not donor:
        raise HTTPException(
            status_code=404,
            detail="Donor profile not found",
        )

    return {
        "success": True,
        "profile": {
            "id": donor.id,
            "user_id": donor.user_id,
            "blood_group": donor.blood_group,
            "date_of_birth": donor.date_of_birth,
            "gender": donor.gender,
            "preliminary_eligible": donor.preliminary_eligible,
            "medically_verified": donor.medically_verified,
            "donor_status": donor.donor_status,
            "dnd_enabled": donor.dnd_enabled,
            "last_donation_at": donor.last_donation_at,
            "next_eligible_at": donor.next_eligible_at,
            "successful_donations": donor.successful_donations,
            "total_accepted_requests": donor.total_accepted_requests,
            "total_completed_requests": donor.total_completed_requests,
        },
    }


@router.get("/availability")
def get_donor_availability(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "DONOR":
        raise HTTPException(
            status_code=403,
            detail="Only donors can access availability",
        )

    donor = db.scalar(
        select(DonorProfile).where(
            DonorProfile.user_id == current_user.id
        )
    )

    if not donor:
        raise HTTPException(
            status_code=404,
            detail="Donor profile not found",
        )

    availability = db.scalar(
        select(DonorAvailability).where(
            DonorAvailability.donor_id == donor.id
        )
    )

    if not availability:
        availability = DonorAvailability(
            donor_id=donor.id,
            is_available=True,
            dnd_enabled=False,
        )

        db.add(availability)
        db.commit()
        db.refresh(availability)

    return {
        "success": True,
        "availability": {
            "donor_id": availability.donor_id,
            "is_available": availability.is_available,
            "dnd_enabled": availability.dnd_enabled,
            "availability_updated_at": availability.availability_updated_at,
        },
    }


@router.put("/availability")
def update_donor_availability(
    is_available: bool,
    dnd_enabled: bool = False,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "DONOR":
        raise HTTPException(
            status_code=403,
            detail="Only donors can update availability",
        )

    donor = db.scalar(
        select(DonorProfile).where(
            DonorProfile.user_id == current_user.id
        )
    )

    if not donor:
        raise HTTPException(
            status_code=404,
            detail="Donor profile not found",
        )

    availability = db.scalar(
        select(DonorAvailability).where(
            DonorAvailability.donor_id == donor.id
        )
    )

    if not availability:
        availability = DonorAvailability(
            donor_id=donor.id,
        )
        db.add(availability)

    availability.is_available = is_available
    availability.dnd_enabled = dnd_enabled

    # Keep the main donor profile status synchronized.
    donor.dnd_enabled = dnd_enabled
    donor.donor_status = "ACTIVE" if is_available and not dnd_enabled else "INACTIVE"

    db.commit()
    db.refresh(availability)

    return {
        "success": True,
        "message": "Donor availability updated",
        "availability": {
            "donor_id": availability.donor_id,
            "is_available": availability.is_available,
            "dnd_enabled": availability.dnd_enabled,
            "donor_status": donor.donor_status,
        },
    }