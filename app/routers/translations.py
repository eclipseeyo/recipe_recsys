from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.recipe import Recipe
from app.services.recipe_translation_service import get_or_create_recipe_translation


router = APIRouter(
    prefix="/translations",
    tags=["translations"]
)


@router.get("/recipe/{recipe_id}")
def translate_recipe(
    recipe_id: int,
    db: Session = Depends(get_db)
):
    recipe = (
        db.query(Recipe)
        .filter(Recipe.id == recipe_id)
        .first()
    )

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    translation = get_or_create_recipe_translation(
        db=db,
        recipe=recipe
    )

    return {
        "recipe_id": translation.recipe_id,
        "name_ru": translation.name_ru,
        "ingredients_ru": translation.ingredients_ru,
        "description_ru": translation.description_ru,
    }