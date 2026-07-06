from sqlalchemy import Column, ForeignKey, Integer, TIMESTAMP, UniqueConstraint
from sqlalchemy.sql import func

from app.database import Base


class DatasetUser(Base):
    __tablename__ = "dataset_users"

    id = Column(Integer, primary_key=True)

    dataset_user_id = Column(Integer, unique=True, nullable=False)


class DatasetRating(Base):
    __tablename__ = "dataset_ratings"

    id = Column(Integer, primary_key=True)

    dataset_user_id = Column(
        Integer,
        ForeignKey("dataset_users.id", ondelete="CASCADE"),
        nullable=False
    )

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False
    )

    rating = Column(Integer, nullable=False)

    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("dataset_user_id", "recipe_id"),
    )