import json
from typing import Any

from openai import OpenAI

from app.config import settings


client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)


SYSTEM_PROMPT = """
Ты модуль NLP для рекомендательной системы рецептов.

Твоя задача: превратить свободный текст пользователя на русском языке
в структурированный JSON для поиска рецептов.

Ты НЕ рекомендуешь рецепт.
Ты только извлекаешь параметры запроса.

Доступные type:
- food
- drink

Доступные category:
- main_dish
- breakfast
- snack
- bakery
- dessert
- sauce
- drink

Доступные subtype:
- chicken
- beef
- pork
- fish
- vegetable
- pasta
- rice
- soup
- salad
- sandwich
- cheese
- fried
- bread
- pastry
- pie
- pizza
- cookie
- cake
- sweets
- cold
- hot
- milk
- juice_smoothie
- cocktail
- sauce
- dressing
- spread
- other

Доступные diet_type:
- regular
- vegetarian
- vegan
- high_protein
- low_calorie

Возвращай только JSON.
"""


def parse_user_query(text: str) -> dict[str, Any]:
    response = client.chat.completions.create(
        model=settings.OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""
Разбери запрос пользователя:

{text}

Верни JSON строго в таком формате:
{{
  "query": "короткий поисковый запрос на английском",
  "type": "food или drink или null",
  "category": "одно значение из списка или null",
  "subtype": "одно значение из списка или null",
  "ingredients": ["список ингредиентов на английском"],
  "exclude_ingredients": ["что исключить на английском"],
  "diet_type": "одно значение из списка или null",
  "max_time_minutes": число или null
}}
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
            "query": text,
            "type": None,
            "category": None,
            "subtype": None,
            "ingredients": [],
            "exclude_ingredients": [],
            "diet_type": None,
            "max_time_minutes": None,
        }
    

def parse_profile_field(field: str, text: str) -> dict:
    response = client.chat.completions.create(
        model=settings.OPENROUTER_MODEL,
        messages=[
            {
                "role": "system",
                "content": """
Ты NLP-модуль для анкеты пользователя в рекомендательной системе рецептов.

Твоя задача — перевести русский текст пользователя в английские ключевые слова через запятую.

Поля:
- allergies: аллергены
- favorite_products: любимые продукты
- disliked_products: нелюбимые продукты

Если пользователь написал "нет", "ничего", "отсутствуют" — верни пустую строку.

Возвращай только JSON:
{
  "value": "english words separated by comma"
}
"""
            },
            {
                "role": "user",
                "content": f"""
Поле анкеты: {field}
Текст пользователя: {text}
"""
            }
        ],
        temperature=0
    )

    content = response.choices[0].message.content

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {"value": ""}