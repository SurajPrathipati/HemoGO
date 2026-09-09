import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from database import get_db
from auth.dependencies import get_current_user
from models import (
    BloodRequest,
    RecipientProfile,
    Hospital,
    User,
    DonorProfile,
    DonorMatch,
    RequestApproval,
)
from matching_service import run_donor_matching
from notification_router import create_notification

router = APIRouter(
    prefix="/api/requests",
    tags=["Blood Requests"],
)


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class BloodRequestCreate(BaseModel):
    hospital_id: int
    blood_group: str
    component_type: str = "WHOLE_BLOOD"
    units_required: int = Field(gt=0, le=20)
    urgency: str
    medical_reason: str | None = None
    patient_latitude: float
    patient_longitude: float


class RequestApprovalInput(BaseModel):
    remarks: Optional[str] = "Approved by emergency response administrator"


class RequestRejectionInput(BaseModel):
    remarks: Optional[str] = None
    reason: Optional[str] = None

    def get_remarks(self) -> str:
        return (self.remarks or self.reason or "Clinical review criteria not met").strip()


# ============================================================
# CONSTANTS
# ============================================================

ALLOWED_BLOOD_GROUPS = {
    "A_POSITIVE",
    "A_NEGATIVE",
    "B_POSITIVE",
    "B_NEGATIVE",
    "AB_POSITIVE",
    "AB_NEGATIVE",
    "O_POSITIVE",
    "O_NEGATIVE",
}

ALLOWED_COMPONENTS = {
    "WHOLE_BLOOD",
    "PRBC",
    "PLASMA",
    "PLATELETS",
    "CRYOPRECIPITATE",
}

ALLOWED_URGENCY = {
    "GENERAL",
    "CRITICAL",
    "EMERGENCY",
}


def _format_request_item(item: BloodRequest, db: Session):
    hospital = db.get(Hospital, item.hospital_id)
    recipient_user = db.get(User, item.recipient_id)

    # Check for assigned or accepted donor
    assigned_donor_info = None
    active_match = db.scalar(
        select(DonorMatch)
        .where(
            DonorMatch.request_id == item.id,
            DonorMatch.status.in_(["ACCEPTED", "ASSIGNED", "COMPLETED"]),
        )
    )
    if active_match:
        donor_prof = db.get(DonorProfile, active_match.donor_id)
        if donor_prof:
            donor_user = db.get(User, donor_prof.user_id)
            assigned_donor_info = {
                "match_id": active_match.id,
                "donor_id": donor_prof.id,
                "name": donor_user.full_name if donor_user else "Registered Donor",
                "phone": donor_user.phone if donor_user else "",
                "blood_group": donor_prof.blood_group,
                "match_score": active_match.match_score,
                "distance_km": active_match.distance_km,
                "estimated_time_minutes": active_match.estimated_travel_minutes,
                "status": active_match.status,
            }

    # Count notified matches
    match_count = db.scalar(
        select(DonorMatch)
        .where(DonorMatch.request_id == item.id)
    )

    return {
        "id": item.id,
        "request_code": item.request_code,
        "recipient_id": item.recipient_id,
        "recipient_name": recipient_user.full_name if recipient_user else "Recipient",
        "hospital_id": item.hospital_id,
        "hospital_name": hospital.name if hospital else f"Hospital #{item.hospital_id}",
        "hospital_city": hospital.city if hospital else "Hyderabad",
        "hospital_address": hospital.address_line if hospital else "",
        "blood_group": item.blood_group,
        "component_type": item.component_type,
        "units_required": item.units_required,
        "urgency": item.urgency,
        "medical_reason": item.medical_reason,
        "patient_latitude": float(item.patient_latitude),
        "patient_longitude": float(item.patient_longitude),
        "status": item.status,
        "admin_notes": item.admin_notes,
        "assigned_donor": assigned_donor_info,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "approved_at": item.approved_at.isoformat() if item.approved_at else None,
        "completed_at": item.completed_at.isoformat() if item.completed_at else None,
    }


# ============================================================
# CREATE BLOOD REQUEST
# ============================================================

@router.post("")
def create_blood_request(
    request: BloodRequestCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in ("RECIPIENT", "ADMIN"):
        raise HTTPException(
            status_code=403,
            detail="Only recipients can create blood requests",
        )

    # Verify recipient profile exists if recipient
    if current_user.role == "RECIPIENT":
        recipient = db.scalar(
            select(RecipientProfile).where(
                RecipientProfile.user_id == current_user.id
            )
        )
        if not recipient:
            # Create a basic profile if missing
            recipient = RecipientProfile(
                user_id=current_user.id,
                blood_group=request.blood_group.upper() if request.blood_group in ALLOWED_BLOOD_GROUPS else None,
            )
            db.add(recipient)
            db.flush()

    hospital = db.scalar(
        select(Hospital).where(
            Hospital.id == request.hospital_id,
            Hospital.is_active == True,
        )
    )

    if not hospital:
        raise HTTPException(
            status_code=404,
            detail="Hospital not found or inactive",
        )

    blood_group = request.blood_group.upper()
    if blood_group not in ALLOWED_BLOOD_GROUPS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid blood group: {blood_group}",
        )

    component_type = request.component_type.upper()
    if component_type not in ALLOWED_COMPONENTS:
        raise HTTPException(
            status_code=400,
            detail="Invalid component type",
        )

    urgency = request.urgency.upper()
    if urgency not in ALLOWED_URGENCY:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid urgency level: {urgency}. Must be GENERAL, CRITICAL, or EMERGENCY.",
        )

    request_code = f"HG-{uuid.uuid4().hex[:10].upper()}"

    blood_request = BloodRequest(
        request_code=request_code,
        recipient_id=current_user.id,
        hospital_id=request.hospital_id,
        blood_group=blood_group,
        component_type=component_type,
        units_required=request.units_required,
        urgency=urgency,
        medical_reason=request.medical_reason,
        patient_latitude=request.patient_latitude,
        patient_longitude=request.patient_longitude,
        status="PENDING_ADMIN",
    )

    try:
        db.add(blood_request)
        db.commit()
        db.refresh(blood_request)

        # Notify recipient
        create_notification(
            db,
            user_id=current_user.id,
            request_id=blood_request.id,
            notification_type="BLOOD_REQUEST",
            title="Emergency Request Created",
            message=f"Request {request_code} for {blood_request.units_required} units ({blood_request.blood_group}) registered and awaiting verification.",
        )

        # Notify admin team
        admins = db.scalars(select(User).where(User.role == "ADMIN")).all()
        for admin in admins:
            create_notification(
                db,
                user_id=admin.id,
                request_id=blood_request.id,
                notification_type="REQUEST_APPROVAL",
                title="New Emergency Request",
                message=f"Request {request_code} ({blood_request.units_required} units {blood_request.blood_group}) submitted for verification.",
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "success": True,
        "message": "Emergency blood request registered with status PENDING_ADMIN",
        "request": _format_request_item(blood_request, db),
    }


# ============================================================
# GET BLOOD REQUESTS (Recipient's own OR Admin view)
# ============================================================

@router.get("")
def get_blood_requests(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(BloodRequest)

    if current_user.role == "ADMIN":
        # Admin can view all requests
        if status_filter:
            query = query.where(BloodRequest.status == status_filter.upper())
    elif current_user.role == "RECIPIENT":
        # Recipient sees only their own requests
        query = query.where(BloodRequest.recipient_id == current_user.id)
        if status_filter:
            query = query.where(BloodRequest.status == status_filter.upper())
    else:
        raise HTTPException(
            status_code=403,
            detail="Access restricted to recipients and administrators",
        )

    query = query.order_by(BloodRequest.created_at.desc())
    requests = db.scalars(query).all()

    return {
        "success": True,
        "count": len(requests),
        "requests": [_format_request_item(item, db) for item in requests],
    }


# ============================================================
# GET SINGLE BLOOD REQUEST DETAILS
# ============================================================

@router.get("/{request_id}")
def get_blood_request_detail(
    request_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    blood_req = db.get(BloodRequest, request_id)
    if not blood_req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    if current_user.role == "RECIPIENT" and blood_req.recipient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this request")

    formatted = _format_request_item(blood_req, db)

    # Fetch matches
    matches = db.scalars(
        select(DonorMatch)
        .where(DonorMatch.request_id == request_id)
        .order_by(DonorMatch.priority_rank.asc())
    ).all()

    match_list = []
    for m in matches:
        dp = db.get(DonorProfile, m.donor_id)
        user = db.get(User, dp.user_id) if dp else None
        match_list.append({
            "id": m.id,
            "priority_rank": m.priority_rank,
            "donor_id": m.donor_id,
            "donor_name": user.full_name if user else f"Donor #{m.donor_id}",
            "blood_group": dp.blood_group if dp else "",
            "match_score": m.match_score,
            "distance_km": m.distance_km,
            "estimated_travel_minutes": m.estimated_travel_minutes,
            "status": m.status,
            "notification_sent_at": m.notification_sent_at.isoformat() if m.notification_sent_at else None,
        })

    formatted["matches"] = match_list
    return {
        "success": True,
        "request": formatted,
    }


# ============================================================
# ADMIN: APPROVE REQUEST & INITIATE MATCHING
# ============================================================

@router.post("/{request_id}/approve")
def approve_and_match(
    request_id: int,
    approval_input: RequestApprovalInput = RequestApprovalInput(),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Only administrators can approve blood requests")

    blood_req = db.get(BloodRequest, request_id)
    if not blood_req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    if blood_req.status not in ("PENDING_ADMIN", "REJECTED"):
        raise HTTPException(status_code=400, detail=f"Request cannot be approved from status: {blood_req.status}")

    now = datetime.now()
    blood_req.status = "MATCHING"
    blood_req.approved_at = now
    blood_req.admin_notes = approval_input.remarks

    # Record in request_approvals
    approval = RequestApproval(
        request_id=request_id,
        admin_id=current_user.id,
        decision="APPROVED",
        remarks=approval_input.remarks,
        decided_at=now,
    )
    db.add(approval)
    db.commit()

    # Trigger prototype matching engine
    matched_donors = run_donor_matching(request_id, db)

    # Notify recipient
    create_notification(
        db,
        user_id=blood_req.recipient_id,
        request_id=blood_req.id,
        notification_type="REQUEST_APPROVAL",
        title="Request Approved — Matching Started",
        message=f"Request {blood_req.request_code} approved. Matching engine identified {len(matched_donors)} compatible donors.",
    )

    # Notify matched donors
    for m in matched_donors:
        dp = db.get(DonorProfile, m["donor_id"])
        if dp and dp.user_id:
            create_notification(
                db,
                user_id=dp.user_id,
                request_id=blood_req.id,
                notification_type="DONOR_MATCH",
                title="🚨 Urgent Emergency Blood Match",
                message=f"Emergency requirement for {blood_req.units_required} units of {blood_req.blood_group} at {m.get('hospital_name', 'Verified Hospital')} ({m.get('distance_km')} km away).",
            )
    db.commit()

    db.refresh(blood_req)
    return {
        "success": True,
        "message": "Blood request approved. Intelligent matching executed.",
        "request": _format_request_item(blood_req, db),
        "matches_count": len(matched_donors),
        "matches": matched_donors,
    }


# ============================================================
# ADMIN: REJECT REQUEST
# ============================================================

@router.post("/{request_id}/reject")
def reject_blood_request(
    request_id: int,
    rejection_input: RequestRejectionInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Only administrators can reject blood requests")

    blood_req = db.get(BloodRequest, request_id)
    if not blood_req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    now = datetime.now()
    remarks_text = rejection_input.get_remarks()
    blood_req.status = "REJECTED"
    blood_req.admin_notes = remarks_text

    approval = RequestApproval(
        request_id=request_id,
        admin_id=current_user.id,
        decision="REJECTED",
        remarks=remarks_text,
        decided_at=now,
    )
    db.add(approval)

    # Notify recipient of rejection
    create_notification(
        db,
        user_id=blood_req.recipient_id,
        request_id=blood_req.id,
        notification_type="REQUEST_APPROVAL",
        title="Blood Request Rejected",
        message=f"Request {blood_req.request_code} was rejected. Review notes: {remarks_text}",
    )

    db.commit()
    db.refresh(blood_req)

    return {
        "success": True,
        "message": "Blood request rejected.",
        "request": _format_request_item(blood_req, db),
    }


# ============================================================
# COMPLETE REQUEST (Hospital Coordination / Completion)
# ============================================================

@router.post("/{request_id}/complete")
def complete_blood_request(
    request_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in ("ADMIN", "RECIPIENT", "HOSPITAL_STAFF"):
        raise HTTPException(status_code=403, detail="Permission denied to complete request")

    blood_req = db.get(BloodRequest, request_id)
    if not blood_req:
        raise HTTPException(status_code=404, detail="Blood request not found")

    if blood_req.status != "DONOR_ASSIGNED":
        raise HTTPException(status_code=400, detail="Only requests with an assigned donor can be completed")

    now = datetime.now()
    blood_req.status = "COMPLETED"
    blood_req.completed_at = now

    # Update assigned match to COMPLETED
    assigned_match = db.scalar(
        select(DonorMatch).where(
            DonorMatch.request_id == request_id,
            DonorMatch.status.in_(["ACCEPTED", "ASSIGNED"]),
        )
    )
    if assigned_match:
        assigned_match.status = "COMPLETED"
        dp = db.get(DonorProfile, assigned_match.donor_id)
        if dp:
            dp.successful_donations = (dp.successful_donations or 0) + 1
            dp.total_completed_requests = (dp.total_completed_requests or 0) + 1
            dp.last_donation_at = now
            if dp.user_id:
                create_notification(
                    db,
                    user_id=dp.user_id,
                    request_id=blood_req.id,
                    notification_type="DONATION_UPDATE",
                    title="Blood Donation Completed",
                    message=f"Thank you for saving a life! Donation coordination completed for request {blood_req.request_code}.",
                )

    # Notify recipient
    create_notification(
        db,
        user_id=blood_req.recipient_id,
        request_id=blood_req.id,
        notification_type="DONATION_UPDATE",
        title="Transfusion Complete",
        message=f"Hospital coordination finalized for request {blood_req.request_code}. Blood units successfully administered.",
    )

    db.commit()
    db.refresh(blood_req)

    return {
        "success": True,
        "message": "Hospital coordination finalized. Emergency blood request completed.",
        "request": _format_request_item(blood_req, db),
    }