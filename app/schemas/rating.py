from pydantic import BaseModel, Field


class RatingCreate(BaseModel):
    user_id: int
    recipe_id: int
    rating: int = Field(..., ge=1, le=5)


class RatingResponse(BaseModel):
    id: int
    user_id: int
    recipe_id: int
    rating: int
    source: str

    class Config:
        from_attributes = True