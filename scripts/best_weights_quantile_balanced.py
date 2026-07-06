"""
best_weights_balanced_random.py
================================
Подбор общих весов гибридной рекомендательной системы на случайной,
но сбалансированной выборке пользователей с разным количеством оценок.

Идея:
    Не задаём диапазоны активности вручную. Сначала считаем минимальное и
    максимальное количество оценок на пользователя, затем делим пользователей
    на квантильные группы по числу оценок и из каждой группы выбираем
    одинаковое количество пользователей. Так не будет перекоса в сторону
    пользователей с маленькой или большой историей.

Методология оценки:
    Negative Sampling: для каждого пользователя кандидаты = релевантные рецепты
    из test + случайные непросмотренные рецепты. По этому пулу считаются
    Precision@K и NDCG@K для разных весов TF-IDF/SVD.
"""

from __future__ import annotations

import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from surprise import Dataset, Reader, SVD

# ─── Пути ─────────────────────────────────────────────────────────────────────
BASE_DIR          = Path(__file__).resolve().parent.parent
RECIPES_PATH      = BASE_DIR / "data" / "processed" / "recipes_clean.csv"
INTERACTIONS_PATH = BASE_DIR / "data" / "processed" / "interactions_clean.csv"
RESULTS_PATH      = BASE_DIR / "data" / "processed" / "hybrid_weights_balanced_random.csv"

# ─── Параметры ────────────────────────────────────────────────────────────────
MAX_RECIPES            = 100_000
MAX_TRAIN_INTERACTIONS = 400_000

TOP_K              = 10
RELEVANT_THRESHOLD = 4.0
N_NEGATIVES        = 200
RANDOM_STATE       = 42

# Пользователи автоматически делятся на квантильные группы по числу оценок.
# Так диапазоны строятся не вручную, а по реальному распределению данных.
MIN_RATINGS_PER_USER = 5
N_QUANTILE_BINS = 6
USERS_PER_BIN = 130   # 6 квантилей × 130 = максимум 780 пользователей

WEIGHT_GRID: list[tuple[float, float]] = [
    (0.95, 0.05),
    (0.9, 0.1),
    (0.85, 0.15),
    (0.8, 0.2),
    (0.75, 0.25),
    (0.7, 0.3),
    (0.65, 0.35),
    (0.6, 0.4),
    (0.55, 0.45),
    (0.5, 0.5),
    (0.45, 0.55),
    (0.4, 0.6),
    (0.35, 0.65),
    (0.3, 0.7),
    (0.25, 0.75),
    (0.2, 0.8),
    (0.15, 0.85),
    (0.1, 0.9),
    (0.05, 0.95)
]


# ─── Метрики ──────────────────────────────────────────────────────────────────

def precision_at_k(recommended: list, relevant: set, k: int) -> float:
    return len(set(recommended[:k]) & relevant) / k


def ndcg_at_k(recommended: list, relevant: set, k: int) -> float:
    dcg = sum(
        1.0 / np.log2(i + 2)
        for i, rid in enumerate(recommended[:k])
        if rid in relevant
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def minmax_normalize(arr: np.ndarray) -> np.ndarray:
    lo, hi = arr.min(), arr.max()
    if hi == lo:
        return np.zeros_like(arr, dtype=np.float32)
    return ((arr - lo) / (hi - lo)).astype(np.float32)


# ─── SVD ──────────────────────────────────────────────────────────────────────

def build_item_factors(svd: SVD, recipe_ids: list[int]):
    """Строит qi и bi для всех рецептов."""
    trainset  = svd.trainset
    n_factors = svd.pu.shape[1]
    n         = len(recipe_ids)

    qi = np.zeros((n, n_factors), dtype=np.float32)
    bi = np.zeros(n, dtype=np.float32)

    for i, rid in enumerate(recipe_ids):
        try:
            # ВАЖНО: recipe_id в trainset числовой, поэтому без str(rid)
            iid    = trainset.to_inner_iid(rid)
            qi[i]  = svd.qi[iid]
            bi[i]  = svd.bi[iid]
        except ValueError:
            pass

    return qi, bi


def svd_scores_for_user(
    svd: SVD, user_id: str, qi: np.ndarray, bi: np.ndarray
) -> np.ndarray:
    trainset  = svd.trainset
    global_mu = float(trainset.global_mean)

    try:
        uid    = trainset.to_inner_uid(str(user_id))
        pu     = svd.pu[uid].astype(np.float32)
        bu     = float(svd.bu[uid])
        scores = global_mu + bu + bi + (qi @ pu)
    except ValueError:
        scores = np.full(len(bi), global_mu, dtype=np.float32)

    return minmax_normalize(np.clip(scores, 1.0, 5.0))


# ─── Выбор пользователей ──────────────────────────────────────────────────────

def select_balanced_random_users(interactions: pd.DataFrame) -> tuple[list[str], pd.DataFrame]:
    """
    Делит пользователей на квантильные группы по количеству оценок.

    Почему так лучше:
      - сначала берём реальное min/max количество оценок;
      - затем строим 5–6 отрезков по квантилям;
      - из каждого отрезка берём одинаковое число пользователей;
      - итоговая выборка не перекошена ни в cold, ни в warm сторону.
    """
    counts = interactions.groupby("user_id")["rating"].count()
    counts = counts[counts >= MIN_RATINGS_PER_USER]

    min_count = int(counts.min())
    max_count = int(counts.max())

    # qcut сам строит интервалы так, чтобы в них было примерно одинаковое
    # количество пользователей. duplicates="drop" нужен, если границы совпали.
    bin_series = pd.qcut(
        counts,
        q=N_QUANTILE_BINS,
        duplicates="drop",
    )

    selected_users: list[str] = []
    rows = []

    for interval in bin_series.cat.categories:
        pool = bin_series[bin_series == interval].index.tolist()
        n = min(USERS_PER_BIN, len(pool))
        chosen = random.sample(pool, n) if n > 0 else []
        selected_users.extend(chosen)

        lo = int(np.floor(interval.left))
        hi = int(np.ceil(interval.right))

        rows.append({
            "Квантильный диапазон": f"{lo}–{hi} оценок",
            "Всего пользователей в диапазоне": len(pool),
            "Выбрано": len(chosen),
        })

    stats = pd.DataFrame(rows)
    stats.attrs["min_count"] = min_count
    stats.attrs["max_count"] = max_count
    stats.attrs["n_bins"] = len(bin_series.cat.categories)

    return selected_users, stats


# ─── Предвычисление оценок ────────────────────────────────────────────────────

def compute_all_user_scores(
    user_ids:         list[str],
    user_train:       dict[str, list],
    tfidf_matrix,
    recipe_id_to_idx: dict[int, int],
    svd:              SVD,
    qi:               np.ndarray,
    bi:               np.ndarray,
) -> dict[str, dict]:
    result: dict[str, dict] = {}

    for idx, user_id in enumerate(user_ids, 1):
        if idx % 100 == 0 or idx == len(user_ids):
            print(f"  Пользователи: {idx}/{len(user_ids)}...")

        train = user_train.get(user_id, [])

        liked_idx = [
            recipe_id_to_idx[r]
            for r, rat in train
            if rat >= RELEVANT_THRESHOLD and r in recipe_id_to_idx
        ]

        if liked_idx:
            profile        = np.asarray(tfidf_matrix[liked_idx].mean(axis=0))
            content_scores = cosine_similarity(profile, tfidf_matrix).flatten()
            content_scores = minmax_normalize(content_scores)
        else:
            content_scores = np.zeros(tfidf_matrix.shape[0], dtype=np.float32)

        svd_scores = svd_scores_for_user(svd, user_id, qi, bi)

        result[user_id] = {
            "content": content_scores,
            "svd": svd_scores,
        }

    return result


# ─── Оценка весов ─────────────────────────────────────────────────────────────

def evaluate_weights(
    user_ids:         list[str],
    user_train:       dict[str, list],
    user_test:        dict[str, list],
    all_scores:       dict[str, dict],
    recipe_ids:       list[int],
    recipe_id_to_idx: dict[int, int],
) -> pd.DataFrame:
    user_pools: list[dict] = []

    for user_id in user_ids:
        test  = user_test.get(user_id, [])
        train = user_train.get(user_id, [])

        relevant_ids = {r for r, rat in test if rat >= RELEVANT_THRESHOLD}
        if not relevant_ids:
            continue

        seen_ids = {r for r, _ in train} | {r for r, _ in test}
        available_neg = [r for r in recipe_ids if r not in seen_ids]
        negatives = random.sample(available_neg, min(N_NEGATIVES, len(available_neg)))

        pool_ids = list(relevant_ids) + negatives
        pool_idx = [recipe_id_to_idx[r] for r in pool_ids if r in recipe_id_to_idx]
        pool_ids = [r for r in pool_ids if r in recipe_id_to_idx]

        if len(pool_idx) < TOP_K:
            continue

        scores_dict = all_scores.get(user_id)
        if scores_dict is None:
            continue

        user_pools.append({
            "pool_ids": pool_ids,
            "content_pool": scores_dict["content"][pool_idx],
            "svd_pool": scores_dict["svd"][pool_idx],
            "relevant_ids": relevant_ids,
            "train_count": len(train),
        })

    print(f"  Оценено пользователей: {len(user_pools)}")

    rows = []
    for alpha, beta in WEIGHT_GRID:
        prec_list, ndcg_list = [], []

        for ud in user_pools:
            hybrid = alpha * ud["content_pool"] + beta * ud["svd_pool"]
            order = np.argsort(hybrid)[::-1]
            recommended = [ud["pool_ids"][i] for i in order]

            prec_list.append(precision_at_k(recommended, ud["relevant_ids"], TOP_K))
            ndcg_list.append(ndcg_at_k(recommended, ud["relevant_ids"], TOP_K))

        rows.append({
            "TF-IDF weight": alpha,
            "SVD weight": beta,
            f"Precision@{TOP_K}": round(float(np.mean(prec_list)), 4),
            f"NDCG@{TOP_K}": round(float(np.mean(ndcg_list)), 4),
            "Users evaluated": len(prec_list),
        })

    return pd.DataFrame(rows)


# ─── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    t0 = time.time()
    random.seed(RANDOM_STATE)
    np.random.seed(RANDOM_STATE)

    print("=" * 68)
    print("  ПОДБОР ВЕСОВ НА СБАЛАНСИРОВАННОЙ СЛУЧАЙНОЙ ВЫБОРКЕ")
    print(f"  Negative Sampling: N={N_NEGATIVES}, TOP_K={TOP_K}")
    print("=" * 68)

    print("\n[1/7] Загрузка данных...")
    recipes = pd.read_csv(RECIPES_PATH)
    interactions = pd.read_csv(INTERACTIONS_PATH)

    if "AuthorId" in interactions.columns:
        interactions = interactions.rename(columns={
            "AuthorId": "user_id", "RecipeId": "recipe_id", "Rating": "rating"
        })

    recipes = recipes.dropna(subset=["id"])
    recipes["id"] = recipes["id"].astype(int)
    recipes = recipes.head(MAX_RECIPES).reset_index(drop=True)
    available = set(recipes["id"])

    interactions = interactions[interactions["recipe_id"].isin(available)].copy()
    interactions["rating"] = interactions["rating"].astype(float)
    interactions["recipe_id"] = interactions["recipe_id"].astype(int)
    interactions["user_id"] = interactions["user_id"].astype(str)

    print(f"  Рецептов:      {len(recipes):>8,}")
    print(f"  Оценок:        {len(interactions):>8,}")
    print(f"  Пользователей: {interactions['user_id'].nunique():>8,}")

    print("\n[2/7] Сбалансированный случайный отбор пользователей по квантилям...")
    user_ids, bin_stats = select_balanced_random_users(interactions)
    print(f"  Минимум оценок у выбранных кандидатов: {bin_stats.attrs['min_count']}")
    print(f"  Максимум оценок у выбранных кандидатов: {bin_stats.attrs['max_count']}")
    print(f"  Количество квантильных диапазонов:     {bin_stats.attrs['n_bins']}")
    print()
    print(bin_stats.to_string(index=False))
    print(f"\n  Всего выбрано пользователей: {len(user_ids)}")

    print("\n[3/7] Train/Test split...")
    user_train: dict[str, list] = {}
    user_test: dict[str, list] = {}

    for user_id, grp in interactions[interactions["user_id"].isin(user_ids)].groupby("user_id"):
        ratings = list(zip(grp["recipe_id"], grp["rating"]))
        random.shuffle(ratings)
        n_test = max(2, int(round(len(ratings) * 0.2)))
        user_train[user_id] = ratings[:-n_test]
        user_test[user_id] = ratings[-n_test:]

    print("\n[4/7] Обучение SVD...")
    train_rows = [(uid, rid, rat) for uid, ratings in user_train.items() for rid, rat in ratings]

    selected = set(user_ids)
    other_df = interactions[~interactions["user_id"].isin(selected)]
    budget = MAX_TRAIN_INTERACTIONS - len(train_rows)
    if budget > 0 and len(other_df) > 0:
        other_df = other_df.sample(min(budget, len(other_df)), random_state=RANDOM_STATE)
        train_rows += list(zip(
            other_df["user_id"].astype(str),
            other_df["recipe_id"],
            other_df["rating"],
        ))

    print(f"  Строк в обучении: {len(train_rows):,}")
    train_df = pd.DataFrame(train_rows, columns=["user_id", "recipe_id", "rating"])
    trainset = (
        Dataset
        .load_from_df(train_df, Reader(rating_scale=(1, 5)))
        .build_full_trainset()
    )

    svd = SVD(n_factors=100, n_epochs=20, lr_all=0.008, reg_all=0.04, random_state=RANDOM_STATE)
    svd.fit(trainset)
    print("  SVD обучен.")

    print("\n[5/7] TF-IDF...")
    for col in ["name", "ingredients", "tags", "description", "category", "subtype"]:
        if col not in recipes.columns:
            recipes[col] = ""

    recipes["text_features"] = (
        recipes["name"].fillna("").astype(str)        + " " +
        recipes["ingredients"].fillna("").astype(str) + " " +
        recipes["tags"].fillna("").astype(str)        + " " +
        recipes["description"].fillna("").astype(str) + " " +
        recipes["category"].fillna("").astype(str)    + " " +
        recipes["subtype"].fillna("").astype(str)
    )

    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=30_000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
    )
    tfidf_matrix = vectorizer.fit_transform(recipes["text_features"])
    recipe_ids = recipes["id"].tolist()
    r2idx = {rid: i for i, rid in enumerate(recipe_ids)}
    print(f"  TF-IDF: {tfidf_matrix.shape}")

    print("\n[6/7] Предвычисление TF-IDF и SVD score...")
    qi, bi = build_item_factors(svd, recipe_ids)
    all_scores = compute_all_user_scores(user_ids, user_train, tfidf_matrix, r2idx, svd, qi, bi)

    # Диагностика SVD, чтобы сразу было видно, что он не константный.
    sample_user = next(iter(all_scores))
    print("\n  Диагностика:")
    print(f"  content std = {all_scores[sample_user]['content'].std():.4f}")
    print(f"  svd std     = {all_scores[sample_user]['svd'].std():.4f}")
    print(f"  svd unique  = {len(np.unique(all_scores[sample_user]['svd'].round(4)))}")

    print("\n[7/7] Подбор весов...")
    df = evaluate_weights(user_ids, user_train, user_test, all_scores, recipe_ids, r2idx)

    sep = "─" * 68
    pk = f"Precision@{TOP_K}"
    nk = f"NDCG@{TOP_K}"

    print(f"\n{sep}")
    print("  Итоговые метрики на сбалансированной случайной выборке")
    print(sep)
    print(df[["TF-IDF weight", "SVD weight", pk, nk, "Users evaluated"]].to_string(index=False))

    best = df.loc[df[pk].idxmax()]
    print(f"\n  ★ Лучшее по {pk}: "
          f"TF-IDF={best['TF-IDF weight']}, SVD={best['SVD weight']}, "
          f"{pk}={best[pk]}, {nk}={best[nk]}")

    df.to_csv(RESULTS_PATH, index=False, encoding="utf-8-sig")

    print(f"\n{sep}")
    print(f"  Время: {time.time() - t0:.1f} с | CSV: {RESULTS_PATH}")
    print(sep)


if __name__ == "__main__":
    main()
