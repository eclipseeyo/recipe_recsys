from sqlalchemy import Column, Integer, Numeric, String, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True)

    name = Column(Text, nullable=False)
    ingredients = Column(Text, nullable=False)
    tags = Column(Text)
    description = Column(Text)

    calories = Column(Numeric(10, 2))
    protein = Column(Numeric(10, 2))
    fat = Column(Numeric(10, 2))
    carbs = Column(Numeric(10, 2))

    type = Column(String(50), nullable=False)
    category = Column(String(100), nullable=False)
    subtype = Column(String(100), nullable=False)

    time_minutes = Column(Integer)

    created_at = Column(TIMESTAMP, server_default=func.now())