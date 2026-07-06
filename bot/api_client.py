import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

import requests

from app.config import settings


BASE_URL = settings.API_BASE_URL


def create_or_get_user(
    vk_user_id: int,
    first_name: str | None = None,
    last_name: str | None = None
):
    response = requests.post(
        f"{BASE_URL}/users/",
        json={
            "vk_user_id": vk_user_id,
            "first_name": first_name,
            "last_name": last_name
        },
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def save_profile(
    user_id: int,
    diet_type: str,
    allergies: str,
    favorite_products: str,
    disliked_products: str,
    preferred_cuisine: str = ""
):
    response = requests.post(
        f"{BASE_URL}/onboarding/profile",
        json={
            "user_id": user_id,
            "diet_type": diet_type,
            "allergies": allergies,
            "favorite_products": favorite_products,
            "disliked_products": disliked_products,
            "preferred_cuisine": preferred_cuisine
        },
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def parse_profile_field(field: str, text: str) -> str:
    response = requests.post(
        f"{BASE_URL}/nlp/parse-profile-field",
        json={
            "field": field,
            "text": text
        },
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    return data.get("value", "")


def get_onboarding_recommendations(user_id: int, limit: int = 15):
    response = requests.get(
        f"{BASE_URL}/recommendations/onboarding/{user_id}",
        params={"limit": limit},
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def save_rating(user_id: int, recipe_id: int, rating: int):
    response = requests.post(
        f"{BASE_URL}/ratings/",
        json={
            "user_id": user_id,
            "recipe_id": recipe_id,
            "rating": rating
        },
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def get_text_recommendations(user_id: int, text: str, limit: int = 1):
    response = requests.get(
        f"{BASE_URL}/recommendations/text-query/{user_id}",
        params={
            "q": text,
            "limit": limit
        },
        timeout=40
    )
    response.raise_for_status()
    return response.json()


def get_main_recommendation(user_id: int, limit: int = 1):
    response = requests.get(
        f"{BASE_URL}/recommendations/vk-hybrid/{user_id}",
        params={"limit": limit},
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def get_novelty_recommendation(user_id: int, limit: int = 1):
    response = requests.get(
        f"{BASE_URL}/recommendations/novelty/{user_id}",
        params={"limit": limit},
        timeout=30
    )
    response.raise_for_status()
    return response.json()

def get_profile(user_id: int):
    response = requests.get(
        f"{BASE_URL}/onboarding/profile/{user_id}",
        timeout=10
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()

def get_favorite_recipe(user_id: int):
    response = requests.get(
        f"{BASE_URL}/recommendations/favorite/{user_id}",
        timeout=10
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()

    return response.json()

def get_next_recommendation(
    user_id: int,
    recipe_type: str | None = None,
    category: str | None = None,
    subtype: str | None = None,
    limit: int = 1
):
    params = {
        "limit": limit
    }

    if recipe_type is not None:
        params["type"] = recipe_type

    if category is not None:
        params["category"] = category

    if subtype is not None:
        params["subtype"] = subtype

    response = requests.get(
        f"{BASE_URL}/recommendations/next/{user_id}",
        params=params,
        timeout=30
    )

    print("NEXT REQUEST:", response.url)
    print("NEXT STATUS:", response.status_code)
    print("NEXT BODY:", response.text[:500])

    response.raise_for_status()
    return response.json()

def get_recipe_translation(recipe_id: int):
    response = requests.get(
        f"{BASE_URL}/translations/recipe/{recipe_id}",
        timeout=60
    )

    response.raise_for_status()

    return response.json()

def get_history(user_id: int, offset: int = 0, limit: int = 10):
    response = requests.get(
        f"{BASE_URL}/recommendations/history/{user_id}",
        params={
            "offset": offset,
            "limit": limit
        },
        timeout=10
    )

    response.raise_for_status()
    return response.json()

