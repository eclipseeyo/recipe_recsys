from sqlalchemy import Column, ForeignKey, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    diet_type = Column(String(100))
    allergies = Column(Text)
    favorite_products = Column(Text)
    disliked_products = Column(Text)
    preferred_cuisine = Column(Text)

    updated_at = Column(TIMESTAMP, server_default=func.now())