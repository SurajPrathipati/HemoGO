from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update, desc, func
from sqlalchemy.orm import Session

from database import get_db
from models import Notification, User
from auth.dependencies import get_current_user

router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"],
)


def create_notification(
    db: Session,
    user_id: int,
    request_id: Optional[int],
    notification_type: str,
    title: str,
    message: str,
) -> Notification:
    """
    Creates and persists a real notification event in MySQL.
    """
    valid_types = {
        "BLOOD_REQUEST",
        "DONOR_MATCH",
        "REQUEST_APPROVAL",
        "DONATION_UPDATE",
        "SYSTEM",
        "MESSAGE",
    }
    safe_type = notification_type if notification_type in valid_types else "SYSTEM"

    notification = Notification(
        user_id=user_id,
        request_id=request_id,
        type=safe_type,
        title=title,
        message=message,
        is_read=False,
        created_at=datetime.utcnow(),
    )
    db.add(notification)
    return notification


@router.get("")
def get_user_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 40,
):
    """
    Returns live notifications for the authenticated user from MySQL.
    """
    query = (
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(limit)
    )
    notifications = db.scalars(query).all()

    unread_count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,
        )
    ) or 0

    return {
        "success": True,
        "unread_count": unread_count,
        "notifications": [
            {
                "id": n.id,
                "request_id": n.request_id,
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "is_read": bool(n.is_read),
                "created_at": n.created_at.isoformat() if n.created_at else None,
                "read_at": n.read_at.isoformat() if n.read_at else None,
            }
            for n in notifications
        ],
    }


@router.put("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Marks an individual notification as read.
    """
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    )
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    notification.is_read = True
    notification.read_at = datetime.utcnow()
    db.commit()

    return {
        "success": True,
        "message": "Notification marked as read",
        "notification_id": notification_id,
    }


@router.put("/read-all")
def mark_all_notifications_as_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Marks all notifications for current user as read.
    """
    now = datetime.utcnow()
    result = db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,
        )
        .values(is_read=True, read_at=now)
    )
    db.commit()

    return {
        "success": True,
        "message": "All notifications marked as read",
        "marked_count": result.rowcount,
    }
