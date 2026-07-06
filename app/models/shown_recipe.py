from sqlalchemy import Column, ForeignKey, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.database import Base


class ShownRecipe(Base):
    __tablename__ = "shown_recipes"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False
    )

    mode = Column(String(100))
    query_text = Column(Text)

    shown_at = Column(TIMESTAMP, server_default=func.now())