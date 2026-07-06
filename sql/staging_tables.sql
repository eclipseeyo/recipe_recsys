-- =========================================================
-- FILE: sql/02_staging_tables.sql
-- Временные таблицы для импорта CSV через pgAdmin
-- =========================================================

DROP TABLE IF EXISTS recipes_raw;
DROP TABLE IF EXISTS interactions_raw;


-- =========================================================
-- Временная таблица для recipes_clean.csv
-- Колонки должны совпадать с твоим CSV
-- =========================================================

CREATE TABLE recipes_raw (
    id INT,
    name TEXT,
    ingredients TEXT,
    tags TEXT,
    description TEXT,

    calories NUMERIC(10,2),
    protein NUMERIC(10,2),
    fat NUMERIC(10,2),
    carbs NUMERIC(10,2),

    type VARCHAR(50),
    category VARCHAR(100),
    subtype VARCHAR(100),

    time_minutes INT
);


-- =========================================================
-- Временная таблица для interactions_clean.csv
-- =========================================================

CREATE TABLE interactions_raw (
    user_id INT,
    recipe_id INT,
    rating INT
);


-- После этого:
-- 1. В pgAdmin импортируешь recipes_clean.csv в recipes_raw
-- 2. В pgAdmin импортируешь interactions_clean.csv в interactions_raw
-- 3. Потом запускаешь sql/03_load_data.sql