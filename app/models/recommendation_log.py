from sqlalchemy import Column, ForeignKey, Integer, Numeric, String, TIMESTAMP
from sqlalchemy.sql import func

from app.database import Base


class RecommendationLog(Base):
    __tablename__ = "recommendation_logs"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE")
    )

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE")
    )

    content_score = Column(Numeric(10, 5))
    collaborative_score = Column(Numeric(10, 5))
    popularity_score = Column(Numeric(10, 5))
    novelty_penalty = Column(Numeric(10, 5))
    final_score = Column(Numeric(10, 5))

    mode = Column(String(100))

    created_at = Column(TIMESTAMP, server_default=func.now())