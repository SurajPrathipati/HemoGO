from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import User, DonorProfile, RecipientProfile, DonorAvailability, DonorLocation
from notification_router import create_notification

from .schemas import (
    RegisterRequest,
    LoginRequest,
    LoginResponse,
    UserResponse,
)

from .security import (
    hash_password,
    verify_password,
    create_access_token,
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


ALLOWED_REGISTRATION_ROLES = {
    "DONOR",
    "RECIPIENT",
}


BLOOD_GROUPS = {
    "A_POSITIVE",
    "A_NEGATIVE",
    "B_POSITIVE",
    "B_NEGATIVE",
    "AB_POSITIVE",
    "AB_NEGATIVE",
    "O_POSITIVE",
    "O_NEGATIVE",
}


GENDERS = {
    "MALE",
    "FEMALE",
    "OTHER",
    "PREFER_NOT_TO_SAY",
}


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    role = request.role.upper()

    if role not in ALLOWED_REGISTRATION_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only DONOR and RECIPIENT registration is allowed",
        )

    if request.blood_group:
        request.blood_group = request.blood_group.upper()

        if request.blood_group not in BLOOD_GROUPS:
            raise HTTPException(
                status_code=400,
                detail="Invalid blood group",
            )

    if request.gender:
        request.gender = request.gender.upper()

        if request.gender not in GENDERS:
            raise HTTPException(
                status_code=400,
                detail="Invalid gender",
            )

    existing_email = db.scalar(
        select(User).where(User.email == request.email)
    )

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered",
        )

    existing_phone = db.scalar(
        select(User).where(User.phone == request.phone)
    )

    if existing_phone:
        raise HTTPException(
            status_code=409,
            detail="Phone number is already registered",
        )

    if role == "DONOR":
        if not request.blood_group:
            raise HTTPException(
                status_code=400,
                detail="Blood group is required for donors",
            )

        if not request.date_of_birth:
            raise HTTPException(
                status_code=400,
                detail="Date of birth is required for donors",
            )

        if not request.gender:
            raise HTTPException(
                status_code=400,
                detail="Gender is required for donors",
            )

    user = User(
        full_name=request.full_name,
        email=str(request.email),
        phone=request.phone,
        password_hash=hash_password(request.password),
        role=role,
        is_active=True,
        is_verified=False,
    )

    db.add(user)
    db.flush()

    if role == "DONOR":
        donor_profile = DonorProfile(
            user_id=user.id,
            blood_group=request.blood_group,
            date_of_birth=request.date_of_birth,
            gender=request.gender,
            preliminary_eligible=True,
            medically_verified=True,
            donor_status="ACTIVE",
            dnd_enabled=False,
            successful_donations=0,
            total_accepted_requests=0,
            total_completed_requests=0,
        )
        db.add(donor_profile)
        db.flush()

        # Seed initial availability & default location
        availability = DonorAvailability(
            donor_id=donor_profile.id,
            is_available=True,
            dnd_enabled=False,
        )
        db.add(availability)

        location = DonorLocation(
            donor_id=donor_profile.id,
            latitude=17.4120,
            longitude=78.4080,
            is_current=True,
        )
        db.add(location)

        create_notification(
            db,
            user_id=user.id,
            request_id=None,
            notification_type="SYSTEM",
            title="Welcome to HemoGO!",
            message="Your donor account is active and verified. You will receive emergency alerts when matching blood is needed.",
        )

    elif role == "RECIPIENT":
        recipient_profile = RecipientProfile(
            user_id=user.id,
            blood_group=request.blood_group,
            date_of_birth=request.date_of_birth,
            gender=request.gender,
            emergency_contact_name=request.emergency_contact_name,
            emergency_contact_phone=request.emergency_contact_phone,
        )
        db.add(recipient_profile)

        create_notification(
            db,
            user_id=user.id,
            request_id=None,
            notification_type="SYSTEM",
            title="Welcome to HemoGO!",
            message="Your recipient profile has been registered. You can submit emergency blood requests anytime.",
        )

    db.commit()
    db.refresh(user)

    return user


@router.post(
    "/login",
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(request.email))
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(
        request.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    token = create_access_token(
        {
            "sub": str(user.id),
            "role": user.role,
        }
    )

    return {
        "success": True,
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "user": user,
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    current_user=Depends(
        __import__("auth.dependencies", fromlist=["get_current_user"])
        .get_current_user
    ),
):
    return current_user