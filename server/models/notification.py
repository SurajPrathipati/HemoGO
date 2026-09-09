from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    request_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column("type", String(50), nullable=False)

    is_read: Mapped[bool] = mapped_column(default=False, nullable=False)

    created_at: Mapped[object] = mapped_column(DateTime, nullable=False)
    read_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)

    @property
    def notification_type(self) -> str:
        return self.type