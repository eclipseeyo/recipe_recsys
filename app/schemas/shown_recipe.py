from typing import Optional
from pydantic import BaseModel


class ShownRecipeCreate(BaseModel):
    user_id: int
    recipe_id: int
    mode: Optional[str] = None
    query_text: Optional[str] = None


class ShownRecipeResponse(BaseModel):
    id: int
    user_id: int
    recipe_id: int
    mode: Optional[str] = None
    query_text: Optional[str] = None

    class Config:
        from_attributes = True