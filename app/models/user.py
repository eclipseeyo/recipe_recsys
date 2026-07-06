from sqlalchemy import Boolean, BigInteger, Column, Integer, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    vk_user_id = Column(BigInteger, unique=True, nullable=False)

    first_name = Column(Text)
    last_name = Column(Text)

    is_onboarding_completed = Column(Boolean, default=False)

    created_at = Column(TIMESTAMP, server_default=func.now())