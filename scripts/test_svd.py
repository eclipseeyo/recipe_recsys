import pandas as pd
from surprise import Dataset, Reader, SVD, accuracy
from surprise.model_selection import train_test_split, GridSearchCV



CSV_PATH = "data/processed/interactions_clean.csv"


def evaluate_svd_from_csv():
    df = pd.read_csv(CSV_PATH)

    df = df.rename(columns={
        "AuthorId": "user_id",
        "RecipeId": "recipe_id",
        "Rating": "rating"
    })

    df = df[["user_id", "recipe_id", "rating"]].dropna()
    df["user_id"] = df["user_id"].astype(str)
    df["recipe_id"] = df["recipe_id"].astype(str)
    df["rating"] = df["rating"].astype(float)

    reader = Reader(rating_scale=(1, 5))

    data = Dataset.load_from_df(
        df[["user_id", "recipe_id", "rating"]],
        reader
    )

    trainset, testset = train_test_split(
        data,
        test_size=0.2,
        random_state=42
    )

    model = SVD(
        n_factors=100,
        n_epochs=20,
        lr_all=0.008,
        reg_all=0.04,
        random_state=42
    )

    model.fit(trainset)

    predictions = model.test(testset)

    rmse = accuracy.rmse(predictions, verbose=False)
    mae = accuracy.mae(predictions, verbose=False)

    print("SVD evaluation")
    print(f"Total ratings: {len(df)}")
    print(f"Train ratings: {trainset.n_ratings}")
    print(f"Test ratings: {len(testset)}")
    print(f"Users: {df['user_id'].nunique()}")
    print(f"Recipes: {df['recipe_id'].nunique()}")
    print(f"RMSE: {rmse:.4f}")
    print(f"MAE: {mae:.4f}")


if __name__ == "__main__":
    evaluate_svd_from_csv()