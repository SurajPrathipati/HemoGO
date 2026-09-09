import math
from datetime import datetime, timezone
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from models import (
    BloodRequest,
    DonorProfile,
    DonorAvailability,
    DonorLocation,
    DonorMatch,
    User,
    Hospital,
)

# Prototype ABO/Rh compatibility rules for Whole Blood / PRBC
BLOOD_COMPATIBILITY = {
    "O_NEGATIVE": ["O_NEGATIVE"],
    "O_POSITIVE": ["O_NEGATIVE", "O_POSITIVE"],
    "A_NEGATIVE": ["O_NEGATIVE", "A_NEGATIVE"],
    "A_POSITIVE": ["O_NEGATIVE", "O_POSITIVE", "A_NEGATIVE", "A_POSITIVE"],
    "B_NEGATIVE": ["O_NEGATIVE", "B_NEGATIVE"],
    "B_POSITIVE": ["O_NEGATIVE", "O_POSITIVE", "B_NEGATIVE", "B_POSITIVE"],
    "AB_NEGATIVE": ["O_NEGATIVE", "A_NEGATIVE", "B_NEGATIVE", "AB_NEGATIVE"],
    "AB_POSITIVE": [
        "O_NEGATIVE",
        "O_POSITIVE",
        "A_NEGATIVE",
        "A_POSITIVE",
        "B_NEGATIVE",
        "B_POSITIVE",
        "AB_NEGATIVE",
        "AB_POSITIVE",
    ],
}


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points on the Earth in kilometers.
    """
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)


def run_donor_matching(request_id: int, db: Session):
    """
    PROTOTYPE MATCHING ALGORITHM:
    Evaluates compatible, available donors and ranks them by compatibility,
    distance, and past donation history.

    NOTE: Final transfusion compatibility and clinical eligibility must be
    physically verified by certified healthcare professionals.
    """
    blood_req = db.get(BloodRequest, request_id)
    if not blood_req:
        return []

    compatible_groups = BLOOD_COMPATIBILITY.get(blood_req.blood_group, [blood_req.blood_group])

    # Target coordinates: patient location (or hospital fallback)
    target_lat = float(blood_req.patient_latitude)
    target_lng = float(blood_req.patient_longitude)

    # Query active, verified donors with compatible blood types whose DND is disabled
    candidates = db.execute(
        select(DonorProfile, User, DonorAvailability)
        .join(User, DonorProfile.user_id == User.id)
        .outerjoin(DonorAvailability, DonorProfile.id == DonorAvailability.donor_id)
        .where(
            User.is_active == True,
            DonorProfile.donor_status == "ACTIVE",
            DonorProfile.dnd_enabled == False,
            DonorProfile.blood_group.in_(compatible_groups),
        )
    ).all()

    scored_candidates = []

    for donor_profile, user, availability in candidates:
        # Check availability
        if availability and (not availability.is_available or availability.dnd_enabled):
            continue

        # Get latest current location
        location = db.scalar(
            select(DonorLocation)
            .where(
                DonorLocation.donor_id == donor_profile.id,
                DonorLocation.is_current == True,
            )
            .order_by(DonorLocation.recorded_at.desc())
        )

        if location:
            dist = haversine_distance(target_lat, target_lng, float(location.latitude), float(location.longitude))
        else:
            # Fallback default distance for prototype demonstration
            dist = 4.5

        # Calculate score (out of 100)
        # 1. Compatibility score (40 pts)
        compat_score = 40.0 if donor_profile.blood_group == blood_req.blood_group else 35.0

        # 2. Distance score (40 pts)
        if dist <= 3.0:
            dist_score = 40.0
        elif dist <= 6.0:
            dist_score = 35.0
        elif dist <= 12.0:
            dist_score = 25.0
        elif dist <= 25.0:
            dist_score = 15.0
        else:
            dist_score = 5.0

        # 3. Reliability / Verification / History (20 pts)
        rel_score = 10.0 if donor_profile.medically_verified else 5.0
        if (donor_profile.successful_donations or 0) > 0:
            rel_score += min(10.0, float(donor_profile.successful_donations) * 2.0)

        total_score = min(99.0, compat_score + dist_score + rel_score)
        est_minutes = max(5, int(dist * 2.5) + 3)

        scored_candidates.append({
            "donor_id": donor_profile.id,
            "user_id": user.id,
            "full_name": user.full_name,
            "phone": user.phone,
            "blood_group": donor_profile.blood_group,
            "distance_km": dist,
            "estimated_travel_minutes": est_minutes,
            "match_score": round(total_score, 1),
            "medically_verified": donor_profile.medically_verified,
            "successful_donations": donor_profile.successful_donations,
        })

    # Sort candidates by match_score descending, distance ascending
    scored_candidates.sort(key=lambda x: (-x["match_score"], x["distance_km"]))

    # Save to donor_matches table
    # Clear any previous queued/notified matches for this request
    existing_matches = db.scalars(
        select(DonorMatch).where(DonorMatch.request_id == request_id)
    ).all()
    for em in existing_matches:
        if em.status in ("QUEUED", "NOTIFIED"):
            db.delete(em)
    db.flush()

    ranked_results = []
    now = datetime.now()

    for rank, candidate in enumerate(scored_candidates[:10], start=1):
        match_record = DonorMatch(
            request_id=request_id,
            donor_id=candidate["donor_id"],
            priority_rank=rank,
            match_score=candidate["match_score"],
            distance_km=candidate["distance_km"],
            estimated_travel_minutes=candidate["estimated_travel_minutes"],
            route_hospital_id=blood_req.hospital_id,
            status="NOTIFIED",
            notification_sent_at=now,
        )
        db.add(match_record)
        db.flush()
        db.refresh(match_record)

        ranked_results.append({
            "match_id": match_record.id,
            "priority_rank": rank,
            "donor_id": candidate["donor_id"],
            "donor_name": candidate["full_name"],
            "blood_group": candidate["blood_group"],
            "distance_km": candidate["distance_km"],
            "estimated_travel_minutes": candidate["estimated_travel_minutes"],
            "match_score": candidate["match_score"],
            "status": match_record.status,
        })

    db.commit()
    return ranked_results
