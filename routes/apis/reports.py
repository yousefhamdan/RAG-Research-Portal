import json
import re
import traceback
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter

from ai_ops.chains import GenericChain
from routes.operations.base_operations import (
    BaseModel,
    GenericResponse,
    language_to_str,
    unify_id,
)
from routes.operations.reports_operations import *
from scripts.ai.articles_clustering import get_trending_articles
from scripts.ai.map_prompt import reports_mapper
from utils.mongodb import MongoDB, ReportCol

# TODO: Use asyncio.Lock() to safely change 'user_states' variable.
# TODO: We must figure out a way to handle MongoDB times better.

router = APIRouter(prefix="/reports", tags=["Reports"])

user_states = {}
reports_db = ReportCol()
reports_db.connect()


class ConnectionState:
    def __init__(self, user_id=None):
        self.chains = GenericChain(user_id=user_id)


class GenerationRequest(BaseModel):
    prompt: str
    article_id: str
    user_id: str
    language_id: str
    articles_ids: list[str]


class SearchExportRequest(BaseModel):
    articles_ids: list[str]
    user_id: str
    language_id: str


class ComparisonRequest(BaseModel):
    article_id: str
    user_id: str


class ReportRequest(BaseModel):
    user_id: str


if __name__ == "__main__":
    import json

    import requests

    request_dict = {
        "user_id": "67a64c47b1abd3bcb969f944",
        "language_id": "67a5bdab6c24df073c87fa5c",
        "articles_ids": [
            "4365ad297ff3402099255e8b",
            "684e7aec10ba9b336027d483",
            "684e7cea10ba9b336027d639",
            "f86386b3e7464593b6c892a6",
            "e00cc7a338754cea8a73b124",
        ],
    }

    response = requests.post("http://localhost:8000/media_portal/reports/search_export", json=request_dict)
    response = json.loads(response.text)

    with open("D:/test/conclusion.txt", "w", encoding="utf-8-sig") as f:
        json.dump(response, f, ensure_ascii=False, indent=4)
