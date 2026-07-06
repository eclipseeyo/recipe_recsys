from vk_api.keyboard import VkKeyboard, VkKeyboardColor


def start_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button("Пройти анкету", color=VkKeyboardColor.POSITIVE)
    keyboard.add_button("Пропустить", color=VkKeyboardColor.SECONDARY)
    return keyboard.get_keyboard()


def diet_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("Обычное", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("Вегетарианец", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("Веган", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("Высокобелковое", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("Низкокалорийное", color=VkKeyboardColor.PRIMARY)

    return keyboard.get_keyboard()


def rating_keyboard():
    keyboard = VkKeyboard(one_time=False)

    for i in range(1, 6):
        keyboard.add_button(str(i), color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("Пропустить", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()


def main_menu_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🍽 Дай рецепт", color=VkKeyboardColor.POSITIVE)
    keyboard.add_button("❤️ Из моего любимого", color=VkKeyboardColor.POSITIVE)
    keyboard.add_line()
    
    keyboard.add_button("🎲 Что-то новое", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🔍 Написать запрос", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()

    keyboard.add_button("📜 История рецептов", color=VkKeyboardColor.SECONDARY)
    keyboard.add_button("👤 Изменить анкету", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def start_rating_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("Оценить рецепты", color=VkKeyboardColor.POSITIVE)
    keyboard.add_button("Пропустить", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()


def recipe_action_keyboard():
    keyboard = VkKeyboard(one_time=False)

    for i in range(1, 6):
        keyboard.add_button(str(i), color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("➡ Следующий рецепт", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def profile_text_field_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("Оставить как есть", color=VkKeyboardColor.SECONDARY)
    keyboard.add_button("Нет", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()


def favorite_action_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("➡ Следующий рецепт", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def recipe_type_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🍲 Еда", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥤 Напитки", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🍽 Дай рецепт", color=VkKeyboardColor.POSITIVE)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def food_category_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🔎 Завтрак", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍲 Основные блюда", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🥪 Закуски", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥖 Выпечка", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🍰 Десерты", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🧂 Соусы и заправки", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def drink_subtype_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("☕ Горячие", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥛 Молочные", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🧃 Соки / смузи", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍹 Коктейли", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def main_dish_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🍗 Курица", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🐄 Говядина", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🐖 Свинина", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🐟 Рыба / морепродукты", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🥦 Овощи", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍝 Паста", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🍚 Рис", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍲 Супы / рагу", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def snack_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🥗 Салаты", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥪 Сэндвичи / тосты", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🧀 Сырные", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍟 Жареные", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def bakery_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🍞 Хлеб", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥐 Сдоба", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🥧 Пироги", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍕 Пицца", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def dessert_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🍪 Печенье", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🎂 Торты", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🍫 Сладости", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🍨 Холодные", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def sauce_keyboard():
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button("🫙 Соусы", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("🥗 Заправки", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🧄 Намазки", color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🎲 Не важно", color=VkKeyboardColor.SECONDARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def history_keyboard(count: int, has_next: bool = True):
    keyboard = VkKeyboard(one_time=False)

    for i in range(1, count + 1):
        if i > 1 and (i - 1) % 5 == 0:
            keyboard.add_line()

        keyboard.add_button(str(i), color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()

    if has_next:
        keyboard.add_button("➡ Следующие 10", color=VkKeyboardColor.PRIMARY)

    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()

def history_recipe_action_keyboard():
    keyboard = VkKeyboard(one_time=False)

    for i in range(1, 6):
        keyboard.add_button(str(i), color=VkKeyboardColor.PRIMARY)

    keyboard.add_line()
    keyboard.add_button("🏠 Главное меню", color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()