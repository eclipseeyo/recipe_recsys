from typing import Optional
from pydantic import BaseModel


class UserProfileCreate(BaseModel):
    user_id: int
    diet_type: Optional[str] = None
    allergies: Optional[str] = None
    favorite_products: Optional[str] = None
    disliked_products: Optional[str] = None
    preferred_cuisine: Optional[str] = None


class UserProfileResponse(BaseModel):
    user_id: int
    diet_type: Optional[str] = None
    allergies: Optional[str] = None
    favorite_products: Optional[str] = None
    disliked_products: Optional[str] = None
    preferred_cuisine: Optional[str] = None

    class Config:
        from_attributes = True