import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

import joblib

from sklearn.feature_extraction.text import TfidfVectorizer

from app.database import SessionLocal
from app.models.recipe import Recipe


MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)


def build_recipe_text(recipe: Recipe) -> str:
    return " ".join([
        recipe.name or "",
        recipe.ingredients or "",
        recipe.tags or "",
        recipe.description or "",
        recipe.type or "",
        recipe.category or "",
        recipe.subtype or "",
    ])


def train_content_model():
    db = SessionLocal()

    try:
        recipes = db.query(Recipe).order_by(Recipe.id).all()

        if not recipes:
            raise ValueError("No recipes found in database")

        recipe_ids = [recipe.id for recipe in recipes]
        texts = [build_recipe_text(recipe) for recipe in recipes]

        vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=50000,
            ngram_range=(1, 2)
        )

        tfidf_matrix = vectorizer.fit_transform(texts)

        joblib.dump(vectorizer, MODELS_DIR / "tfidf_vectorizer.pkl")
        joblib.dump(tfidf_matrix, MODELS_DIR / "tfidf_matrix.pkl")
        joblib.dump(recipe_ids, MODELS_DIR / "recipe_ids.pkl")

        print(f"Content model trained successfully")
        print(f"Recipes: {len(recipe_ids)}")
        print(f"TF-IDF shape: {tfidf_matrix.shape}")

    finally:
        db.close()


if __name__ == "__main__":
    train_content_model()