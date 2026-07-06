from app.recommender.content_based import content_recommender
from app.recommender.collaborative import collaborative_recommender


class HybridRecommender:
    def recommend(
        self,
        query: str,
        dataset_user_id: int,
        top_n: int = 10,
        content_weight: float = 0.7,
        collaborative_weight: float = 0.3,
        candidate_count: int = 200
    ) -> list[dict]:

        # 1. Сначала берём кандидатов только по content-based
        content_results = content_recommender.score_by_text(
            query=query,
            top_n=candidate_count
        )

        results = []

        for item in content_results:
            recipe_id = item["recipe_id"]
            content_score = item["content_score"]

            # 2. SVD предсказывает оценку только для content-кандидатов
            prediction = collaborative_recommender.model.predict(
                uid=dataset_user_id,
                iid=recipe_id
            )

            raw_collaborative_score = float(prediction.est)

            # 3. Нормализация SVD: 1–5 → 0–1
            collaborative_score = (raw_collaborative_score - 1) / 4

            final_score = (
                content_weight * content_score
                + collaborative_weight * collaborative_score
            )

            results.append({
                "recipe_id": recipe_id,
                "content_score": content_score,
                "collaborative_score": collaborative_score,
                "final_score": final_score
            })

        results.sort(
            key=lambda x: x["final_score"],
            reverse=True
        )

        return results[:top_n]


hybrid_recommender = HybridRecommender()