from typing import Optional
from pydantic import BaseModel


class UserCreate(BaseModel):
    vk_user_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    vk_user_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_onboarding_completed: bool

    class Config:
        from_attributes = True