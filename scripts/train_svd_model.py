import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

import joblib
import pandas as pd
from surprise import Dataset, Reader, SVD

from app.database import SessionLocal
from app.models.dataset_rating import DatasetRating
from app.models.rating import Rating


MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)


def train_svd_model():
    db = SessionLocal()

    try:
        dataset_rows = db.query(
            DatasetRating.dataset_user_id,
            DatasetRating.recipe_id,
            DatasetRating.rating
        ).all()

        real_rows = db.query(
            Rating.user_id,
            Rating.recipe_id,
            Rating.rating
        ).all()

        data = []

        for user_id, recipe_id, rating in dataset_rows:
            data.append({
                "user_id": f"d_{user_id}",
                "recipe_id": str(recipe_id),
                "rating": rating
            })

        for user_id, recipe_id, rating in real_rows:
            data.append({
                "user_id": f"vk_{user_id}",
                "recipe_id": str(recipe_id),
                "rating": rating
            })

        if not data:
            raise ValueError("No ratings found")

        df = pd.DataFrame(data)

        reader = Reader(rating_scale=(1, 5))

        dataset = Dataset.load_from_df(
            df[["user_id", "recipe_id", "rating"]],
            reader
        )

        trainset = dataset.build_full_trainset()

        model = SVD(
            n_factors=100,
            n_epochs=20,
            lr_all=0.008,
            reg_all=0.04,
            random_state=42
        )

        model.fit(trainset)

        joblib.dump(model, MODELS_DIR / "svd_model.pkl")
        joblib.dump(trainset, MODELS_DIR / "svd_trainset.pkl")

        print("SVD model trained successfully")
        print(f"Total ratings: {len(df)}")
        print(f"Dataset ratings: {len(dataset_rows)}")
        print(f"Real user ratings: {len(real_rows)}")
        print(f"Users: {df['user_id'].nunique()}")
        print(f"Recipes: {df['recipe_id'].nunique()}")

    finally:
        db.close()


if __name__ == "__main__":
    train_svd_model()