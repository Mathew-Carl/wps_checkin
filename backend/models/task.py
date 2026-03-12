from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import relationship

from .base import Base

class Task(Base):
    __tablename__ = "CheckinTask"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    input_text = Column(Text, nullable=True)
    cookies = Column(JSON, nullable=True)
    latitude = Column(Numeric(10, 7), nullable=True)
    longitude = Column(Numeric(10, 7), nullable=True)
    cookie_enable = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    cron_schedule = Column(String(255), nullable=True)
    last_checkin_time = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(ZoneInfo("Asia/Shanghai")),
        nullable=True,
    )
    last_checkin_result = Column(Text, nullable=True)

    user = relationship("User", back_populates="task")
