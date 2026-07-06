from typing import Optional

from pydantic import BaseModel

from app.schemas.recipe import RecipeResponse


class RecommendationResponse(BaseModel):
    recipe: RecipeResponse
    avg_rating: Optional[float] = None
    rating_count: Optional[int] = None

    class Config:
        from_attributes = True


class PersonalRecommendationResponse(BaseModel):
    recipe: RecipeResponse
    avg_rating: Optional[float] = None
    rating_count: Optional[int] = None

    class Config:
        from_attributes = True


class ContentRecommendationResponse(BaseModel):
    recipe: RecipeResponse

    class Config:
        from_attributes = True


class CollaborativeRecommendationResponse(BaseModel):
    recipe: RecipeResponse
    collaborative_score: float

    class Config:
        from_attributes = True


class HybridRecommendationResponse(BaseModel):
    recipe: RecipeResponse
    content_score: float
    collaborative_score: float
    final_score: float

    class Config:
        from_attributes = True

class VkHybridRecommendationResponse(BaseModel):
    recipe: RecipeResponse
    content_score: float
    collaborative_score: float
    final_score: float

    class Config:
        from_attributes = True