from datetime import datetime, timedelta, timezone
from math import ceil
from typing import Optional, Union

import tiktoken
from bson import ObjectId

from ai_ops.chains import GenericChain
from routes.operations.base_operations import fetch_article
from scripts.ai.articles_clustering import (
    get_articles_grouped_by_recent_trends,
    get_category_values,
    get_trending_keywords,
    group_trends_by_category,
)
from scripts.ai.map_prompt import ReportsPromptsEnum, reports_mapper
from utils.mongodb import MongoDB, ReportsSaver

# TODO: Requires refactoring.

saver = ReportsSaver()
db = MongoDB()
db.connect()


class TokenLimitPreventer:
    GPT4O_TOKEN_LIMIT = 100000
    PROMPT_NAME = ReportsPromptsEnum.TOKEN_LIMIT.value

    def __init__(self, content: str, language: str, user_id: Optional[ObjectId] = None, model: str = "gpt-4o"):
        self.content = content
        self.language = language
        self.user_id = user_id
        self.encoding = tiktoken.encoding_for_model(model)

    async def summarize_content_chunks(self, chunks: list[str]) -> str:
        summary_of_chunks = []
        chain = GenericChain(user_id=self.user_id)

        for chunk in chunks:
            prompt = reports_mapper(self.PROMPT_NAME, language=self.language, report_content=chunk)
            chunk_summary = await chain.send_prompt(prompt)
            summary_of_chunks.append(chunk_summary)
            chain.set_state({"messages": []}, append=False)

        summarized_content = "\n\n".join(summary_of_chunks)
        return summarized_content

    def split_content_into_chunks(self, num_chunks: int) -> list[str]:
        content_tokens = self.encoding.encode(self.content)
        num_content_tokens = len(content_tokens)
        tokens_per_cluster = ceil(num_content_tokens / num_chunks)
        content_chunks = []

        for cluster_idx in range(num_chunks):
            start = cluster_idx * tokens_per_cluster
            end = min((cluster_idx + 1) * tokens_per_cluster, num_content_tokens)
            token_chunk = content_tokens[start:end]

            content_chunk = self.encoding.decode(token_chunk)
            content_chunks.append(content_chunk)

        return content_chunks

    def count_chunks(self, token_count: int) -> int:
        num_chunks = ceil(token_count / self.GPT4O_TOKEN_LIMIT)
        return num_chunks

    def count_tokens(self) -> int:
        num_tokens = len(self.encoding.encode(self.content))
        return num_tokens

    async def start(self) -> str:
        num_content_tokens = self.count_tokens()
        if num_content_tokens > self.GPT4O_TOKEN_LIMIT:
            num_content_chunks = self.count_chunks(num_content_tokens)
            content_chunks = self.split_content_into_chunks(num_content_chunks)
            summarized_content = await self.summarize_content_chunks(content_chunks)
            return summarized_content

        return self.content


def switch_collection(collection_name: str):
    db.collection = collection_name



# TODO: Better name for this.
def time_from():
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    period = now - start_of_day
    total_seconds = period.total_seconds()
    hours = total_seconds // 3600
    return now, start_of_day, hours


def fetch_export_reports_data(timestamp: datetime) -> str:
    db.collection = "report"
    docs = db.col_conn.find(
        {"subcriteria_id": ObjectId("6856bb99d51813f225744955"), "time.created_date": {"$gte": timestamp}}, projection=["functions_id"]
    )

    db.collection = "functions"

    export_data = []
    for doc in docs:
        data = db.col_conn.find_one({"_id": doc["functions_id"]})
        data = data["conclusion"]
        export_data.append(data)

    return "\n\n".join(export_data)


def group_articles_content(articles_ids: Union[list[dict], list[ObjectId], list[str]]) -> str:
    articles = []
    for article_id in articles_ids:
        if isinstance(article_id, dict):
            article_id = article_id["_id"]
        content, title, _ = fetch_article(article_id)
        combined = f"{title}. {content}"
        articles.append(combined)

    grouped_articles = "\n\n".join(articles).strip()
    return grouped_articles


def get_seven_days_ago() -> datetime:
    return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7)


def get_daily_reports(language: str) -> list[dict]:
    seven_days_ago = get_seven_days_ago()
    language_id = saver.get_id("language", language)
    db.collection = "report"
    print(f"Fetching reports with date >= {seven_days_ago.isoformat()}")
    reports = list(
        db.col_conn.find(
            {
                "subcriteria_id": saver.get_id("subcriteria", "Daily Report"),
                "language_id": language_id,
                "time.created_date": {"$gte": seven_days_ago},
            }
        )
    )
    print(f"Total '{language}' daily reports fetched: {len(reports)}")
    return reports





def format_text(language: str, category_data: dict):
    formatted_input = ""
    for cat in ["political", "economic", "military", "technology"]:
        if cat in category_data:
            formatted_input += f"\n\n{cat.upper()}:\n"
            if category_data[cat]["summary"]:
                formatted_input += "SUMMARY:\n" + "\n".join(category_data[cat]["summary"]) + "\n"
            if category_data[cat]["bullets"]:
                formatted_input += "BULLETS:\n" + "\n".join(category_data[cat]["bullets"]) + "\n"

    if category_data.get("prediction"):
        formatted_input += "\n\nPREDICTIONS:\n" + "\n".join(category_data["prediction"]) + "\n"
    if category_data.get("recommendation"):
        formatted_input += "\n\nRECOMMENDATIONS:\n" + "\n".join(category_data["recommendation"]) + "\n"
    return formatted_input


def replace_newlines(data):
    if isinstance(data, str):
        return data.replace("\n", "  \n")
    elif isinstance(data, dict):
        return {k: replace_newlines(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [replace_newlines(v) for v in data]
    return data




# TODO: We don't really need this to be callable from outside. Instead, we can integrate it with `group_articles_content() function`
def format_report_content(trending_articles: dict[ObjectId, list[dict]]) -> str:
    output = ""

    for category, articles_content in trending_articles.items():
        if not articles_content:
            continue
        category_name = get_category_values(category_id=category).get("en")
        output += f"Category: {category_name}\n"
        output += group_articles_content(articles_content)
        output += "\n\n"

    safe_report_content = output.replace("{", "{{").replace("}", "}}")  # TODO: This should be discussed.
    return safe_report_content
