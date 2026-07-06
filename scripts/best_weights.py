"""
best_weights.py
===============
Подбор оптимальных весов гибридной рекомендательной системы.

Два сценария
────────────
Сценарий 1 – «Холодный пользователь»  (COLD_MIN ≤ оценок ≤ COLD_MAX):
    Мало данных, TF-IDF строит профиль из нескольких «лайков».

Сценарий 2 – «Опытный пользователь»   (оценок ≥ WARM_MIN):
    Богатая история, SVD хорошо знает пользователя.

Методология оценки: NEGATIVE SAMPLING
    Для каждого пользователя кандидаты = (тестовые релевантные) + (N случайных
    непросмотренных). Ранжируем только этот пул (~N+релевантные), считаем
    Precision@K и NDCG@K. Это стандартный протокол RecSys-оценки.

Почему не 100 000 рецептов:
    С 100 000 кандидатами и 1-2 релевантными Precision@10 ≈ 0 всегда
    и не реагирует на изменение весов. Negative sampling решает это.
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
RESULTS_PATH      = BASE_DIR / "data" / "processed" / "hybrid_weights_scenarios.csv"

# ─── Параметры ────────────────────────────────────────────────────────────────
MAX_RECIPES            = 100_000
MAX_TRAIN_INTERACTIONS = 400_000

COLD_MIN = 5
COLD_MAX = 14
WARM_MIN = 30

MAX_COLD_USERS = 400
MAX_WARM_USERS = 400

TOP_K              = 10
RELEVANT_THRESHOLD = 4.0
N_NEGATIVES        = 200   # случайных непросмотренных рецептов на пользователя

WEIGHT_GRID: list[tuple[float, float]] = [
    (0.05, 0.95),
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


# ─── SVD: векторизованное предсказание ────────────────────────────────────────

def build_item_factors(svd: SVD, recipe_ids: list[int]):
    """Строит qi (n×f) и bi (n,) для всех рецептов — делается один раз."""
    trainset  = svd.trainset
    n_factors = svd.pu.shape[1]
    n         = len(recipe_ids)

    qi = np.zeros((n, n_factors), dtype=np.float32)
    bi = np.zeros(n, dtype=np.float32)

    for i, rid in enumerate(recipe_ids):
        try:
            iid    = trainset.to_inner_iid(rid)
            qi[i]  = svd.qi[iid]
            bi[i]  = svd.bi[iid]
        except ValueError:
            pass  # неизвестный рецепт → qi=0, bi=0

    return qi, bi


def svd_scores_for_user(
    svd: SVD, user_id: str, qi: np.ndarray, bi: np.ndarray
) -> np.ndarray:
    """
    Возвращает нормализованный массив [0,1] предсказаний SVD для всех рецептов.
    Одна матричная операция вместо цикла по 100 000 рецептов.
    """
    trainset   = svd.trainset
    global_mu  = float(trainset.global_mean)

    try:
        uid    = trainset.to_inner_uid(str(user_id))
        pu     = svd.pu[uid].astype(np.float32)
        bu     = float(svd.bu[uid])
        scores = global_mu + bu + bi + (qi @ pu)
    except ValueError:
        scores = np.full(len(bi), global_mu, dtype=np.float32)

    return minmax_normalize(np.clip(scores, 1.0, 5.0))


# ─── Предвычисление оценок (тяжёлая часть, делается один раз) ────────────────

def compute_all_user_scores(
    user_ids:          list[str],
    user_train:        dict[str, list],
    tfidf_matrix,
    recipe_id_to_idx:  dict[int, int],
    svd:               SVD,
    qi:                np.ndarray,
    bi:                np.ndarray,
    label:             str,
) -> dict[str, dict]:
    """
    Для каждого пользователя предвычисляет:
      content_scores (n_recipes,) и svd_scores (n_recipes,)
    Перебор весов после этого — мгновенный.
    """
    result: dict[str, dict] = {}

    for idx, user_id in enumerate(user_ids, 1):
        if idx % 100 == 0 or idx == len(user_ids):
            print(f"  [{label}] {idx}/{len(user_ids)}...")

        train = user_train.get(user_id, [])

        # TF-IDF профиль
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

        # SVD
        svd_sc = svd_scores_for_user(svd, user_id, qi, bi)

        result[user_id] = {
            "content": content_scores,
            "svd":     svd_sc,
        }

    return result


# ─── Оценка с negative sampling ───────────────────────────────────────────────

def evaluate_scenario(
    user_ids:         list[str],
    user_train:       dict[str, list],
    user_test:        dict[str, list],
    all_scores:       dict[str, dict],
    recipe_ids:       list[int],
    recipe_id_to_idx: dict[int, int],
    weight_grid:      list[tuple[float, float]],
    k:                int,
    n_negatives:      int,
    label:            str,
) -> pd.DataFrame:
    """
    Для каждого набора весов считает Precision@K и NDCG@K
    по протоколу negative sampling.
    """
    # Предвычисляем кандидатные пулы для каждого пользователя
    user_pools: list[dict] = []

    for user_id in user_ids:
        test    = user_test.get(user_id, [])
        train   = user_train.get(user_id, [])

        relevant_ids = {r for r, rat in test if rat >= RELEVANT_THRESHOLD}
        if not relevant_ids:
            continue

        seen_ids = {r for r, _ in train} | {r for r, _ in test}

        # Отбираем негативы: только рецепты, которые пользователь не видел
        available_neg = [r for r in recipe_ids if r not in seen_ids]
        n_neg    = min(n_negatives, len(available_neg))
        negatives = random.sample(available_neg, n_neg)

        # Пул = релевантные + негативы
        pool_ids = list(relevant_ids) + negatives
        pool_idx = [recipe_id_to_idx[r] for r in pool_ids if r in recipe_id_to_idx]
        pool_ids = [pool_ids[i] for i in range(len(pool_ids))
                    if pool_ids[i] in recipe_id_to_idx]

        if len(pool_idx) < k:
            continue

        scores_dict = all_scores.get(user_id)
        if scores_dict is None:
            continue

        content_pool = scores_dict["content"][pool_idx]
        svd_pool     = scores_dict["svd"][pool_idx]

        user_pools.append({
            "pool_ids":     pool_ids,
            "content_pool": content_pool,
            "svd_pool":     svd_pool,
            "relevant_ids": relevant_ids,
        })

    print(f"  [{label}] Пул готов: {len(user_pools)} пользователей "
          f"(пул ≈ {len(relevant_ids) + n_negatives} кандидатов)")

    # Перебор весов — быстрый
    rows = []
    for alpha, beta in weight_grid:
        prec_list, ndcg_list = [], []

        for ud in user_pools:
            hybrid = alpha * ud["content_pool"] + beta * ud["svd_pool"]

            # Сортируем пул по убыванию гибридного скора
            order       = np.argsort(hybrid)[::-1]
            recommended = [ud["pool_ids"][i] for i in order]

            prec_list.append(precision_at_k(recommended, ud["relevant_ids"], k))
            ndcg_list.append(ndcg_at_k(recommended, ud["relevant_ids"], k))

        rows.append({
            "TF-IDF weight":      alpha,
            "SVD weight":         beta,
            f"Precision@{k}":     round(float(np.mean(prec_list)), 4),
            f"NDCG@{k}":          round(float(np.mean(ndcg_list)), 4),
            "Users evaluated":    len(prec_list),
        })

    return pd.DataFrame(rows)


# ─── Диагностика: корреляция content vs SVD ───────────────────────────────────

def print_score_diagnostics(
    all_scores: dict[str, dict],
    label:      str,
    n_sample:   int = 5,
) -> None:
    """Показывает, насколько коррелируют content и svd оценки (для отладки)."""
    print(f"\n  [{label}] Диагностика score-распределений (первые {n_sample} польз.):")
    for user_id in list(all_scores.keys())[:n_sample]:
        c = all_scores[user_id]["content"]
        s = all_scores[user_id]["svd"]
        corr = float(np.corrcoef(c, s)[0, 1]) if c.std() > 0 and s.std() > 0 else 0.0
        print(f"    user={user_id[:8]}  "
              f"content std={c.std():.4f}  svd std={s.std():.4f}  "
              f"corr(content,svd)={corr:.3f}  "
              f"svd unique vals={len(np.unique(s.round(4)))}")


# ─── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    t0 = time.time()
    random.seed(42)
    np.random.seed(42)

    # ── 1. Загрузка ───────────────────────────────────────────────────────────
    print("=" * 62)
    print("  ПОДБОР ВЕСОВ ГИБРИДНОЙ РЕКОМЕНДАТЕЛЬНОЙ СИСТЕМЫ")
    print("  Метод оценки: Negative Sampling (N={})".format(N_NEGATIVES))
    print("=" * 62)
    print("\n[1/7] Загрузка данных...")

    recipes      = pd.read_csv(RECIPES_PATH)
    interactions = pd.read_csv(INTERACTIONS_PATH)

    if "AuthorId" in interactions.columns:
        interactions = interactions.rename(columns={
            "AuthorId": "user_id", "RecipeId": "recipe_id", "Rating": "rating"
        })

    recipes      = recipes.dropna(subset=["id"])
    recipes["id"] = recipes["id"].astype(int)
    recipes      = recipes.head(MAX_RECIPES).reset_index(drop=True)
    available    = set(recipes["id"])

    interactions = interactions[interactions["recipe_id"].isin(available)].copy()
    interactions["rating"]    = interactions["rating"].astype(float)
    interactions["recipe_id"] = interactions["recipe_id"].astype(int)
    interactions["user_id"]   = interactions["user_id"].astype(str)

    print(f"  Рецептов:      {len(recipes):>8,}")
    print(f"  Оценок:        {len(interactions):>8,}")
    print(f"  Пользователей: {interactions['user_id'].nunique():>8,}")

    # ── 2. Группы пользователей ───────────────────────────────────────────────
    print("\n[2/7] Формирование групп...")
    counts    = interactions.groupby("user_id")["rating"].count()

    cold_pool = counts[(counts >= COLD_MIN) & (counts <= COLD_MAX)].index.tolist()
    cold_users = random.sample(cold_pool, min(MAX_COLD_USERS, len(cold_pool)))

    warm_users = (counts[counts >= WARM_MIN]
                  .nlargest(MAX_WARM_USERS)
                  .index.tolist())

    all_exp = set(cold_users) | set(warm_users)
    print(f"  Сценарий 1 (холодный {COLD_MIN}–{COLD_MAX}): {len(cold_users)} польз.")
    print(f"  Сценарий 2 (опытный  ≥{WARM_MIN}):          {len(warm_users)} польз.")

    # ── 3. Train/Test split ───────────────────────────────────────────────────
    print("\n[3/7] Train/Test split...")
    user_train: dict[str, list] = {}
    user_test:  dict[str, list] = {}

    for user_id, grp in interactions[interactions["user_id"].isin(all_exp)].groupby("user_id"):
        ratings = list(zip(grp["recipe_id"], grp["rating"]))
        random.shuffle(ratings)
        n_test          = max(2, int(round(len(ratings) * 0.2)))
        user_train[user_id] = ratings[:-n_test]
        user_test[user_id]  = ratings[-n_test:]

    # ── 4. SVD ────────────────────────────────────────────────────────────────
    print("\n[4/7] Обучение SVD...")
    train_rows = [(uid, rid, rat)
                  for uid, ratings in user_train.items()
                  for rid, rat in ratings]

    other_df = interactions[~interactions["user_id"].isin(all_exp)]
    budget   = MAX_TRAIN_INTERACTIONS - len(train_rows)
    if budget > 0 and len(other_df) > 0:
        other_df = other_df.sample(min(budget, len(other_df)), random_state=42)
        train_rows += list(zip(
            other_df["user_id"].astype(str),
            other_df["recipe_id"],
            other_df["rating"],
        ))

    print(f"  Строк в обучении: {len(train_rows):,}")
    train_df = pd.DataFrame(train_rows, columns=["user_id", "recipe_id", "rating"])
    trainset = (Dataset
                .load_from_df(train_df, Reader(rating_scale=(1, 5)))
                .build_full_trainset())

    svd = SVD(n_factors=100, n_epochs=20, lr_all=0.008, reg_all=0.04, random_state=42)
    svd.fit(trainset)
    print("  SVD обучен.")

    # ── 5. TF-IDF ─────────────────────────────────────────────────────────────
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
    vectorizer   = TfidfVectorizer(stop_words="english", max_features=30_000,
                                   ngram_range=(1, 2), sublinear_tf=True, min_df=2)
    tfidf_matrix = vectorizer.fit_transform(recipes["text_features"])
    recipe_ids   = recipes["id"].tolist()
    r2idx        = {rid: i for i, rid in enumerate(recipe_ids)}
    print(f"  TF-IDF: {tfidf_matrix.shape}")

    # ── 6. Предвычисление ─────────────────────────────────────────────────────
    print("\n[6/7] Предвычисление оценок пользователей...")
    qi, bi = build_item_factors(svd, recipe_ids)

    print("  [Холодные]")
    cold_scores = compute_all_user_scores(
        cold_users, user_train, tfidf_matrix, r2idx, svd, qi, bi, "Холодный")

    print("  [Опытные]")
    warm_scores = compute_all_user_scores(
        warm_users, user_train, tfidf_matrix, r2idx, svd, qi, bi, "Опытный")

    # Диагностика: смотрим корреляцию content и svd
    print_score_diagnostics(cold_scores, "Холодный")
    print_score_diagnostics(warm_scores, "Опытный")

    # ── 7. Оценка весов ───────────────────────────────────────────────────────
    print(f"\n[7/7] Оценка {len(WEIGHT_GRID)} наборов весов "
          f"(Precision@{TOP_K}, NDCG@{TOP_K}, {N_NEGATIVES} негативов)...")

    df_cold = evaluate_scenario(
        cold_users, user_train, user_test, cold_scores,
        recipe_ids, r2idx, WEIGHT_GRID, TOP_K, N_NEGATIVES, "Холодный")

    df_warm = evaluate_scenario(
        warm_users, user_train, user_test, warm_scores,
        recipe_ids, r2idx, WEIGHT_GRID, TOP_K, N_NEGATIVES, "Опытный")

    # Взвешенное среднее
    pk  = f"Precision@{TOP_K}"
    nk  = f"NDCG@{TOP_K}"
    nc  = df_cold["Users evaluated"].values.astype(float)
    nw  = df_warm["Users evaluated"].values.astype(float)
    tot = np.where(nc + nw == 0, 1, nc + nw)

    df_avg = df_cold[["TF-IDF weight", "SVD weight"]].copy()
    df_avg[f"Avg {pk}"] = ((df_cold[pk] * nc + df_warm[pk] * nw) / tot).round(4)
    df_avg[f"Avg {nk}"] = ((df_cold[nk] * nc + df_warm[nk] * nw) / tot).round(4)

    # ── Вывод ─────────────────────────────────────────────────────────────────
    sep = "─" * 62

    def print_table(df, title, best_col):
        print(f"\n{sep}")
        print(f"  {title}")
        print(sep)
        print(df[["TF-IDF weight", "SVD weight", pk, nk]].to_string(index=False))
        best = df.loc[df[best_col].idxmax()]
        print(f"\n  ★ Лучшее по {best_col}: "
              f"TF-IDF={best['TF-IDF weight']}, SVD={best['SVD weight']}, "
              f"{pk}={best[pk]}, {nk}={best[nk]}")

    print_table(df_cold, f"Сценарий 1 — Холодный ({COLD_MIN}–{COLD_MAX} оценок)", pk)
    print_table(df_warm, f"Сценарий 2 — Опытный (≥{WARM_MIN} оценок)",            pk)

    print(f"\n{sep}")
    print("  Усреднённая метрика")
    print(sep)
    print(df_avg.to_string(index=False))
    best_a = df_avg.loc[df_avg[f"Avg {pk}"].idxmax()]
    print(f"\n  ★ Лучшее среднее: TF-IDF={best_a['TF-IDF weight']}, "
          f"SVD={best_a['SVD weight']}, "
          f"Avg {pk}={best_a[f'Avg {pk}']}, "
          f"Avg {nk}={best_a[f'Avg {nk}']}")

    # ── CSV ───────────────────────────────────────────────────────────────────
    summary = df_cold[["TF-IDF weight", "SVD weight"]].copy()
    summary[f"Cold {pk}"]  = df_cold[pk]
    summary[f"Cold {nk}"]  = df_cold[nk]
    summary[f"Warm {pk}"]  = df_warm[pk]
    summary[f"Warm {nk}"]  = df_warm[nk]
    summary[f"Avg {pk}"]   = df_avg[f"Avg {pk}"]
    summary[f"Avg {nk}"]   = df_avg[f"Avg {nk}"]
    summary.to_csv(RESULTS_PATH, index=False, encoding="utf-8-sig")

    print(f"\n{sep}")
    print(f"  Время: {time.time() - t0:.1f} с  |  CSV: {RESULTS_PATH}")
    print(sep)


if __name__ == "__main__":
    main()
