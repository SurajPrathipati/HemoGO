from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from database import get_db
from models import (
    DonorProfile,
    DonorAvailability,
    DonorLocation,
    DonorMatch,
    DonorResponse,
    BloodRequest,
    Hospital,
    User,
)
from auth.dependencies import get_current_user
from notification_router import create_notification


router = APIRouter(
    prefix="/api/donor",
    tags=["Donor"],
)


class MatchResponseInput(BaseModel):
    response: str = Field(description="ACCEPTED or DECLINED")
    reason: Optional[str] = None


class AvailabilityUpdateInput(BaseModel):
    is_available: Optional[bool] = None
    dnd_enabled: Optional[bool] = None


class DonorProfileUpdateInput(BaseModel):
    blood_group: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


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

    availability = db.scalar(
        select(DonorAvailability).where(
            DonorAvailability.donor_id == donor.id
        )
    )

    loc = db.scalar(
        select(DonorLocation)
        .where(DonorLocation.donor_id == donor.id)
        .order_by(desc(DonorLocation.recorded_at))
    )

    return {
        "success": True,
        "profile": {
            "id": donor.id,
            "user_id": donor.user_id,
            "name": current_user.full_name,
            "email": current_user.email,
            "phone": current_user.phone,
            "blood_group": donor.blood_group,
            "date_of_birth": donor.date_of_birth.isoformat() if donor.date_of_birth else None,
            "gender": donor.gender,
            "preliminary_eligible": donor.preliminary_eligible,
            "medically_verified": donor.medically_verified,
            "donor_status": donor.donor_status,
            "dnd_enabled": donor.dnd_enabled,
            "is_available": availability.is_available if availability else True,
            "latitude": float(loc.latitude) if loc else 17.4120,
            "longitude": float(loc.longitude) if loc else 78.4080,
            "last_donation_at": donor.last_donation_at.isoformat() if donor.last_donation_at else None,
            "next_eligible_at": donor.next_eligible_at.isoformat() if donor.next_eligible_at else None,
            "successful_donations": donor.successful_donations,
            "total_accepted_requests": donor.total_accepted_requests,
            "total_completed_requests": donor.total_completed_requests,
        },
    }


@router.put("/profile")
def update_donor_profile(
    data: DonorProfileUpdateInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "DONOR":
        raise HTTPException(
            status_code=403,
            detail="Only donors can update this profile",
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

    if data.full_name and data.full_name.strip():
        current_user.full_name = data.full_name.strip()
    if data.phone and data.phone.strip():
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
    if data.blood_group:
        donor.blood_group = data.blood_group.upper()
    if data.gender:
        donor.gender = data.gender.upper()
    if data.date_of_birth:
        try:
            from datetime import date as dt_date
            donor.date_of_birth = dt_date.fromisoformat(data.date_of_birth)
        except ValueError:
            pass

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
    db.refresh(donor)
    db.refresh(current_user)

    return {
        "success": True,
        "message": "Donor profile updated successfully in MySQL",
        "profile": get_donor_profile(current_user, db)["profile"],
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
            "availability_updated_at": availability.availability_updated_at.isoformat() if availability.availability_updated_at else None,
        },
    }


@router.put("/availability")
def update_donor_availability(
    payload: Optional[AvailabilityUpdateInput] = None,
    is_available: Optional[bool] = None,
    dnd_enabled: Optional[bool] = None,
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
            is_available=True,
            dnd_enabled=False,
        )
        db.add(availability)

    # Resolve values from payload or query params
    new_avail = availability.is_available
    if payload and payload.is_available is not None:
        new_avail = payload.is_available
    elif is_available is not None:
        new_avail = is_available

    new_dnd = availability.dnd_enabled
    if payload and payload.dnd_enabled is not None:
        new_dnd = payload.dnd_enabled
    elif dnd_enabled is not None:
        new_dnd = dnd_enabled

    availability.is_available = new_avail
    availability.dnd_enabled = new_dnd

    # Synchronize donor profile status
    donor.dnd_enabled = new_dnd
    donor.donor_status = "ACTIVE" if new_avail and not new_dnd else "INACTIVE"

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


@router.get("/matches")
def get_donor_matches(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns incoming and active emergency request matches for this donor.
    """
    if current_user.role != "DONOR":
        raise HTTPException(status_code=403, detail="Only donors can view matched requests")

    donor = db.scalar(
        select(DonorProfile).where(DonorProfile.user_id == current_user.id)
    )
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")

    matches = db.scalars(
        select(DonorMatch)
        .where(DonorMatch.donor_id == donor.id)
        .order_by(DonorMatch.created_at.desc())
    ).all()

    results = []
    for m in matches:
        req = db.get(BloodRequest, m.request_id)
        if not req:
            continue

        hosp = db.get(Hospital, req.hospital_id)
        results.append({
            "match_id": m.id,
            "request_id": req.id,
            "request_code": req.request_code,
            "blood_group": req.blood_group,
            "units_required": req.units_required,
            "urgency": req.urgency,
            "medical_reason": req.medical_reason,
            "hospital_name": hosp.name if hosp else f"Hospital #{req.hospital_id}",
            "hospital_city": hosp.city if hosp else "Hyderabad",
            "hospital_address": hosp.address_line if hosp else "",
            "distance_km": float(m.distance_km) if m.distance_km is not None else 4.2,
            "estimated_travel_minutes": m.estimated_travel_minutes or 15,
            "match_score": float(m.match_score),
            "match_status": m.status,
            "request_status": req.status,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        })

    return {
        "success": True,
        "count": len(results),
        "matches": results,
    }


@router.post("/matches/{match_id}/respond")
def respond_to_match(
    match_id: int,
    response_data: MatchResponseInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Donor accepts or declines an emergency request match.
    """
    if current_user.role != "DONOR":
        raise HTTPException(status_code=403, detail="Only donors can respond to matches")

    donor = db.scalar(
        select(DonorProfile).where(DonorProfile.user_id == current_user.id)
    )
    if not donor:
        raise HTTPException(status_code=404, detail="Donor profile not found")

    match_record = db.get(DonorMatch, match_id)
    if not match_record or match_record.donor_id != donor.id:
        raise HTTPException(status_code=404, detail="Match not found for this donor")

    resp_action = response_data.response.upper()
    if resp_action not in ("ACCEPTED", "DECLINED"):
        raise HTTPException(status_code=400, detail="Response must be ACCEPTED or DECLINED")

    now = datetime.now()

    # Record donor response
    donor_response = DonorResponse(
        match_id=match_id,
        donor_id=donor.id,
        response=resp_action,
        responded_at=now,
        reason=response_data.reason,
    )
    db.add(donor_response)

    blood_req = db.get(BloodRequest, match_record.request_id)

    if resp_action == "ACCEPTED":
        match_record.status = "ACCEPTED"
        match_record.response_at = now
        match_record.assigned_at = now

        if blood_req:
            blood_req.status = "DONOR_ASSIGNED"

            # Notify recipient
            create_notification(
                db,
                user_id=blood_req.recipient_id,
                request_id=blood_req.id,
                notification_type="DONOR_MATCH",
                title="Donor Assigned to Request",
                message=f"{current_user.full_name} accepted your request {blood_req.request_code}. Clinical dispatch is active.",
            )

        # Notify admins
        admins = db.scalars(select(User).where(User.role == "ADMIN")).all()
        for admin in admins:
            create_notification(
                db,
                user_id=admin.id,
                request_id=match_record.request_id,
                notification_type="DONOR_MATCH",
                title="Donor Assignment Confirmed",
                message=f"Donor {current_user.full_name} accepted request {blood_req.request_code if blood_req else match_id}.",
            )

        # Notify donor
        create_notification(
            db,
            user_id=current_user.id,
            request_id=match_record.request_id,
            notification_type="DONOR_MATCH",
            title="Match Accepted",
            message=f"You accepted request {blood_req.request_code if blood_req else ''}. Proceed to hospital blood bank for collection.",
        )

        donor.total_accepted_requests = (donor.total_accepted_requests or 0) + 1
        message = "Emergency blood request accepted! Hospital coordination in progress."
    else:
        match_record.status = "DECLINED"
        match_record.response_at = now

        create_notification(
            db,
            user_id=current_user.id,
            request_id=match_record.request_id,
            notification_type="DONOR_MATCH",
            title="Match Declined",
            message="You declined the emergency match. We will notify you for future requests.",
        )
        message = "Emergency match declined."

    db.commit()
    db.refresh(match_record)

    return {
        "success": True,
        "message": message,
        "match_id": match_record.id,
        "match_status": match_record.status,
        "request_status": blood_req.status if blood_req else None,
    }