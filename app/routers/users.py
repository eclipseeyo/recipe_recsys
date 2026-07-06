from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse


router = APIRouter(
    prefix="/users",
    tags=["users"]
)


@router.post("/", response_model=UserResponse)
def create_or_get_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.vk_user_id == user_data.vk_user_id
    ).first()

    if user:
        return user

    user = User(
        vk_user_id=user_data.vk_user_id,
        first_name=user_data.first_name,
        last_name=user_data.last_name
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    return db.query(User).filter(User.id == user_id).first()