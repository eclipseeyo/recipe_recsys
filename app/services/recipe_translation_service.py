import json

from sqlalchemy.orm import Session
from openai import OpenAI

from app.config import settings
from app.models.recipe import Recipe
from app.models.recipe_translation import RecipeTranslation


client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)


SYSTEM_PROMPT = """
Ты профессиональный редактор кулинарных рецептов.

Твоя задача:
1. Перевести рецепт на русский язык.
2. Сделать текст понятным для обычного пользователя.
3. Не добавлять новых ингредиентов.
4. Не менять смысл рецепта.
5. НЕ возвращать JSON внутри полей.
6. Ингредиенты оформи обычным текстовым списком, каждый ингредиент с новой строки и с маркером "- ".
7. Приготовление оформи пошагово: "1. ...", "2. ...", "3. ...", каждый пункт с новой строки.
8. Не используй фигурные скобки { }.
9. Не используй кавычки вокруг каждого ингредиента.
10. Не добавляй комментарии от себя.

Возвращай строго JSON такого вида:
{
  "name_ru": "Название рецепта на русском",
  "ingredients_ru": "- ингредиент 1\\n- ингредиент 2\\n- ингредиент 3",
  "description_ru": "1. Первый шаг.\\n2. Второй шаг.\\n3. Третий шаг."
}
"""


def translate_recipe_with_llm(recipe: Recipe) -> dict:
    response = client.chat.completions.create(
        model=settings.OPENROUTER_MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": f"""
Название:
{recipe.name}

Ингредиенты:
{recipe.ingredients}

Описание приготовления:
{recipe.description}
"""
            }
        ],
        temperature=0
    )

    content = response.choices[0].message.content

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {
            "name_ru": recipe.name,
            "ingredients_ru": recipe.ingredients,
            "description_ru": recipe.description,
        }


def get_or_create_recipe_translation(
    db: Session,
    recipe: Recipe
) -> RecipeTranslation:
    translation = (
        db.query(RecipeTranslation)
        .filter(RecipeTranslation.recipe_id == recipe.id)
        .first()
    )

    if translation:
        return translation

    translated = translate_recipe_with_llm(recipe)

    translation = RecipeTranslation(
        recipe_id=recipe.id,
        name_ru=clean_translated_text(translated.get("name_ru") or recipe.name),
        ingredients_ru=clean_translated_text(translated.get("ingredients_ru") or recipe.ingredients),
        description_ru=clean_translated_text(translated.get("description_ru") or recipe.description),
    )

    db.add(translation)
    db.commit()
    db.refresh(translation)

    return translation

def clean_translated_text(text: str) -> str:
    if not text:
        return ""

    return (
        text
        .replace("{", "")
        .replace("}", "")
        .replace('"', "")
        .replace(";", "\n")
        .strip()
    )