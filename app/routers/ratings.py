from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.rating import Rating
from app.models.user import User
from app.models.recipe import Recipe
from app.schemas.rating import RatingCreate, RatingResponse

from typing import List

from app.schemas.recipe import RecipeResponse
from pydantic import BaseModel


class UserRatingResponse(BaseModel):
    id: int
    rating: int
    source: str
    recipe: RecipeResponse

    class Config:
        from_attributes = True


router = APIRouter(
    prefix="/ratings",
    tags=["ratings"]
)


@router.post("/", response_model=RatingResponse)
def create_rating(
    rating_data: RatingCreate,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == rating_data.user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recipe = db.query(Recipe).filter(Recipe.id == rating_data.recipe_id).first()

    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    existing_rating = db.query(Rating).filter(
        Rating.user_id == rating_data.user_id,
        Rating.recipe_id == rating_data.recipe_id
    ).first()

    if existing_rating:
        existing_rating.rating = rating_data.rating
        db.commit()
        db.refresh(existing_rating)
        return existing_rating

    rating = Rating(
        user_id=rating_data.user_id,
        recipe_id=rating_data.recipe_id,
        rating=rating_data.rating,
        source="vk"
    )

    db.add(rating)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Rating already exists")

    db.refresh(rating)

    return rating


@router.get("/user/{user_id}", response_model=list[UserRatingResponse])
def get_user_ratings(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    ratings = (
        db.query(Rating)
        .filter(Rating.user_id == user_id)
        .order_by(Rating.created_at.desc())
        .all()
    )

    return [
        {
            "id": rating.id,
            "rating": rating.rating,
            "source": rating.source,
            "recipe": rating.recipe
        }
        for rating in ratings
    ]