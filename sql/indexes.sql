-- =========================================================
-- FILE: sql/04_indexes.sql
-- Индексы для ускорения фильтрации и рекомендаций
-- =========================================================


-- =========================================================
-- Индексы recipes
-- =========================================================

CREATE INDEX idx_recipes_type
ON recipes(type);

CREATE INDEX idx_recipes_category
ON recipes(category);

CREATE INDEX idx_recipes_subtype
ON recipes(subtype);

CREATE INDEX idx_recipes_type_category_subtype
ON recipes(type, category, subtype);

CREATE INDEX idx_recipes_calories
ON recipes(calories);

CREATE INDEX idx_recipes_protein
ON recipes(protein);

CREATE INDEX idx_recipes_time_minutes
ON recipes(time_minutes);


-- =========================================================
-- Индексы users
-- =========================================================

CREATE INDEX idx_users_vk_user_id
ON users(vk_user_id);


-- =========================================================
-- Индексы user_profiles
-- =========================================================

CREATE INDEX idx_user_profiles_diet_type
ON user_profiles(diet_type);


-- =========================================================
-- Индексы ratings
-- =========================================================

CREATE INDEX idx_ratings_user_id
ON ratings(user_id);

CREATE INDEX idx_ratings_recipe_id
ON ratings(recipe_id);

CREATE INDEX idx_ratings_rating
ON ratings(rating);

CREATE INDEX idx_ratings_created_at
ON ratings(created_at);


-- =========================================================
-- Индексы shown_recipes
-- =========================================================

CREATE INDEX idx_shown_recipes_user_id
ON shown_recipes(user_id);

CREATE INDEX idx_shown_recipes_recipe_id
ON shown_recipes(recipe_id);

CREATE INDEX idx_shown_recipes_shown_at
ON shown_recipes(shown_at);

CREATE INDEX idx_shown_recipes_user_recipe
ON shown_recipes(user_id, recipe_id);


-- =========================================================
-- Индексы recommendation_logs
-- =========================================================

CREATE INDEX idx_recommendation_logs_user_id
ON recommendation_logs(user_id);

CREATE INDEX idx_recommendation_logs_recipe_id
ON recommendation_logs(recipe_id);

CREATE INDEX idx_recommendation_logs_mode
ON recommendation_logs(mode);


-- =========================================================
-- Индексы dataset_users
-- =========================================================

CREATE INDEX idx_dataset_users_dataset_user_id
ON dataset_users(dataset_user_id);


-- =========================================================
-- Индексы dataset_ratings
-- =========================================================

CREATE INDEX idx_dataset_ratings_user_id
ON dataset_ratings(dataset_user_id);

CREATE INDEX idx_dataset_ratings_recipe_id
ON dataset_ratings(recipe_id);

CREATE INDEX idx_dataset_ratings_rating
ON dataset_ratings(rating);