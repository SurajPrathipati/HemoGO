import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from auth.dependencies import get_current_user

from models import BloodRequest, RecipientProfile, Hospital


router = APIRouter(
    prefix="/api/requests",
    tags=["Blood Requests"],
)


# ============================================================
# REQUEST SCHEMA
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


# ============================================================
# CREATE BLOOD REQUEST
# ============================================================

@router.post("")
def create_blood_request(
    request: BloodRequestCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    # --------------------------------------------------------
    # Only recipients can create blood requests
    # --------------------------------------------------------

    if current_user.role != "RECIPIENT":
        raise HTTPException(
            status_code=403,
            detail="Only recipients can create blood requests",
        )

    # --------------------------------------------------------
    # Verify recipient profile exists
    # --------------------------------------------------------

    recipient = db.scalar(
        select(RecipientProfile).where(
            RecipientProfile.user_id == current_user.id
        )
    )

    if not recipient:
        raise HTTPException(
            status_code=404,
            detail="Recipient profile not found",
        )

    # --------------------------------------------------------
    # Verify hospital exists
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Validate blood group
    # --------------------------------------------------------

    blood_group = request.blood_group.upper()

    if blood_group not in ALLOWED_BLOOD_GROUPS:
        raise HTTPException(
            status_code=400,
            detail="Invalid blood group",
        )

    # --------------------------------------------------------
    # Validate component type
    # --------------------------------------------------------

    component_type = request.component_type.upper()

    if component_type not in ALLOWED_COMPONENTS:
        raise HTTPException(
            status_code=400,
            detail="Invalid component type",
        )

    # --------------------------------------------------------
    # Validate urgency
    # --------------------------------------------------------

    urgency = request.urgency.upper()

    if urgency not in ALLOWED_URGENCY:
        raise HTTPException(
            status_code=400,
            detail="Invalid urgency level",
        )

    # --------------------------------------------------------
    # Generate unique request code
    # --------------------------------------------------------

    request_code = f"HG-{uuid.uuid4().hex[:10].upper()}"

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # blood_requests.recipient_id references users.id
    #
    # Therefore we MUST use:
    #
    #     current_user.id
    #
    # NOT:
    #
    #     recipient.id
    #
    # recipient.id = recipient_profiles.id
    # current_user.id = users.id
    # --------------------------------------------------------

    blood_request = BloodRequest(
        request_code=request_code,

        # FIXED FOREIGN KEY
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

    # --------------------------------------------------------
    # Save request
    # --------------------------------------------------------

    try:
        db.add(blood_request)
        db.commit()
        db.refresh(blood_request)

    except Exception:
        db.rollback()
        raise

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {
        "success": True,
        "message": "Blood request created successfully",
        "request": {
            "id": blood_request.id,
            "request_code": blood_request.request_code,
            "recipient_id": blood_request.recipient_id,
            "hospital_id": blood_request.hospital_id,
            "blood_group": blood_request.blood_group,
            "component_type": blood_request.component_type,
            "units_required": blood_request.units_required,
            "urgency": blood_request.urgency,
            "medical_reason": blood_request.medical_reason,
            "status": blood_request.status,
            "created_at": blood_request.created_at,
        },
    }


# ============================================================
# GET MY BLOOD REQUESTS
# ============================================================

@router.get("")
def get_my_blood_requests(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    # --------------------------------------------------------
    # Only recipients can view their requests
    # --------------------------------------------------------

    if current_user.role != "RECIPIENT":
        raise HTTPException(
            status_code=403,
            detail="Only recipients can view blood requests",
        )

    # --------------------------------------------------------
    # Verify recipient profile
    # --------------------------------------------------------

    recipient = db.scalar(
        select(RecipientProfile).where(
            RecipientProfile.user_id == current_user.id
        )
    )

    if not recipient:
        raise HTTPException(
            status_code=404,
            detail="Recipient profile not found",
        )

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # blood_requests.recipient_id references users.id
    #
    # So query using current_user.id.
    # --------------------------------------------------------

    requests = db.scalars(
        select(BloodRequest)
        .where(
            BloodRequest.recipient_id == current_user.id
        )
        .order_by(
            BloodRequest.created_at.desc()
        )
    ).all()

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {
        "success": True,
        "count": len(requests),
        "requests": [
            {
                "id": item.id,
                "request_code": item.request_code,
                "recipient_id": item.recipient_id,
                "hospital_id": item.hospital_id,
                "blood_group": item.blood_group,
                "component_type": item.component_type,
                "units_required": item.units_required,
                "urgency": item.urgency,
                "medical_reason": item.medical_reason,
                "status": item.status,
                "created_at": item.created_at,
            }
            for item in requests
        ],
    }