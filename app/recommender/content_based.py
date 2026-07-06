import joblib
from pathlib import Path

from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODELS_DIR = BASE_DIR / "models"


class ContentBasedRecommender:
    def __init__(self):
        self.vectorizer = joblib.load(MODELS_DIR / "tfidf_vectorizer.pkl")
        self.tfidf_matrix = joblib.load(MODELS_DIR / "tfidf_matrix.pkl")
        self.recipe_ids = joblib.load(MODELS_DIR / "recipe_ids.pkl")

    def recommend_by_text(self, query: str, top_n: int = 10) -> list[int]:
        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector,
            self.tfidf_matrix
        ).flatten()

        top_indices = scores.argsort()[::-1][:top_n]

        return [
            self.recipe_ids[index]
            for index in top_indices
        ]

    def recommend_similar_to_recipe(
        self,
        recipe_id: int,
        top_n: int = 10
    ) -> list[int]:
        if recipe_id not in self.recipe_ids:
            return []

        recipe_index = self.recipe_ids.index(recipe_id)

        recipe_vector = self.tfidf_matrix[recipe_index]

        scores = cosine_similarity(
            recipe_vector,
            self.tfidf_matrix
        ).flatten()

        top_indices = scores.argsort()[::-1]

        result = []

        for index in top_indices:
            current_recipe_id = self.recipe_ids[index]

            if current_recipe_id == recipe_id:
                continue

            result.append(current_recipe_id)

            if len(result) >= top_n:
                break

        return result
    
    def score_by_text(self, query: str, top_n: int = 100) -> list[dict]:
        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector,
            self.tfidf_matrix
        ).flatten()

        top_indices = scores.argsort()[::-1][:top_n]

        return [
            {
                "recipe_id": self.recipe_ids[index],
                "content_score": float(scores[index])
            }
            for index in top_indices
        ]


content_recommender = ContentBasedRecommender()