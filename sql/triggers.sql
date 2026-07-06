-- =========================================================
-- FILE: sql/06_triggers.sql
-- Триггеры для дипломной БД
-- =========================================================


-- =========================================================
-- Автоматическое обновление updated_at в user_profiles
-- =========================================================

CREATE OR REPLACE FUNCTION update_user_profile_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS trg_update_user_profile_timestamp
ON user_profiles;


CREATE TRIGGER trg_update_user_profile_timestamp
BEFORE UPDATE ON user_profiles
FOR EACH ROW
EXECUTE FUNCTION update_user_profile_timestamp();


-- =========================================================
-- Запрет повторного показа одного и того же рецепта
-- одному пользователю в течение 24 часов
-- =========================================================

CREATE OR REPLACE FUNCTION prevent_recent_recipe_repeat()
RETURNS TRIGGER AS $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM shown_recipes
        WHERE user_id = NEW.user_id
          AND recipe_id = NEW.recipe_id
          AND shown_at > CURRENT_TIMESTAMP - INTERVAL '24 hours'
    ) THEN
        RAISE EXCEPTION 'Recipe was already shown to this user during last 24 hours';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS trg_prevent_recent_recipe_repeat
ON shown_recipes;


CREATE TRIGGER trg_prevent_recent_recipe_repeat
BEFORE INSERT ON shown_recipes
FOR EACH ROW
EXECUTE FUNCTION prevent_recent_recipe_repeat();


-- =========================================================
-- Автоматическое завершение онбординга
-- если пользователь поставил 10 или больше оценок
-- =========================================================

CREATE OR REPLACE FUNCTION complete_onboarding_after_ratings()
RETURNS TRIGGER AS $$
DECLARE
    ratings_count INT;
BEGIN
    SELECT COUNT(*)
    INTO ratings_count
    FROM ratings
    WHERE user_id = NEW.user_id;

    IF ratings_count >= 10 THEN
        UPDATE users
        SET is_onboarding_completed = TRUE
        WHERE id = NEW.user_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS trg_complete_onboarding_after_ratings
ON ratings;


CREATE TRIGGER trg_complete_onboarding_after_ratings
AFTER INSERT ON ratings
FOR EACH ROW
EXECUTE FUNCTION complete_onboarding_after_ratings();