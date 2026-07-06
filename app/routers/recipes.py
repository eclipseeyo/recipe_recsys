from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.recipe import Recipe
from app.schemas.recipe import RecipeResponse


router = APIRouter(
    prefix="/recipes",
    tags=["recipes"]
)


@router.get("/", response_model=list[RecipeResponse])
def get_recipes(
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    subtype: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(Recipe)

    if type:
        query = query.filter(Recipe.type == type)

    if category:
        query = query.filter(Recipe.category == category)

    if subtype and subtype != "any":
        query = query.filter(Recipe.subtype == subtype)

    return query.limit(limit).all()


@router.get("/{recipe_id}", response_model=RecipeResponse)
def get_recipe(
    recipe_id: int,
    db: Session = Depends(get_db)
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()

    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    return recipe