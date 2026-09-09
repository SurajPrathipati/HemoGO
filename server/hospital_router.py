from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Hospital

router = APIRouter(
    prefix="/api/hospitals",
    tags=["Hospitals"],
)


@router.get("")
def get_hospitals(
    db: Session = Depends(get_db),
):
    """
    Returns verified and active hospitals for blood request routing.
    """
    hospitals = db.scalars(
        select(Hospital)
        .where(Hospital.is_active == True)
        .order_by(Hospital.name.asc())
    ).all()

    return {
        "success": True,
        "count": len(hospitals),
        "hospitals": [
            {
                "id": h.id,
                "name": h.name,
                "address_line": h.address_line,
                "city": h.city,
                "state": h.state,
                "postal_code": h.postal_code,
                "latitude": float(h.latitude) if h.latitude is not None else None,
                "longitude": float(h.longitude) if h.longitude is not None else None,
                "phone": h.phone,
            }
            for h in hospitals
        ],
    }
