from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.shown_recipe import ShownRecipe
from app.models.rating import Rating
from app.models.recipe import Recipe

from app.services.recommendation_service import (
    get_popular_recipes,
    get_personal_recommendations,
    get_similar_recipes_by_recipe_id,
    get_content_recommendations_by_text,
    get_collaborative_recommendations,
    get_hybrid_recommendations,
    get_onboarding_recommendations,
    save_shown_recipes,
    get_novelty_recommendations,
    get_vk_collaborative_recommendations,
    get_vk_hybrid_recommendations,
    get_text_query_recommendations,
    get_favorite_recipe,
    get_filtered_hybrid_recommendations
)

from app.schemas.recommendation import (
    RecommendationResponse,
    PersonalRecommendationResponse,
    ContentRecommendationResponse,
    CollaborativeRecommendationResponse,
    HybridRecommendationResponse,
    VkHybridRecommendationResponse
)

router = APIRouter(
    prefix="/recommendations",
    tags=["recommendations"]
)


@router.get("/popular", response_model=list[RecommendationResponse])
def popular_recommendations(
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    subtype: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return get_popular_recipes(
        db=db,
        recipe_type=type,
        category=category,
        subtype=subtype,
        limit=limit,
    )

@router.get(
    "/personal/{user_id}",
    response_model=list[PersonalRecommendationResponse]
)
def personal_recommendations(
    user_id: int,
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    subtype: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return get_personal_recommendations(
        db=db,
        user_id=user_id,
        recipe_type=type,
        category=category,
        subtype=subtype,
        limit=limit
    )

@router.get(
    "/content/text",
    response_model=list[ContentRecommendationResponse]
)
def content_recommendations_by_text(
    query: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    return get_content_recommendations_by_text(
        db=db,
        query_text=query,
        limit=limit
    )


@router.get(
    "/content/similar/{recipe_id}",
    response_model=list[ContentRecommendationResponse]
)
def similar_recipes_by_recipe(
    recipe_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    return get_similar_recipes_by_recipe_id(
        db=db,
        recipe_id=recipe_id,
        limit=limit
    )


@router.get(
    "/collaborative/{dataset_user_id}",
    response_model=list[CollaborativeRecommendationResponse]
)
def collaborative_recommendations(
    dataset_user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    return get_collaborative_recommendations(
        db=db,
        dataset_user_id=dataset_user_id,
        limit=limit
    )

@router.get(
    "/hybrid",
    response_model=list[HybridRecommendationResponse]
)
def hybrid_recommendations(
    query: str,
    dataset_user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    return get_hybrid_recommendations(
        db=db,
        query_text=query,
        dataset_user_id=dataset_user_id,
        limit=limit
    )


@router.get(
    "/onboarding/{user_id}",
    response_model=list[RecommendationResponse]
)
def onboarding_recommendations(
    user_id: int,
    limit: int = Query(15, ge=5, le=30),
    db: Session = Depends(get_db)
):
    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return get_onboarding_recommendations(
        db=db,
        user_id=user_id,
        limit=limit
    )

@router.get(
    "/next/{user_id}",
    response_model=list[VkHybridRecommendationResponse]
)
def next_recommendation(
    user_id: int,
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    subtype: Optional[str] = Query(None),
    limit: int = Query(1, ge=1, le=10),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recommendations = get_filtered_hybrid_recommendations(
        db=db,
        user_id=user_id,
        recipe_type=type,
        category=category,
        subtype=subtype,
        limit=limit
    )

    if not recommendations and subtype and subtype != "any":
        recommendations = get_filtered_hybrid_recommendations(
            db=db,
            user_id=user_id,
            recipe_type=type,
            category=category,
            subtype=None,
            limit=limit
        )

    query_text = f"type={type}; category={category}; subtype={subtype}"

    save_shown_recipes(
        db=db,
        user_id=user_id,
        recommendations=recommendations,
        mode="next",
        query_text=query_text
    )

    return recommendations

@router.get(
    "/novelty/{user_id}",
    response_model=list[RecommendationResponse]
)
def novelty_recommendations(
    user_id: int,
    limit: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recommendations = get_novelty_recommendations(
        db=db,
        user_id=user_id,
        limit=limit
    )

    save_shown_recipes(
        db=db,
        user_id=user_id,
        recommendations=recommendations,
        mode="novelty",
        query_text="novelty"
    )

    return recommendations

@router.get(
    "/collaborative/vk/{user_id}",
    response_model=list[CollaborativeRecommendationResponse]
)
def vk_collaborative_recommendations(
    user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return get_vk_collaborative_recommendations(
        db=db,
        user_id=user_id,
        limit=limit
    )

@router.get(
    "/vk-hybrid/{user_id}",
    response_model=list[VkHybridRecommendationResponse]
)
def vk_hybrid_recommendations(
    user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recommendations = get_vk_hybrid_recommendations(
        db=db,
        user_id=user_id,
        limit=limit
    )

    save_shown_recipes(
        db=db,
        user_id=user_id,
        recommendations=recommendations,
        mode="vk_hybrid",
        query_text="vk_hybrid"
    )

    return recommendations 

@router.get(
    "/text-query/{user_id}",
    response_model=list[VkHybridRecommendationResponse]
)
def text_query_recommendations(
    user_id: int,
    q: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    recommendations = get_text_query_recommendations(
        db=db,
        user_id=user_id,
        text=q,
        limit=limit
    )

    save_shown_recipes(
        db=db,
        user_id=user_id,
        recommendations=recommendations,
        mode="text_query",
        query_text=q
    )

    return recommendations

@router.get("/favorite/{user_id}")
def favorite_recipe(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    recipe = get_favorite_recipe(
        db=db,
        user_id=user_id
    )

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="No favorite recipes found"
        )

    return recipe

@router.get("/history/{user_id}")
def recommendation_history(
    user_id: int,
    offset: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=20),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    rows = (
        db.query(ShownRecipe, Recipe, Rating)
        .join(Recipe, Recipe.id == ShownRecipe.recipe_id)
        .outerjoin(
            Rating,
            (Rating.recipe_id == Recipe.id) & (Rating.user_id == user_id)
        )
        .filter(ShownRecipe.user_id == user_id)
        .order_by(ShownRecipe.shown_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "recipe": recipe,
            "shown_at": shown.shown_at,
            "rating": rating.rating if rating else None
        }
        for shown, recipe, rating in rows
    ]