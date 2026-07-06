from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.user_profile import UserProfileCreate, UserProfileResponse


router = APIRouter(
    prefix="/onboarding",
    tags=["onboarding"]
)


@router.post("/profile", response_model=UserProfileResponse)
def create_or_update_profile(
    profile_data: UserProfileCreate,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == profile_data.user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = db.query(UserProfile).filter(
        UserProfile.user_id == profile_data.user_id
    ).first()

    if profile:
        profile.diet_type = profile_data.diet_type
        profile.allergies = profile_data.allergies
        profile.favorite_products = profile_data.favorite_products
        profile.disliked_products = profile_data.disliked_products
        profile.preferred_cuisine = profile_data.preferred_cuisine
    else:
        profile = UserProfile(
            user_id=profile_data.user_id,
            diet_type=profile_data.diet_type,
            allergies=profile_data.allergies,
            favorite_products=profile_data.favorite_products,
            disliked_products=profile_data.disliked_products,
            preferred_cuisine=profile_data.preferred_cuisine,
        )
        db.add(profile)

    db.commit()
    db.refresh(profile)

    return profile


@router.get("/profile/{user_id}", response_model=UserProfileResponse)
def get_profile(
    user_id: int,
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user_id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    return profile