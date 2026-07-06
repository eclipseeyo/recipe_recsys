from bot import states
from bot.api_client import (
    create_or_get_user,
    save_profile,
    parse_profile_field,
    get_onboarding_recommendations,
    save_rating,
    get_text_recommendations,
    get_main_recommendation,
    get_novelty_recommendation,
    get_profile,
    get_favorite_recipe,
    get_next_recommendation,
    get_recipe_translation,
    get_history
)
from bot.keyboards import (
    start_keyboard,
    diet_keyboard,
    rating_keyboard,
    main_menu_keyboard,
    start_rating_keyboard,
    recipe_action_keyboard,
    profile_text_field_keyboard,
    favorite_action_keyboard,
    recipe_type_keyboard,
    food_category_keyboard,
    drink_subtype_keyboard,
    main_dish_keyboard,
    snack_keyboard,
    bakery_keyboard,
    dessert_keyboard,
    sauce_keyboard,
    history_keyboard,
    history_recipe_action_keyboard
)


DIET_MAP = {
    "Обычное": "regular",
    "Вегетарианец": "vegetarian",
    "Веган": "vegan",
    "Высокобелковое": "high_protein",
    "Низкокалорийное": "low_calorie",
}

CATEGORY_MAP = {
    "🔎 Завтрак": "breakfast",
    "🍲 Основные блюда": "main_dish",
    "🥪 Закуски": "snack",
    "🥖 Выпечка": "bakery",
    "🍰 Десерты": "dessert",
    "🧂 Соусы и заправки": "sauce",
}

MAIN_DISH_SUBTYPE_MAP = {
    "🍗 Курица": "chicken",
    "🐄 Говядина": "beef",
    "🐖 Свинина": "pork",
    "🐟 Рыба / морепродукты": "fish",
    "🥦 Овощи": "vegetable",
    "🍝 Паста": "pasta",
    "🍚 Рис": "rice",
    "🍲 Супы / рагу": "soup",
    "🎲 Не важно": "any",
}

SNACK_SUBTYPE_MAP = {
    "🥗 Салаты": "salad",
    "🥪 Сэндвичи / тосты": "sandwich",
    "🧀 Сырные": "cheese",
    "🍟 Жареные": "fried",
    "🎲 Не важно": "any",
}

BAKERY_SUBTYPE_MAP = {
    "🍞 Хлеб": "bread",
    "🥐 Сдоба": "pastry",
    "🥧 Пироги": "pie",
    "🍕 Пицца": "pizza",
    "🎲 Не важно": "any",
}

DESSERT_SUBTYPE_MAP = {
    "🍪 Печенье": "cookie",
    "🎂 Торты": "cake",
    "🍫 Сладости": "sweets",
    "🍨 Холодные": "cold",
    "🎲 Не важно": "any",
}

SAUCE_SUBTYPE_MAP = {
    "🫙 Соусы": "sauce",
    "🥗 Заправки": "dressing",
    "🧄 Намазки": "spread",
    "🎲 Не важно": "any",
}

def format_recipe(item: dict) -> str:
    recipe = item["recipe"]

    try:
        translation = get_recipe_translation(recipe["id"])

        name = translation["name_ru"]
        ingredients = translation["ingredients_ru"]
        description = translation["description_ru"]

    except Exception:
        name = recipe["name"]
        ingredients = recipe["ingredients"]
        description = recipe["description"]

    return (
        f"🍽 {name}\n\n"
        f"⏱ Время: {recipe.get('time_minutes')} мин.\n"
        f"🔥 Калории: {recipe.get('calories')}\n"
        f"🥩 Белки: {recipe.get('protein')}\n"
        f"🍞 Углеводы: {recipe.get('carbs')}\n"
        f"🧈 Жиры: {recipe.get('fat')}\n\n"
        f"🧂 Ингредиенты:\n{ingredients}\n\n"
        f"👨‍🍳 Приготовление:\n{description}"
    )

def start_onboarding(vk_user_id: int, user_id: int, send):
    old_profile = get_profile(user_id)

    states.user_states[vk_user_id] = states.ONBOARDING_DIET
    states.user_data[vk_user_id] = {
        "user_id": user_id,
        "old_profile": old_profile
    }

    send(
        vk_user_id,
        "Выбери тип питания:",
        diet_keyboard()
    )

    print("OLD PROFILE:", old_profile)


def send_next_onboarding_recipe(vk_user_id: int, send):
    data = states.user_data[vk_user_id]
    recipes = data.get("onboarding_recipes", [])
    index = data.get("onboarding_index", 0)

    if index >= len(recipes):
        states.user_states[vk_user_id] = states.MAIN_MENU
        send(
            vk_user_id,
            "Отлично! Первичная настройка завершена. Теперь я могу рекомендовать рецепты.",
            main_menu_keyboard()
        )
        return

    current = recipes[index]
    data["current_recipe"] = current

    send(
        vk_user_id,
        format_recipe(current) + "\n\nОцени рецепт от 1 до 5:",
        rating_keyboard()
    )


def handle_message(vk_user_id: int, text: str, send):
    text = text.strip()

    user = create_or_get_user(vk_user_id=vk_user_id)
    user_id = user["id"]

    state = states.user_states.get(vk_user_id)

    if state is None:
        profile = get_profile(user_id)

        if profile:
            states.user_states[vk_user_id] = states.MAIN_MENU
            state = states.MAIN_MENU
        else:
            states.user_states[vk_user_id] = states.START
            state = states.START

    if text.lower() in ["начать", "/start", "старт"]:
        profile = get_profile(user_id)

        if profile:
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "С возвращением! Что хочешь сделать?",
                main_menu_keyboard()
            )
            return

        states.user_states[vk_user_id] = states.START

        send(
            vk_user_id,
            "Привет! Я помогу подобрать рецепт под твои вкусы.\n\n"
            "Сначала можно пройти короткую анкету.",
            start_keyboard()
        )
        return

    if state == states.START:
        if text == "Пройти анкету":
            start_onboarding(vk_user_id, user_id, send)
            return

        if text == "Пропустить":
            states.user_states[vk_user_id] = states.MAIN_MENU
            send(
                vk_user_id,
                "Хорошо, можно начать без анкеты.",
                main_menu_keyboard()
            )
            return

        send(
            vk_user_id,
            "Выбери действие:",
            start_keyboard()
        )
        return

    if state == states.ONBOARDING_DIET:
        if text not in DIET_MAP:
            send(vk_user_id, "Пожалуйста, выбери тип питания кнопкой.", diet_keyboard())
            return

        states.user_data[vk_user_id]["diet_type"] = DIET_MAP[text]
        states.user_states[vk_user_id] = states.ONBOARDING_ALLERGIES

        old_profile = states.user_data[vk_user_id].get("old_profile")

        current_allergies = ""
        if old_profile:
            current_allergies = old_profile.get("allergies") or ""

        send(
            vk_user_id,
            "Напиши, на что у тебя аллергия.\n"
            f"Сейчас сохранено: {current_allergies or 'ничего'}\n\n"
            "Можешь написать новое значение или выбрать кнопку.",
            profile_text_field_keyboard()
        )
        return

    if state == states.ONBOARDING_ALLERGIES:
        old_profile = states.user_data[vk_user_id].get("old_profile")

        if text == "Оставить как есть" and old_profile:
            value = old_profile.get("allergies") or ""
        elif text == "Нет":
            value = ""
        else:
            value = parse_profile_field("allergies", text)

        states.user_data[vk_user_id]["allergies"] = value
        states.user_states[vk_user_id] = states.ONBOARDING_FAVORITES

        current_favorites = ""
        if old_profile:
            current_favorites = old_profile.get("favorite_products") or ""

        send(
            vk_user_id,
            "Теперь напиши продукты, которые ты любишь.\n"
            f"Сейчас сохранено: {current_favorites or 'ничего'}\n\n"
            "Можешь написать новое значение или выбрать кнопку.",
            profile_text_field_keyboard()
        )
        return

    if state == states.ONBOARDING_FAVORITES:
        old_profile = states.user_data[vk_user_id].get("old_profile")

        if text == "Оставить как есть" and old_profile:
            value = old_profile.get("favorite_products") or ""
        elif text == "Нет":
            value = ""
        else:
            value = parse_profile_field("favorite_products", text)

        states.user_data[vk_user_id]["favorite_products"] = value
        states.user_states[vk_user_id] = states.ONBOARDING_DISLIKES

        current_dislikes = ""
        if old_profile:
            current_dislikes = old_profile.get("disliked_products") or ""

        send(
            vk_user_id,
            "Теперь напиши продукты, которые ты не любишь.\n"
            f"Сейчас сохранено: {current_dislikes or 'ничего'}\n\n"
            "Можешь написать новое значение или выбрать кнопку.",
            profile_text_field_keyboard()
        )
        return

    if state == states.ONBOARDING_DISLIKES:
        old_profile = states.user_data[vk_user_id].get("old_profile")

        if text == "Оставить как есть" and old_profile:
            value = old_profile.get("disliked_products") or ""
        elif text == "Нет":
            value = ""
        else:
            value = parse_profile_field("disliked_products", text)

        data = states.user_data[vk_user_id]
        data["disliked_products"] = value

        save_profile(
            user_id=data["user_id"],
            diet_type=data.get("diet_type", "regular"),
            allergies=data.get("allergies", ""),
            favorite_products=data.get("favorite_products", ""),
            disliked_products=data.get("disliked_products", "")
        )

        states.user_states[vk_user_id] = states.ASK_START_RATING

        send(
            vk_user_id,
            "Анкета сохранена.\n\n"
            "Хочешь оценить 15 рецептов, чтобы рекомендации стали точнее?",
            start_rating_keyboard()
        )
        return
    
    if state == states.ASK_START_RATING:
        data = states.user_data[vk_user_id]

        if text == "Оценить рецепты":
            recipes = get_onboarding_recommendations(
                user_id=data["user_id"],
                limit=15
            )

            data["onboarding_recipes"] = recipes
            data["onboarding_index"] = 0

            states.user_states[vk_user_id] = states.ONBOARDING_RATING

            send(
                vk_user_id,
                "Хорошо. Я буду показывать рецепты по одному, а ты оценивай их от 1 до 5."
            )

            send_next_onboarding_recipe(vk_user_id, send)
            return

        if text == "Пропустить":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Хорошо, можно начать без стартовых оценок.",
                main_menu_keyboard()
            )
            return

        send(
            vk_user_id,
            "Выбери: оценить рецепты или пропустить.",
            start_rating_keyboard()
        )
        return

    if state == states.ONBOARDING_RATING:
        data = states.user_data[vk_user_id]

        if text in ["1", "2", "3", "4", "5"]:
            current = data.get("current_recipe")
            if current:
                save_rating(
                    user_id=data["user_id"],
                    recipe_id=current["recipe"]["id"],
                    rating=int(text)
                )

        elif text != "Пропустить":
            send(vk_user_id, "Оцени рецепт кнопкой от 1 до 5 или нажми «Пропустить».", rating_keyboard())
            return

        data["onboarding_index"] = data.get("onboarding_index", 0) + 1
        send_next_onboarding_recipe(vk_user_id, send)
        return

    if state == states.MAIN_MENU:
        if text == "🍽 Дай рецепт":
            states.user_states[vk_user_id] = states.CHOOSE_RECIPE_TYPE

            send(
                vk_user_id,
                "Что вы хотите?",
                recipe_type_keyboard()
            )

            return
        
        if text == "❤️ Из моего любимого":
            favorite = get_favorite_recipe(user_id=user_id)

            if favorite:
                states.user_states[vk_user_id] = states.VIEWING_FAVORITE
                states.user_data.setdefault(vk_user_id, {})
                states.user_data[vk_user_id]["user_id"] = user_id
                states.user_data[vk_user_id]["current_recipe"] = favorite

                send(
                    vk_user_id,
                    format_recipe(favorite) + "\n\nЭто один из рецептов, которые ты оценил на 5.",
                    favorite_action_keyboard()
                )
            else:
                send(
                    vk_user_id,
                    "У тебя пока нет любимых рецептов. Ставь оценку 5 рецептам, которые понравились.",
                    main_menu_keyboard()
                )
            return

        if text == "🎲 Что-то новое":
            recs = get_novelty_recommendation(user_id=user_id, limit=1)
            if recs:
                send(vk_user_id, format_recipe(recs[0]), main_menu_keyboard())
            else:
                send(vk_user_id, "Пока не нашёл новый рецепт.", main_menu_keyboard())
            return

        if text == "🔍 Написать запрос":
            states.user_states[vk_user_id] = states.WAITING_TEXT_QUERY
            send(vk_user_id, "Напиши, что хочешь приготовить. Например: острое с курицей и рисом.")
            return

        if text == "👤 Изменить анкету":
            start_onboarding(vk_user_id, user_id, send)
            return
        
        if text == "📜 История рецептов":
            offset = 0
            history = get_history(
                user_id=user_id,
                offset=offset,
                limit=10
            )

            if not history:
                send(
                    vk_user_id,
                    "История пока пустая.",
                    main_menu_keyboard()
                )
                return

            states.user_states[vk_user_id] = states.VIEWING_HISTORY
            states.user_data.setdefault(vk_user_id, {})
            states.user_data[vk_user_id]["history_offset"] = offset
            states.user_data[vk_user_id]["history_items"] = history

            message = "📜 Последние показанные рецепты:\n\n"

            for index, item in enumerate(history, start=1):
                recipe = item["recipe"]
                rating = item.get("rating")

                rating_text = f" — твоя оценка: {rating}" if rating else ""

                message += f"{index}. {recipe['name']}{rating_text}\n"

            send(
                vk_user_id,
                message,
                history_keyboard(
                    count=len(history),
                    has_next=len(history) == 10
                )
            )
            return

        send(vk_user_id, "Выбери действие в меню.", main_menu_keyboard())
        return
    
    if state == states.VIEWING_HISTORY:
        data = states.user_data.get(vk_user_id, {})
        history = data.get("history_items", [])
        offset = data.get("history_offset", 0)

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )
            return

        if text == "➡ Следующие 10":
            new_offset = offset + 10

            next_history = get_history(
                user_id=user_id,
                offset=new_offset,
                limit=10
            )

            if not next_history:
                send(
                    vk_user_id,
                    "Это все показанные вам рецепты.",
                    history_keyboard(
                        count=len(history),
                        has_next=False
                    )
                )
                return

            data["history_offset"] = new_offset
            data["history_items"] = next_history

            message = "📜 Следующие показанные рецепты:\n\n"

            for index, item in enumerate(next_history, start=1):
                recipe = item["recipe"]
                rating = item.get("rating")

                rating_text = f" — твоя оценка: {rating}" if rating else ""

                message += f"{index}. {recipe['name']}{rating_text}\n"

            send(
                vk_user_id,
                message,
                history_keyboard(
                    count=len(next_history),
                    has_next=len(next_history) == 10
                )
            )
            return

        if text.isdigit():
            number = int(text)

            if number < 1 or number > len(history):
                send(
                    vk_user_id,
                    "Выбери номер рецепта из списка.",
                    history_keyboard(
                        count=len(history),
                        has_next=len(history) == 10
                    )
                )
                return

            item = history[number - 1]

            states.user_states[vk_user_id] = states.VIEWING_RECIPE
            states.user_data.setdefault(vk_user_id, {})
            states.user_data[vk_user_id]["current_recipe"] = item
            states.user_data[vk_user_id]["last_recommendation_mode"] = {
                "mode": "history"
            }

            send(
                vk_user_id,
                format_recipe(item) + "\n\nОцени рецепт или вернись в главное меню:",
                history_recipe_action_keyboard()
            )
            return

        send(
            vk_user_id,
            "Выбери рецепт по номеру или нажми кнопку.",
            history_keyboard(
                count=len(history),
                has_next=len(history) == 10
            )
        )
        return
    
    if state == states.CHOOSE_RECIPE_TYPE:

        if text == "🍲 Еда":
            states.user_states[vk_user_id] = states.CHOOSE_CATEGORY

            send(
                vk_user_id,
                "Выберите категорию:",
                food_category_keyboard()
            )

            return

        if text == "🥤 Напитки":
            states.user_states[vk_user_id] = states.CHOOSE_SUBTYPE

            states.user_data.setdefault(vk_user_id, {})
            states.user_data[vk_user_id]["selected_type"] = "drink"

            send(
                vk_user_id,
                "Выберите тип напитка:",
                drink_subtype_keyboard()
            )

            return

        if text == "🍽 Дай рецепт":
            recs = get_main_recommendation(
                user_id=user_id,
                limit=1
            )

            if recs:
                states.user_states[vk_user_id] = states.VIEWING_RECIPE

                states.user_data.setdefault(vk_user_id, {})
                states.user_data[vk_user_id]["current_recipe"] = recs[0]

                states.user_data[vk_user_id]["last_recommendation_mode"] = {
                    "type": None,
                    "category": None,
                    "subtype": None,
                }

                send(
                    vk_user_id,
                    format_recipe(recs[0]),
                    recipe_action_keyboard()
                )

            return

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )

            return
        
    if state == states.CHOOSE_CATEGORY:

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )
            return

        category = CATEGORY_MAP.get(text)

        if not category:
            send(
                vk_user_id,
                "Выберите категорию кнопкой.",
                food_category_keyboard()
            )
            return

        states.user_data.setdefault(vk_user_id, {})
        states.user_data[vk_user_id]["selected_type"] = "food"
        states.user_data[vk_user_id]["selected_category"] = category

        if category == "breakfast":
            recs = get_next_recommendation(
                user_id=user_id,
                recipe_type="food",
                category="breakfast",
                limit=1
            )

            if recs:
                states.user_states[vk_user_id] = states.VIEWING_RECIPE

                states.user_data[vk_user_id]["current_recipe"] = recs[0]

                states.user_data[vk_user_id]["last_recommendation_mode"] = {
                    "type": "food",
                    "category": "breakfast",
                    "subtype": None,
                }

                send(
                    vk_user_id,
                    format_recipe(recs[0]),
                    recipe_action_keyboard()
                )

            return

        states.user_states[vk_user_id] = states.CHOOSE_SUBTYPE

        if category == "main_dish":
            send(
                vk_user_id,
                "Выберите подкатегорию:",
                main_dish_keyboard()
            )
            return
        
        if category == "snack":
            send(vk_user_id, "Выберите подкатегорию:", snack_keyboard())
            return

        if category == "bakery":
            send(vk_user_id, "Выберите подкатегорию:", bakery_keyboard())
            return

        if category == "dessert":
            send(vk_user_id, "Выберите подкатегорию:", dessert_keyboard())
            return

        if category == "sauce":
            send(vk_user_id, "Выберите подкатегорию:", sauce_keyboard())
            return

        send(
            vk_user_id,
            f"Категория выбрана: {text}\n\nПодкатегории пока не подключены."
        )

        return
    
    if state == states.CHOOSE_SUBTYPE:

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )
            return

        category = states.user_data[vk_user_id].get("selected_category")
        selected_type = states.user_data[vk_user_id].get("selected_type")

        subtype = None

        if selected_type == "drink":

            drink_map = {
                "☕ Горячие": "hot",
                "🥛 Молочные": "milk",
                "🧃 Соки / смузи": "juice_smoothie",
                "🍹 Коктейли": "cocktail",
                "🎲 Не важно": "any",
            }

            subtype = drink_map.get(text)

        elif category == "main_dish":
            subtype = MAIN_DISH_SUBTYPE_MAP.get(text)

        elif category == "snack":
            subtype = SNACK_SUBTYPE_MAP.get(text)

        elif category == "bakery":
            subtype = BAKERY_SUBTYPE_MAP.get(text)

        elif category == "dessert":
            subtype = DESSERT_SUBTYPE_MAP.get(text)

        elif category == "sauce":
            subtype = SAUCE_SUBTYPE_MAP.get(text)

        if subtype is None:
            send(
                vk_user_id,
                "Выберите вариант кнопкой."
            )
            return

        recs = get_next_recommendation(
            user_id=user_id,
            recipe_type=selected_type,
            category=category,
            subtype=subtype,
            limit=1
        )

        if not recs:
            send(
                vk_user_id,
                "По этому запросу ничего не найдено."
            )
            return

        states.user_states[vk_user_id] = states.VIEWING_RECIPE

        states.user_data[vk_user_id]["current_recipe"] = recs[0]

        states.user_data[vk_user_id]["last_recommendation_mode"] = {
            "type": selected_type,
            "category": category,
            "subtype": subtype,
        }

        send(
            vk_user_id,
            format_recipe(recs[0]),
            recipe_action_keyboard()
        )

        return

    if state == states.WAITING_TEXT_QUERY:
        recs = get_text_recommendations(user_id=user_id, text=text, limit=1)
        states.user_states[vk_user_id] = states.MAIN_MENU

        if recs:
            states.user_states[vk_user_id] = states.VIEWING_RECIPE

            states.user_data.setdefault(vk_user_id, {})
            states.user_data[vk_user_id]["user_id"] = user_id
            states.user_data[vk_user_id]["current_recipe"] = recs[0]
            states.user_data[vk_user_id]["last_recommendation_mode"] = {
                "mode": "text_query",
                "query": text
            }

            send(
                vk_user_id,
                format_recipe(recs[0]) + "\n\nОцени рецепт или выбери действие:",
                recipe_action_keyboard()
            )
        else:
            states.user_states[vk_user_id] = states.MAIN_MENU
            send(
                vk_user_id,
                "Не нашёл подходящий рецепт. Попробуй другой запрос.",
                main_menu_keyboard()
            )
        return
    
    if state == states.VIEWING_RECIPE:
        data = states.user_data.get(vk_user_id, {})
        current = data.get("current_recipe")
        is_history_mode = data.get("last_recommendation_mode", {}).get("mode") == "history"

        if text in ["1", "2", "3", "4", "5"]:
            if current:
                save_rating(
                    user_id=user_id,
                    recipe_id=current["recipe"]["id"],
                    rating=int(text)
                )

            send(
                vk_user_id,
                "Спасибо за оценку!",
                history_recipe_action_keyboard() if is_history_mode else recipe_action_keyboard()
            )
            return

        if text == "➡ Следующий рецепт":
            mode = data.get("last_recommendation_mode", {})

            if mode.get("mode") == "text_query":
                recs = get_text_recommendations(
                    user_id=user_id,
                    text=mode.get("query", ""),
                    limit=1
                )
            else:
                recs = get_next_recommendation(
                    user_id=user_id,
                    recipe_type=mode.get("type"),
                    category=mode.get("category"),
                    subtype=mode.get("subtype"),
                    limit=1
                )

            if recs:
                data["current_recipe"] = recs[0]

                send(
                    vk_user_id,
                    format_recipe(recs[0]) + "\n\nОцени рецепт или выбери действие:",
                    recipe_action_keyboard()
                )
            else:
                send(
                    vk_user_id,
                    "Пока не нашёл следующий рецепт.",
                    main_menu_keyboard()
                )
                states.user_states[vk_user_id] = states.MAIN_MENU

            return

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )
            return

        send(
            vk_user_id,
            "Оцени рецепт от 1 до 5 или выбери действие.",
            history_recipe_action_keyboard() if is_history_mode else recipe_action_keyboard()
        )
        return
    
    if state == states.VIEWING_FAVORITE:
        if text == "➡ Следующий рецепт":
            favorite = get_favorite_recipe(user_id=user_id)

            if favorite:
                states.user_data[vk_user_id]["current_recipe"] = favorite

                send(
                    vk_user_id,
                    format_recipe(favorite) + "\n\nЭто один из рецептов, которые ты оценил на 5.",
                    favorite_action_keyboard()
                )
            else:
                states.user_states[vk_user_id] = states.MAIN_MENU

                send(
                    vk_user_id,
                    "У тебя пока нет любимых рецептов.",
                    main_menu_keyboard()
                )

            return

        if text == "🏠 Главное меню":
            states.user_states[vk_user_id] = states.MAIN_MENU

            send(
                vk_user_id,
                "Главное меню:",
                main_menu_keyboard()
            )
            return

        send(
            vk_user_id,
            "Выбери действие кнопкой.",
            favorite_action_keyboard()
        )
        return
    
    