-- =========================================================
-- FILE: sql/03_load_data.sql
-- Перенос данных из raw-таблиц в основные таблицы
-- =========================================================


-- =========================================================
-- Загрузка рецептов
-- =========================================================

INSERT INTO recipes (
    id,
    name,
    ingredients,
    tags,
    description,
    calories,
    protein,
    fat,
    carbs,
    type,
    category,
    subtype,
    time_minutes
)
SELECT
    id,
    name,
    ingredients,
    tags,
    description,
    calories,
    protein,
    fat,
    carbs,
    type,
    category,
    subtype,
    time_minutes
FROM recipes_raw
WHERE id IS NOT NULL
ON CONFLICT (id) DO NOTHING;


-- =========================================================
-- Загрузка пользователей из датасета
-- =========================================================

INSERT INTO dataset_users (dataset_user_id)
SELECT DISTINCT user_id
FROM interactions_raw
WHERE user_id IS NOT NULL
ON CONFLICT (dataset_user_id) DO NOTHING;


-- =========================================================
-- Загрузка оценок из датасета
-- =========================================================

INSERT INTO dataset_ratings (
    dataset_user_id,
    recipe_id,
    rating
)
SELECT
    du.id,
    ir.recipe_id,
    ir.rating
FROM interactions_raw ir
JOIN dataset_users du
    ON du.dataset_user_id = ir.user_id
JOIN recipes r
    ON r.id = ir.recipe_id
WHERE ir.rating BETWEEN 1 AND 5
ON CONFLICT (dataset_user_id, recipe_id) DO NOTHING;