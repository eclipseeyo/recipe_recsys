-- =========================================================
-- FILE: sql/05_views.sql
-- Представления для анализа, статистики и рекомендаций
-- =========================================================


-- =========================================================
-- Статистика оценок рецептов по данным Food.com
-- =========================================================

CREATE OR REPLACE VIEW dataset_recipe_rating_stats AS
SELECT
    r.id AS recipe_id,
    r.name,
    r.type,
    r.category,
    r.subtype,
    COUNT(dr.id) AS rating_count,
    ROUND(AVG(dr.rating), 2) AS avg_rating
FROM recipes r
LEFT JOIN dataset_ratings dr
    ON r.id = dr.recipe_id
GROUP BY
    r.id,
    r.name,
    r.type,
    r.category,
    r.subtype;


-- =========================================================
-- Популярные рецепты по данным Food.com
-- Используется для cold start
-- =========================================================

CREATE OR REPLACE VIEW popular_dataset_recipes AS
SELECT
    recipe_id,
    name,
    type,
    category,
    subtype,
    rating_count,
    avg_rating
FROM dataset_recipe_rating_stats
WHERE rating_count >= 5
ORDER BY avg_rating DESC, rating_count DESC;


-- =========================================================
-- Статистика оценок реальных пользователей VK
-- =========================================================

CREATE OR REPLACE VIEW vk_recipe_rating_stats AS
SELECT
    r.id AS recipe_id,
    r.name,
    r.type,
    r.category,
    r.subtype,
    COUNT(rt.id) AS rating_count,
    ROUND(AVG(rt.rating), 2) AS avg_rating
FROM recipes r
LEFT JOIN ratings rt
    ON r.id = rt.recipe_id
GROUP BY
    r.id,
    r.name,
    r.type,
    r.category,
    r.subtype;


-- =========================================================
-- Активность реальных пользователей
-- =========================================================

CREATE OR REPLACE VIEW vk_user_activity AS
SELECT
    u.id AS user_id,
    u.vk_user_id,
    COUNT(r.id) AS ratings_count,
    ROUND(AVG(r.rating), 2) AS avg_user_rating
FROM users u
LEFT JOIN ratings r
    ON u.id = r.user_id
GROUP BY
    u.id,
    u.vk_user_id;


-- =========================================================
-- Количество рецептов по категориям и подкатегориям
-- =========================================================

CREATE OR REPLACE VIEW recipe_category_stats AS
SELECT
    type,
    category,
    subtype,
    COUNT(*) AS recipes_count
FROM recipes
GROUP BY
    type,
    category,
    subtype
ORDER BY
    recipes_count DESC;


-- =========================================================
-- Последние показанные рецепты
-- =========================================================

CREATE OR REPLACE VIEW recent_shown_recipes AS
SELECT
    sr.user_id,
    sr.recipe_id,
    r.name,
    r.type,
    r.category,
    r.subtype,
    sr.mode,
    sr.query_text,
    sr.shown_at
FROM shown_recipes sr
JOIN recipes r
    ON r.id = sr.recipe_id
ORDER BY sr.shown_at DESC;