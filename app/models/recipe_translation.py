from sqlalchemy import Column, Integer, Text, TIMESTAMP, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class RecipeTranslation(Base):
    __tablename__ = "recipe_translations"

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        primary_key=True
    )

    name_ru = Column(Text, nullable=False)
    ingredients_ru = Column(Text, nullable=False)
    description_ru = Column(Text, nullable=False)

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    recipe = relationship("Recipe")