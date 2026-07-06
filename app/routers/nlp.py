from fastapi import APIRouter

from app.services.nlp_service import parse_user_query

from pydantic import BaseModel
from app.services.nlp_service import parse_profile_field


router = APIRouter(
    prefix="/nlp",
    tags=["nlp"]
)


@router.get("/parse")
def parse_text_query(q: str):
    return parse_user_query(q)

class ProfileFieldParseRequest(BaseModel):
    field: str
    text: str


@router.post("/parse-profile-field")
def parse_profile_field_endpoint(data: ProfileFieldParseRequest):
    return parse_profile_field(
        field=data.field,
        text=data.text
    )