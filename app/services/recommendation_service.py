import random
from sqlalchemy import func, desc, or_
from sqlalchemy.orm import Session

from app.models.recipe import Recipe
from app.models.dataset_rating import DatasetRating
from app.models.user_profile import UserProfile
from app.models.shown_recipe import ShownRecipe
from app.recommender.content_based import content_recommender
from app.recommender.collaborative import collaborative_recommender
from app.recommender.hybrid import hybrid_recommender
from app.models.rating import Rating
from app.services.nlp_service import parse_user_query


def contains_text(value: str):
    pattern = f"%{value}%"

    return or_(
        Recipe.ingredients.ilike(pattern),
        Recipe.tags.ilike(pattern),
        Recipe.description.ilike(pattern),
    )


def not_contains_text(value: str):
    return ~contains_text(value)


def get_popular_recipes(
    db: Session,
    recipe_type: str | None = None,
    category: str | None = None,
    subtype: str | None = None,
    limit: int = 10,
):
    query = (
        db.query(
            Recipe,
            func.avg(DatasetRating.rating).label("avg_rating"),
            func.count(DatasetRating.id).label("rating_count"),
        )
        .join(DatasetRating, DatasetRating.recipe_id == Recipe.id)
        .group_by(Recipe.id)
        .having(func.count(DatasetRating.id) >= 3)
    )

    if recipe_type:
        query = query.filter(Recipe.type == recipe_type)

    if category:
        query = query.filter(Recipe.category == category)

    if subtype and subtype != "any":
        query = query.filter(Recipe.subtype == subtype)

    results = (
        query
        .order_by(desc("avg_rating"), desc("rating_count"))
        .limit(limit)
        .all()
    )

    return [
        {
            "recipe": recipe,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": rating_count,
        }
        for recipe, avg_rating, rating_count in results
    ]


def get_personal_recommendations(
    db: Session,
    user_id: int,
    recipe_type: str | None = None,
    category: str | None = None,
    subtype: str | None = None,
    limit: int = 10,
):
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    query = (
        db.query(
            Recipe,
            func.avg(DatasetRating.rating).label("avg_rating"),
            func.count(DatasetRating.id).label("rating_count"),
        )
        .join(
            DatasetRating,
            DatasetRating.recipe_id == Recipe.id
        )
        .group_by(Recipe.id)
        .having(func.count(DatasetRating.id) >= 3)
    )

    shown_recipe_ids = (
    db.query(ShownRecipe.recipe_id)
    .filter(ShownRecipe.user_id == user_id)
    .subquery()
)

    query = query.filter(
        ~Recipe.id.in_(shown_recipe_ids)
    )

        # ========================
    # Фильтры из UI
    # ========================

    if recipe_type:
        query = query.filter(Recipe.type == recipe_type)

    if category:
        query = query.filter(Recipe.category == category)

    if subtype and subtype != "any":
        query = query.filter(Recipe.subtype == subtype)

    # ========================
    # Нелюбимые продукты
    # ========================

    if profile and profile.disliked_products:

        dislikes = [
            x.strip().lower()
            for x in profile.disliked_products.split(",")
            if x.strip()
        ]

        for product in dislikes:
            query = query.filter(
                not_contains_text(product)
            )

    # ========================
    # Аллергии
    # ========================

    if profile and profile.allergies:

        allergies = [
            x.strip().lower()
            for x in profile.allergies.split(",")
            if x.strip()
        ]

        for allergen in allergies:
            query = query.filter(
                not_contains_text(allergen)
            )

    # тип питания

    if profile and profile.diet_type:

        diet_type = profile.diet_type.lower().strip()

        if diet_type == "low_calorie":
            query = query.filter(
                Recipe.calories <= 400
            )

        elif diet_type == "high_protein":
            query = query.filter(
                Recipe.protein >= 20
            )

        elif diet_type == "vegetarian":
            forbidden = [
                "chicken",
                "beef",
                "pork",
                "fish",
                "seafood",
                "turkey",
                "meat",
                "bacon",
                "ham",
                "sausage"
            ]

            for product in forbidden:
                query = query.filter(
                    not_contains_text(product)
                )

        elif diet_type == "vegan":
            forbidden = [
                "chicken",
                "beef",
                "pork",
                "fish",
                "seafood",
                "turkey",
                "meat",
                "bacon",
                "ham",
                "sausage",
                "milk",
                "cheese",
                "egg",
                "butter",
                "cream",
                "yogurt",
                "honey"
            ]

            for product in forbidden:
                query = query.filter(
                    not_contains_text(product)
                )

    results = (
        query
        .order_by(
            desc("avg_rating"),
            desc("rating_count")
        )
        .limit(limit)
        .all()
    )

    return [
        {
            "recipe": recipe,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": rating_count,
        }
        for recipe, avg_rating, rating_count in results
    ]

def get_content_recommendations_by_text(
    db: Session,
    query_text: str,
    limit: int = 10,
):
    recipe_ids = content_recommender.recommend_by_text(
        query=query_text,
        top_n=limit
    )

    recipes = (
        db.query(Recipe)
        .filter(Recipe.id.in_(recipe_ids))
        .all()
    )

    recipe_map = {recipe.id: recipe for recipe in recipes}

    return [
        {"recipe": recipe_map[recipe_id]}
        for recipe_id in recipe_ids
        if recipe_id in recipe_map
    ]


def get_similar_recipes_by_recipe_id(
    db: Session,
    recipe_id: int,
    limit: int = 10,
):
    recipe_ids = content_recommender.recommend_similar_to_recipe(
        recipe_id=recipe_id,
        top_n=limit
    )

    recipes = (
        db.query(Recipe)
        .filter(Recipe.id.in_(recipe_ids))
        .all()
    )

    recipe_map = {recipe.id: recipe for recipe in recipes}

    return [
        {"recipe": recipe_map[recipe_id]}
        for recipe_id in recipe_ids
        if recipe_id in recipe_map
    ]   


def get_collaborative_recommendations(
    db: Session,
    dataset_user_id: int,
    limit: int = 10,
):
    recommendations = collaborative_recommender.recommend_for_user(
        user_id=dataset_user_id,
        top_n=limit,
        user_prefix="d"
    )

    recipe_ids = [
        item["recipe_id"]
        for item in recommendations
    ]

    recipes = (
        db.query(Recipe)
        .filter(Recipe.id.in_(recipe_ids))
        .all()
    )

    recipe_map = {
        recipe.id: recipe
        for recipe in recipes
    }

    return [
        {
            "recipe": recipe_map[item["recipe_id"]],
            "collaborative_score": round(item["score"], 4)
        }
        for item in recommendations
        if item["recipe_id"] in recipe_map
    ]

def get_hybrid_recommendations(
    db: Session,
    query_text: str,
    dataset_user_id: int,
    limit: int = 10,
):
    recommendations = hybrid_recommender.recommend(
        query=query_text,
        dataset_user_id=dataset_user_id,
        top_n=limit
    )

    recipe_ids = [item["recipe_id"] for item in recommendations]

    recipes = (
        db.query(Recipe)
        .filter(Recipe.id.in_(recipe_ids))
        .all()
    )

    recipe_map = {recipe.id: recipe for recipe in recipes}

    return [
        {
            "recipe": recipe_map[item["recipe_id"]],
            "content_score": round(item["content_score"], 5),
            "collaborative_score": round(item["collaborative_score"], 5),
            "final_score": round(item["final_score"], 5),
        }
        for item in recommendations
        if item["recipe_id"] in recipe_map
    ]



def get_onboarding_recommendations(
    db: Session,
    user_id: int,
    limit: int = 15,
):
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    query = (
        db.query(
            Recipe,
            func.avg(DatasetRating.rating).label("avg_rating"),
            func.count(DatasetRating.id).label("rating_count"),
        )
        .join(DatasetRating, DatasetRating.recipe_id == Recipe.id)
        .group_by(Recipe.id)
        .having(func.count(DatasetRating.id) >= 3)
    )

    shown_recipe_ids = (
    db.query(ShownRecipe.recipe_id)
    .filter(ShownRecipe.user_id == user_id)
    .subquery()
)

    query = query.filter(
        ~Recipe.id.in_(shown_recipe_ids)
    )

    if profile:
        # Любимые продукты — главный фильтр для онбординга
        if profile.favorite_products:
            favorites = [
                x.strip().lower()
                for x in profile.favorite_products.split(",")
                if x.strip()
            ]

            # Для onboarding делаем OR, а не AND:
            # если человек написал rice,chicken — подойдут рецепты хотя бы с одним из них
            favorite_conditions = [
                contains_text(product)
                for product in favorites
            ]

            query = query.filter(or_(*favorite_conditions))

        # Аллергии — жёсткий фильтр
        if profile.allergies:
            allergies = [
                x.strip().lower()
                for x in profile.allergies.split(",")
                if x.strip()
            ]

            for allergen in allergies:
                query = query.filter(not_contains_text(allergen))

        # Нелюбимые продукты — исключаем
        if profile.disliked_products:
            disliked = [
                x.strip().lower()
                for x in profile.disliked_products.split(",")
                if x.strip()
            ]

            for product in disliked:
                query = query.filter(not_contains_text(product))

        # Тип питания
        if profile.diet_type:
            diet_type = profile.diet_type.lower().strip()

            if diet_type == "low_calorie":
                query = query.filter(Recipe.calories <= 400)

            elif diet_type == "high_protein":
                query = query.filter(Recipe.protein >= 20)

            elif diet_type == "vegetarian":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce"
                ]

                for product in forbidden:
                    query = query.filter(not_contains_text(product))

            elif diet_type == "vegan":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce",
                    "milk", "cheese", "egg", "eggs", "butter",
                    "cream", "yogurt", "honey", "mayonnaise"
                ]

                for product in forbidden:
                    query = query.filter(not_contains_text(product))

    candidates = (
        query
        .order_by(desc("avg_rating"), desc("rating_count"))
        .limit(300)
        .all()
    )

    selected = []
    used_categories = set()
    used_subtypes = set()

    # Сначала набираем разнообразные рецепты
    for recipe, avg_rating, rating_count in candidates:
        category_key = recipe.category
        subtype_key = recipe.subtype

        if category_key not in used_categories or subtype_key not in used_subtypes:
            selected.append((recipe, avg_rating, rating_count))
            used_categories.add(category_key)
            used_subtypes.add(subtype_key)

        if len(selected) >= limit:
            break

    # Если не хватило — добираем просто популярными
    if len(selected) < limit:
        selected_ids = {recipe.id for recipe, _, _ in selected}

        for recipe, avg_rating, rating_count in candidates:
            if recipe.id not in selected_ids:
                selected.append((recipe, avg_rating, rating_count))
                selected_ids.add(recipe.id)

            if len(selected) >= limit:
                break

    return [
        {
            "recipe": recipe,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": rating_count,
        }
        for recipe, avg_rating, rating_count in selected
    ]


def save_shown_recipes(
    db: Session,
    user_id: int,
    recommendations: list[dict],
    mode: str,
    query_text: str | None = None
):
    for item in recommendations:
        recipe = item.get("recipe")

        if not recipe:
            continue

        shown = ShownRecipe(
            user_id=user_id,
            recipe_id=recipe.id,
            mode=mode,
            query_text=query_text
        )

        db.add(shown)

    db.commit()


def get_novelty_recommendations(
    db: Session,
    user_id: int,
    limit: int = 10,
):
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    # последние показанные subtype
    recent_shown = (
        db.query(Recipe.subtype)
        .join(ShownRecipe, ShownRecipe.recipe_id == Recipe.id)
        .filter(ShownRecipe.user_id == user_id)
        .order_by(ShownRecipe.shown_at.desc())
        .limit(10)
        .all()
    )

    recent_subtypes = {
        item[0]
        for item in recent_shown
        if item[0]
    }

    query = (
        db.query(
            Recipe,
            func.avg(DatasetRating.rating).label("avg_rating"),
            func.count(DatasetRating.id).label("rating_count"),
        )
        .join(DatasetRating, DatasetRating.recipe_id == Recipe.id)
        .group_by(Recipe.id)
        .having(func.count(DatasetRating.id) >= 3)
    )

    # исключаем уже показанные рецепты
    shown_recipe_ids = (
        db.query(ShownRecipe.recipe_id)
        .filter(ShownRecipe.user_id == user_id)
        .subquery()
    )

    query = query.filter(~Recipe.id.in_(shown_recipe_ids))

    # исключаем последние subtype, чтобы было новее
    if recent_subtypes:
        query = query.filter(~Recipe.subtype.in_(recent_subtypes))

    # ограничения анкеты сохраняем
    if profile:
        if profile.allergies:
            for allergen in [x.strip().lower() for x in profile.allergies.split(",") if x.strip()]:
                query = query.filter(not_contains_text(allergen))

        if profile.disliked_products:
            for product in [x.strip().lower() for x in profile.disliked_products.split(",") if x.strip()]:
                query = query.filter(not_contains_text(product))

        if profile.diet_type:
            diet_type = profile.diet_type.lower().strip()

            if diet_type == "low_calorie":
                query = query.filter(Recipe.calories <= 400)

            elif diet_type == "high_protein":
                query = query.filter(Recipe.protein >= 20)

            elif diet_type == "vegetarian":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce"
                ]

                for product in forbidden:
                    query = query.filter(not_contains_text(product))

            elif diet_type == "vegan":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce",
                    "milk", "cheese", "egg", "eggs", "butter",
                    "cream", "yogurt", "honey", "mayonnaise"
                ]

                for product in forbidden:
                    query = query.filter(not_contains_text(product))

    results = (
        query
        .order_by(desc("avg_rating"), desc("rating_count"))
        .limit(limit)
        .all()
    )

    return [
        {
            "recipe": recipe,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": rating_count,
        }
        for recipe, avg_rating, rating_count in results
    ]

def get_vk_collaborative_recommendations(
    db: Session,
    user_id: int,
    limit: int = 10,
):
    ratings_count = (
        db.query(Rating)
        .filter(Rating.user_id == user_id)
        .count()
    )

    # Если оценок мало, SVD пока не используем
    if ratings_count < 10:
        return []

    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    recommendations = collaborative_recommender.recommend_for_user(
        user_id=user_id,
        top_n=300,
        user_prefix="vk"
    )

    rated_recipe_ids = {
        row[0]
        for row in db.query(Rating.recipe_id)
        .filter(Rating.user_id == user_id)
        .all()
    }

    result = []

    for item in recommendations:
        recipe_id = item["recipe_id"]

        if recipe_id in rated_recipe_ids:
            continue

        recipe = (
            db.query(Recipe)
            .filter(Recipe.id == recipe_id)
            .first()
        )

        if not recipe:
            continue

        # Аллергии
        if profile and profile.allergies:
            allergies = [
                x.strip().lower()
                for x in profile.allergies.split(",")
                if x.strip()
            ]

            recipe_text = " ".join([
                recipe.ingredients or "",
                recipe.tags or "",
                recipe.description or ""
            ]).lower()

            if any(allergen in recipe_text for allergen in allergies):
                continue

        # Нелюбимые продукты
        if profile and profile.disliked_products:
            disliked = [
                x.strip().lower()
                for x in profile.disliked_products.split(",")
                if x.strip()
            ]

            recipe_text = " ".join([
                recipe.ingredients or "",
                recipe.tags or "",
                recipe.description or ""
            ]).lower()

            if any(product in recipe_text for product in disliked):
                continue

        # Тип питания
        if profile and profile.diet_type:
            diet_type = profile.diet_type.lower().strip()

            recipe_text = " ".join([
                recipe.ingredients or "",
                recipe.tags or "",
                recipe.description or ""
            ]).lower()

            if diet_type == "vegetarian":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "vegan":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce",
                    "milk", "cheese", "egg", "eggs", "butter",
                    "cream", "yogurt", "honey", "mayonnaise"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "low_calorie":
                if recipe.calories is not None and recipe.calories > 400:
                    continue

            elif diet_type == "high_protein":
                if recipe.protein is not None and recipe.protein < 20:
                    continue

        result.append({
            "recipe": recipe,
            "collaborative_score": round(item["score"], 4)
        })

        if len(result) >= limit:
            break

    return result

#подготовка к финальному эндпоинту

def build_user_preference_text(
    db: Session,
    user_id: int,
) -> str:
    liked_ratings = (
        db.query(Rating)
        .join(Recipe, Rating.recipe_id == Recipe.id)
        .filter(Rating.user_id == user_id)
        .filter(Rating.rating >= 4)
        .all()
    )

    text_parts = []

    for rating in liked_ratings:
        recipe = rating.recipe

        if not recipe:
            continue

        text_parts.extend([
            recipe.name or "",
            recipe.ingredients or "",
            recipe.tags or "",
            recipe.category or "",
            recipe.subtype or "",
        ])

    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    if profile:
        text_parts.extend([
            profile.favorite_products or "",
            profile.preferred_cuisine or "",
        ])

    return " ".join(text_parts).strip()

def get_vk_hybrid_recommendations(
    db: Session,
    user_id: int,
    limit: int = 10,
    recipe_type: str | None = None,
    category: str | None = None,
    subtype: str | None = None,
):
    preference_text = build_user_preference_text(
        db=db,
        user_id=user_id
    )

    if not preference_text:
        return []

    content_results = content_recommender.score_by_text(
        query=preference_text,
        top_n=300
    )

    rated_recipe_ids = {
        row[0]
        for row in db.query(Rating.recipe_id)
        .filter(Rating.user_id == user_id)
        .all()
    }

    shown_recipe_ids = {
        row[0]
        for row in db.query(ShownRecipe.recipe_id)
        .filter(ShownRecipe.user_id == user_id)
        .all()
    }

    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    result = []

    for item in content_results:
        recipe_id = item["recipe_id"]

        if recipe_id in rated_recipe_ids:
            continue

        if recipe_id in shown_recipe_ids:
            continue

        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()

        if not recipe:
            continue

                # ========================
        # Фильтры из UI
        # ========================

        if recipe_type and recipe.type != recipe_type:
            continue

        if category and recipe.category != category:
            continue

        if subtype and subtype != "any" and recipe.subtype != subtype:
            continue

        recipe_text = " ".join([
            recipe.ingredients or "",
            recipe.tags or "",
            recipe.description or ""
        ]).lower()

        if profile and profile.allergies:
            allergies = [
                x.strip().lower()
                for x in profile.allergies.split(",")
                if x.strip()
            ]

            if any(allergen in recipe_text for allergen in allergies):
                continue

        if profile and profile.disliked_products:
            disliked = [
                x.strip().lower()
                for x in profile.disliked_products.split(",")
                if x.strip()
            ]

            if any(product in recipe_text for product in disliked):
                continue

        if profile and profile.diet_type:
            diet_type = profile.diet_type.lower().strip()

            if diet_type == "vegetarian":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "vegan":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce",
                    "milk", "cheese", "egg", "eggs", "butter",
                    "cream", "yogurt", "honey", "mayonnaise"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "low_calorie":
                if recipe.calories is not None and recipe.calories > 400:
                    continue

            elif diet_type == "high_protein":
                if recipe.protein is not None and recipe.protein < 20:
                    continue

        prediction = collaborative_recommender.model.predict(
            uid=f"vk_{user_id}",
            iid=str(recipe_id)
        )

        content_score = float(item["content_score"])
        collaborative_score = (float(prediction.est) - 1) / 4

        final_score = 0.7 * content_score + 0.3 * collaborative_score

        result.append({
            "recipe": recipe,
            "content_score": round(content_score, 5),
            "collaborative_score": round(collaborative_score, 5),
            "final_score": round(final_score, 5),
        })

        if len(result) >= limit:
            break

    return result

def get_text_query_recommendations(
    db: Session,
    user_id: int,
    text: str,
    limit: int = 10,
):
    parsed = parse_user_query(text)

    query_text = " ".join([
        parsed.get("query") or "",
        " ".join(parsed.get("ingredients") or [])
    ]).strip()

    if not query_text:
        query_text = text

    content_results = content_recommender.score_by_text(
        query=query_text,
        top_n=300
    )

    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    rated_recipe_ids = {
        row[0]
        for row in db.query(Rating.recipe_id)
        .filter(Rating.user_id == user_id)
        .all()
    }

    shown_recipe_ids = {
        row[0]
        for row in db.query(ShownRecipe.recipe_id)
        .filter(ShownRecipe.user_id == user_id)
        .all()
    }

    result = []

    for item in content_results:
        recipe_id = item["recipe_id"]

        if recipe_id in rated_recipe_ids:
            continue

        if recipe_id in shown_recipe_ids:
            continue

        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()

        if not recipe:
            continue

        if parsed.get("type") and recipe.type != parsed["type"]:
            continue

        if parsed.get("category") and recipe.category != parsed["category"]:
            continue

        if parsed.get("subtype") and recipe.subtype != parsed["subtype"]:
            continue

        if parsed.get("max_time_minutes"):
            if recipe.time_minutes and recipe.time_minutes > parsed["max_time_minutes"]:
                continue

        recipe_text = " ".join([
            recipe.ingredients or "",
            recipe.tags or "",
            recipe.description or ""
        ]).lower()

        for excluded in parsed.get("exclude_ingredients") or []:
            if excluded.lower() in recipe_text:
                break
        else:
            pass

        if any(
            excluded.lower() in recipe_text
            for excluded in parsed.get("exclude_ingredients") or []
        ):
            continue

        if profile and profile.allergies:
            allergies = [x.strip().lower() for x in profile.allergies.split(",") if x.strip()]
            if any(allergen in recipe_text for allergen in allergies):
                continue

        if profile and profile.disliked_products:
            disliked = [x.strip().lower() for x in profile.disliked_products.split(",") if x.strip()]
            if any(product in recipe_text for product in disliked):
                continue

        prediction = collaborative_recommender.model.predict(
            uid=f"vk_{user_id}",
            iid=str(recipe_id)
        )

        content_score = float(item["content_score"])
        collaborative_score = (float(prediction.est) - 1) / 4

        final_score = 0.7 * content_score + 0.3 * collaborative_score

        result.append({
            "recipe": recipe,
            "content_score": round(content_score, 5),
            "collaborative_score": round(collaborative_score, 5),
            "final_score": round(final_score, 5),
        })

        if len(result) >= limit:
            break

    return result

def get_favorite_recipe(
    db: Session,
    user_id: int,
):
    ratings = (
        db.query(Rating)
        .join(Recipe, Rating.recipe_id == Recipe.id)
        .filter(Rating.user_id == user_id)
        .filter(Rating.rating == 5)
        .all()
    )

    if not ratings:
        return None

    favorite_rating = random.choice(ratings)

    return {
        "recipe": favorite_rating.recipe
    }

def get_filtered_hybrid_recommendations(
    db: Session,
    user_id: int,
    recipe_type: str | None = None,
    category: str | None = None,
    subtype: str | None = None,
    limit: int = 10,
):
    preference_text = build_user_preference_text(
        db=db,
        user_id=user_id
    )

    if not preference_text:
        preference_text = "recipe"

    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    rated_recipe_ids = {
        row[0]
        for row in db.query(Rating.recipe_id)
        .filter(Rating.user_id == user_id)
        .all()
    }

    shown_recipe_ids = {
        row[0]
        for row in db.query(ShownRecipe.recipe_id)
        .filter(ShownRecipe.user_id == user_id)
        .all()
    }

    query = db.query(Recipe)

    if recipe_type:
        query = query.filter(Recipe.type == recipe_type)

    if category:
        query = query.filter(Recipe.category == category)

    if subtype and subtype != "any":
        query = query.filter(Recipe.subtype == subtype)

    candidates = query.limit(1000).all()

    content_results = content_recommender.score_by_text(
        query=preference_text,
        top_n=20000
    )

    content_score_map = {
        item["recipe_id"]: item["content_score"]
        for item in content_results
    }

    result = []

    for recipe in candidates:
        if recipe.id in rated_recipe_ids:
            continue

        if recipe.id in shown_recipe_ids:
            continue

        recipe_text = " ".join([
            recipe.ingredients or "",
            recipe.tags or "",
            recipe.description or ""
        ]).lower()

        if profile and profile.allergies:
            allergies = [
                x.strip().lower()
                for x in profile.allergies.split(",")
                if x.strip()
            ]

            if any(allergen in recipe_text for allergen in allergies):
                continue

        if profile and profile.disliked_products:
            disliked = [
                x.strip().lower()
                for x in profile.disliked_products.split(",")
                if x.strip()
            ]

            if any(product in recipe_text for product in disliked):
                continue

        if profile and profile.diet_type:
            diet_type = profile.diet_type.lower().strip()

            if diet_type == "vegetarian":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "vegan":
                forbidden = [
                    "chicken", "beef", "pork", "fish", "seafood",
                    "turkey", "meat", "bacon", "ham", "sausage",
                    "chicken broth", "chicken stock", "beef broth",
                    "beef stock", "fish sauce",
                    "milk", "cheese", "egg", "eggs", "butter",
                    "cream", "yogurt", "honey", "mayonnaise"
                ]

                if any(product in recipe_text for product in forbidden):
                    continue

            elif diet_type == "low_calorie":
                if recipe.calories is not None and recipe.calories > 400:
                    continue

            elif diet_type == "high_protein":
                if recipe.protein is not None and recipe.protein < 20:
                    continue

        prediction = collaborative_recommender.model.predict(
            uid=f"vk_{user_id}",
            iid=str(recipe.id)
        )

        content_score = float(content_score_map.get(recipe.id, 0.0))
        collaborative_score = (float(prediction.est) - 1) / 4

        final_score = (
            0.7 * content_score
            + 0.3 * collaborative_score
        )

        result.append({
            "recipe": recipe,
            "content_score": round(content_score, 5),
            "collaborative_score": round(collaborative_score, 5),
            "final_score": round(final_score, 5),
        })

    result.sort(
        key=lambda item: item["final_score"],
        reverse=True
    )

    return result[:limit]