from fastapi import FastAPI

from app.routers.recipes import router as recipes_router
from app.routers.recommendations import router as recommendations_router
from app.routers.users import router as users_router
from app.routers.ratings import router as ratings_router
from app.routers.onboarding import router as onboarding_router
from app.routers.shown_recipes import router as shown_recipes_router
from app.routers.nlp import router as nlp_router
from app.routers.translations import router as translations_router


app = FastAPI(
    title="Recipe Recommender API",
    description="Backend for hybrid recipe recommendation system",
    version="0.1.0"
)

app.include_router(recipes_router)
app.include_router(recommendations_router)
app.include_router(users_router)
app.include_router(ratings_router)
app.include_router(onboarding_router)
app.include_router(shown_recipes_router)
app.include_router(nlp_router)
app.include_router(translations_router)


@app.get("/")
def root():
    return {
        "message": "Recipe Recommender API is running"
    }