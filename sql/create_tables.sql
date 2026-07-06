-- =========================================================
-- FILE: sql/01_create_tables.sql
-- Основные таблицы дипломного проекта
-- =========================================================

DROP TABLE IF EXISTS recommendation_logs CASCADE;
DROP TABLE IF EXISTS shown_recipes CASCADE;
DROP TABLE IF EXISTS ratings CASCADE;
DROP TABLE IF EXISTS user_profiles CASCADE;
DROP TABLE IF EXISTS users CASCADE;

DROP TABLE IF EXISTS dataset_ratings CASCADE;
DROP TABLE IF EXISTS dataset_users CASCADE;

DROP TABLE IF EXISTS recipes CASCADE;


-- =========================================================
-- Рецепты
-- Данные из recipes_clean.csv
-- =========================================================

CREATE TABLE recipes (
    id INT PRIMARY KEY,

    name TEXT NOT NULL,
    ingredients TEXT NOT NULL,
    tags TEXT,
    description TEXT,

    calories NUMERIC(10,2),
    protein NUMERIC(10,2),
    fat NUMERIC(10,2),
    carbs NUMERIC(10,2),

    type VARCHAR(50) NOT NULL,
    -- food / drink

    category VARCHAR(100) NOT NULL,
    -- main_dish / breakfast / snack / bakery / dessert / sauce / drink

    subtype VARCHAR(100) NOT NULL,
    -- chicken / beef / pasta / rice / cocktail / hot / other и т.д.

    time_minutes INT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- Реальные пользователи VK
-- =========================================================

CREATE TABLE users (
    id SERIAL PRIMARY KEY,

    vk_user_id BIGINT UNIQUE NOT NULL,

    first_name TEXT,
    last_name TEXT,

    is_onboarding_completed BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- Анкета пользователя
-- =========================================================

CREATE TABLE user_profiles (
    user_id INT PRIMARY KEY
        REFERENCES users(id)
        ON DELETE CASCADE,

    diet_type VARCHAR(100),
    -- regular / vegetarian / vegan / high_protein / low_calorie

    allergies TEXT,
    -- например: peanut, milk, egg

    favorite_products TEXT,
    -- например: chicken, rice, cheese

    disliked_products TEXT,
    -- например: pork, mushrooms

    preferred_cuisine TEXT,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- Оценки реальных пользователей VK
-- =========================================================

CREATE TABLE ratings (
    id SERIAL PRIMARY KEY,

    user_id INT NOT NULL
        REFERENCES users(id)
        ON DELETE CASCADE,

    recipe_id INT NOT NULL
        REFERENCES recipes(id)
        ON DELETE CASCADE,

    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),

    source VARCHAR(50) DEFAULT 'vk',
    -- vk / onboarding

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(user_id, recipe_id)
);


-- =========================================================
-- История показанных рецептов
-- Нужна для кнопок "Следующий рецепт" и "Что-то новое"
-- =========================================================

CREATE TABLE shown_recipes (
    id SERIAL PRIMARY KEY,

    user_id INT NOT NULL
        REFERENCES users(id)
        ON DELETE CASCADE,

    recipe_id INT NOT NULL
        REFERENCES recipes(id)
        ON DELETE CASCADE,

    mode VARCHAR(100),
    -- onboarding / personal / text_search / category_search / novelty

    query_text TEXT,

    shown_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- Лог рекомендательной системы
-- Нужен для анализа и диплома
-- =========================================================

CREATE TABLE recommendation_logs (
    id SERIAL PRIMARY KEY,

    user_id INT
        REFERENCES users(id)
        ON DELETE CASCADE,

    recipe_id INT
        REFERENCES recipes(id)
        ON DELETE CASCADE,

    content_score NUMERIC(10,5),
    collaborative_score NUMERIC(10,5),
    popularity_score NUMERIC(10,5),
    novelty_penalty NUMERIC(10,5),
    final_score NUMERIC(10,5),

    mode VARCHAR(100),
    -- personal / text_search / category_search / novelty

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- Пользователи из датасета Food.com
-- Храним отдельно от реальных VK-пользователей
-- =========================================================

CREATE TABLE dataset_users (
    id SERIAL PRIMARY KEY,

    dataset_user_id INT UNIQUE NOT NULL
);


-- =========================================================
-- Оценки из датасета Food.com
-- Данные из interactions_clean.csv
-- Используются для обучения collaborative filtering
-- =========================================================

CREATE TABLE dataset_ratings (
    id SERIAL PRIMARY KEY,

    dataset_user_id INT NOT NULL
        REFERENCES dataset_users(id)
        ON DELETE CASCADE,

    recipe_id INT NOT NULL
        REFERENCES recipes(id)
        ON DELETE CASCADE,

    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(dataset_user_id, recipe_id)
);

CREATE TABLE IF NOT EXISTS recipe_translations (
    recipe_id INTEGER PRIMARY KEY REFERENCES recipes(id) ON DELETE CASCADE,

    name_ru TEXT NOT NULL,
    ingredients_ru TEXT NOT NULL,
    description_ru TEXT NOT NULL,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);