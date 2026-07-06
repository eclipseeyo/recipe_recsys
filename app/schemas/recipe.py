from typing import Optional

from pydantic import BaseModel


class RecipeResponse(BaseModel):
    id: int
    name: str
    ingredients: str
    tags: Optional[str] = None
    description: Optional[str] = None

    calories: Optional[float] = None
    protein: Optional[float] = None
    fat: Optional[float] = None
    carbs: Optional[float] = None

    type: str
    category: str
    subtype: str

    time_minutes: Optional[int] = None

    class Config:
        from_attributes = True