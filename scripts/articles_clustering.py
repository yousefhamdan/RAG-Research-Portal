from datetime import datetime, timedelta, timezone
from typing import Literal, Optional, Union, overload

import requests
from bson import ObjectId

from db.mongodb import MongoDB, MongoOps

# TODO: THIS SCRIPT NEEDS BETTER TYPE-HINTS (OVERLOAD). ALSO, MANY FUNCTIONS ARE OBSOLETE.

db = MongoDB()
db.connect()

mongo_ops = MongoOps(db)

TWENTY_FOUR_HOURS = datetime.now(timezone.utc) - timedelta(hours=24)


def get_confidential_id(type: str):
    db.collection = "confidential"
    result = db.col_conn.find_one({"value": type})
    return result["_id"]


def get_trending_keywords(timestamp: Optional[datetime] | None = None, value_or_id: Literal["value", "id"] = "value") -> list[dict]:
    db.collection = "trend"
    if value_or_id not in ["value", "id"]:
        raise ValueError("error: wrong value, please select one of the following ['value', 'id']")
    if timestamp is None:
        query = {"is_trending": True}
    else:
        query = {"$or": [{"is_trending": True}, {"time.end_date": {"$gte": timestamp}}]}
    projection = {"value": 1, "category_id": 1, "_id": 1}
    trending_docs = list(db.col_conn.find(query, projection))
    formated_trending_kewords = []
    kewords_id = []
    for trending_doc in trending_docs:
        if value_or_id == "value":
            category = get_category_values(trending_doc["category_id"])
            formated_keword_string = f"Keword: {trending_doc["value"]} for Category: {category}"
            formated_trending_kewords.append(formated_keword_string)
            return formated_trending_kewords
        else:
            kewords_id.append(trending_doc["_id"])
            return kewords_id


@overload
def group_trends_by_category(trends: dict[ObjectId, list[dict]]) -> dict[ObjectId, list[dict[ObjectId, list]]]: ...


@overload
def group_trends_by_category(trends: list[dict]) -> dict[ObjectId, list[dict]]: ...


def group_trends_by_category(
    trends: dict[ObjectId, list[dict]] | list[dict],
) -> dict[ObjectId, list[dict[ObjectId, list]]] | dict[ObjectId, list[dict]]:
    """
    **This function should be strictly given one of these two cases:**
    - `dict[ObjectId, list[dict]]`: The keys are trending keywords IDs, and the values are lists of news documents.
    - `list[dict]`: A list of news documents.
    """

    grouped_trends = {}
    if isinstance(trends, dict) and isinstance(list(trends.keys())[0], ObjectId):
        for trend_id, news_articles in trends.items():
            grouped_trends.setdefault(news_articles[0]["category_id"], []).append({trend_id: news_articles})
    elif isinstance(trends, list) and isinstance(trends[0], dict):
        for news_article in trends:
            grouped_trends.setdefault(news_article["category_id"], []).append(news_article)
    else:
        raise TypeError(f"<Error: data type {type(trends)} for parameter 'trends' is unacceptable>")

    return grouped_trends


def get_category_values(category_id: ObjectId) -> dict:
    db.collection = "category"
    category_doc = db.col_conn.find_one({"_id": category_id})
    return {"en": category_doc.get("value"), "ar": category_doc.get("value_ar")}


def get_articles_by_trends(category_id, trend_ids, date):
    confidential_id = get_confidential_id("Public")
    db.collection = "news"

    filtered_articles = db.col_conn.find(
        {
            "category_id": category_id,
            "trend_ids": {"$in": trend_ids},
            "updated_by.time": {"$gte": date},
            "confidential_id": confidential_id,
        }
    )
    return filtered_articles


def get_article_functionality(article):
    functions_id = article.get("functions_id")

    db.collection = "functionalities"
    func_doc = db.col_conn.find_one({"_id": functions_id})
    return func_doc.get("content", ""), func_doc.get("statistics", "")


def trigger_statistics_generation(language_id, article_id):
    request_payload = {
        "prompt": "67b4845d7581f54890893f9d",
        "article_id": str(article_id),
        "user_id": "444444444444444444444444",
        "language_id": str(language_id),
    }
    requests.post("http://localhost:8000/media_portal/articles/buttons", json=request_payload)


def get_articles_grouped_by_recent_trends(trends_by_category, date: datetime):
    result = {"en": {}, "ar": {}}

    for category_id, trend_list in trends_by_category.items():
        category_values = get_category_values(category_id)
        initialize_category_in_result(result, category_values)

        trend_ids = [trend["_id"] for trend in trend_list]
        trend_id_to_value = {str(trend["_id"]): trend["value"] for trend in trend_list}
        articles = get_articles_by_trends(category_id, trend_ids, date)
        for article in articles:
            process_article(article, trend_id_to_value, category_values, result)
    return result


def initialize_category_in_result(result, category_values):
    for lang in ["en", "ar"]:
        result[lang].setdefault(category_values[lang], {})


def process_article(article, trend_id_to_value, category_values, result):
    article_id = article.get("_id")
    language_id = article.get("language_id")
    content, statistics = get_article_functionality(article)

    # if statistics == "":
    #     trigger_statistics_generation(language_id, article_id)
    #     content, statistics = get_article_functionality(article)

    for trend_id in article.get("trend_ids", []):
        trend_id_str = str(trend_id)
        if trend_id_str in trend_id_to_value:
            trend_val = trend_id_to_value[trend_id_str]
            append_article_to_result(result, category_values, trend_val, content, article.get("title"), article.get("publish_date", ""))


def append_article_to_result(result, category_values, trend_val, content, title, publish_date):
    for lang in ["en", "ar"]:
        result[lang][category_values[lang]].setdefault(trend_val, []).append(
            {"title": title, "content": content, "publish_date": publish_date}
        )


@overload
def fetch_trending_news(
    trending_keywords: list[dict], timestamp: Optional[datetime], include_keyword: Literal[True], api_news_only: bool
) -> dict[ObjectId, list[dict]]: ...


@overload
def fetch_trending_news(
    trending_keywords: list[dict], timestamp: Optional[datetime], include_keyword: Literal[False], api_news_only: bool
) -> list[dict]: ...


def fetch_trending_news(
    trending_keywords: list[dict], timestamp: Optional[datetime] = None, include_keyword: bool = False, api_news_only: bool = True
) -> Union[dict[ObjectId, list[dict]], list[dict]]:
    db.collection = "news"

    trending_news = {}
    for trending_keyword in trending_keywords:
        if timestamp is None:
            timestamp = trending_keyword["time"][-1]["start_date"]
        timestamp += timedelta(hours=3)  # type: ignore

        if api_news_only:
            query = {
                "trend_ids": trending_keyword["_id"],
                "updated_by.time": {"$gt": timestamp},
                "confidential_id": ObjectId("67a5bed96c24df073c87fa63"),
            }
        else:
            query = {"trend_ids": trending_keyword["_id"], "updated_by.time": {"$gt": timestamp}}

        trending_docs = list(db.col_conn.find(query))
        if trending_docs:
            trending_news[trending_keyword["_id"]] = list(trending_docs)

    if not include_keyword:
        trending_news_list = []
        for news_articles in trending_news.values():
            trending_news_list += news_articles
        return trending_news_list

    return trending_news


@overload
def get_trending_articles(
    timestamp: Optional[datetime], include_keyword: Literal[True], include_category: Literal[True], api_news_only: bool
) -> dict[ObjectId, dict[ObjectId, list[dict]]]: ...


@overload
def get_trending_articles(
    timestamp: Optional[datetime], include_keyword: Literal[True], include_category: Literal[False], api_news_only: bool
) -> dict[ObjectId, list[dict]]: ...


@overload
def get_trending_articles(
    timestamp: Optional[datetime], include_keyword: Literal[False], include_category: Literal[True], api_news_only: bool
) -> dict[ObjectId, list[dict]]: ...


@overload
def get_trending_articles(
    timestamp: Optional[datetime], include_keyword: Literal[False], include_category: Literal[False], api_news_only: bool
) -> list[dict]: ...


def fetch_trending_news(trending_keyword_id: ObjectId, days_ago: int = 7):
    db.collection = "news"
    # Calculate timestamp as "days_ago" days before now, then add 3 hours
    timestamp = datetime.now() - timedelta(days=days_ago)
    filter_timestamp = timestamp + timedelta(hours=3)
    query = {
        "trend_ids": trending_keyword_id,
        "updated_by.time": {"$gte": filter_timestamp},
    }
    trending_news = list(db.col_conn.find(query))
    return trending_news


if __name__ == "__main__":
    trends = get_trending_keywords()
    grouped_trends = group_trends_by_category(trends)
    grouped_articles = get_articles_grouped_by_recent_trends(grouped_trends, TWENTY_FOUR_HOURS)
    articles = get_trending_articles_timebased(timestamp=TWENTY_FOUR_HOURS)
    print(articles)
