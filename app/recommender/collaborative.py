import joblib
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODELS_DIR = BASE_DIR / "models"


class CollaborativeRecommender:
    def __init__(self):
        self.model = joblib.load(MODELS_DIR / "svd_model.pkl")
        self.trainset = joblib.load(MODELS_DIR / "svd_trainset.pkl")

        self.all_recipe_inner_ids = list(self.trainset.all_items())

    def recommend_for_user(
        self,
        user_id: int,
        top_n: int = 10,
        user_prefix: str = "d"
    ) -> list[dict]:
        recommendations = []

        raw_user_id = f"{user_prefix}_{user_id}"

        for inner_item_id in self.all_recipe_inner_ids:
            raw_recipe_id = self.trainset.to_raw_iid(inner_item_id)

            prediction = self.model.predict(
                uid=raw_user_id,
                iid=raw_recipe_id
            )

            recommendations.append({
                "recipe_id": int(raw_recipe_id),
                "score": float(prediction.est)
            })

        recommendations.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        return recommendations[:top_n]


collaborative_recommender = CollaborativeRecommender()