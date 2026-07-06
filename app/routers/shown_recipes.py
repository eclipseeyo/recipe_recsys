from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.recipe import Recipe
from app.models.shown_recipe import ShownRecipe
from app.schemas.shown_recipe import ShownRecipeCreate, ShownRecipeResponse


router = APIRouter(
    prefix="/shown-recipes",
    tags=["shown-recipes"]
)


@router.post("/", response_model=ShownRecipeResponse)
def save_shown_recipe(
    data: ShownRecipeCreate,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recipe = db.query(Recipe).filter(Recipe.id == data.recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    shown = ShownRecipe(
        user_id=data.user_id,
        recipe_id=data.recipe_id,
        mode=data.mode,
        query_text=data.query_text
    )

    db.add(shown)
    db.commit()
    db.refresh(shown)

    return shown