import io
import json
import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Generator, Optional, Tuple, Union
from uuid import uuid4

import requests
from bson.objectid import ObjectId
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from config import (
    DATABANK_API,
    DATE_FORMAT,
    MONGODB_DATABASE,
    MONGODB_HOST,
    MONGODB_PASSWORD,
    MONGODB_PORT,
    MONGODB_USERNAME,
    STORAGE_BASE_PATH,
    STORAGE_IP,
    STORAGE_TEMP_PATH,
    STR_ERR_VAL,
)
from scripts.read_mongodb_schema import read_schema

# from sources.types import SourceTypes


class ReportsTypes(Enum):
    SEARCH_EXPORT = "search_export"
    TOP_IMPORTANT = "top_important_daily"
    KEY_SUBJECTS = "key_subjects"
    MONITORING = "monitoring"
    ESTIMATION = "daily_estimation"


reports_types = [_type.value for _type in ReportsTypes]


class MongoDB:
    mongodb_schema = read_schema()

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
        collection: Optional[str] = None,
    ):
        self.username = username
        self.password = password
        self.host = host
        self.port = port
        self._database = database
        self._collection = collection
        self._conn: MongoClient | None = None
        self._db_conn: Collection | None = None
        self._col_conn: Database | None = None

    def set_username(self, username: str):
        self.username = username

    def set_password(self, password: str):
        self.password = password

    def set_host(self, host: str):
        self.host = host

    def set_port(self, port: str):
        self.port = port

    @property
    def database(self) -> str:
        return self._database

    @database.setter
    def database(self, database: str):
        self._database = database
        self._db_conn = self._conn[self._database]
        self._col_conn = self._db_conn[self._collection]

    @property
    def collection(self) -> str:
        return self._collection

    @collection.setter
    def collection(self, collection: str):
        self._collection = collection
        self._col_conn = self._db_conn[self._collection]

    @property
    def conn(self) -> MongoClient:
        return self._conn

    @property
    def db_conn(self) -> Database:
        return self._db_conn

    @property
    def col_conn(self) -> Collection:
        return self._col_conn

    def connect(self):
        self._conn = MongoClient(f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}?authSource=admin")
        self._db_conn = self._conn[self.database]
        self._col_conn = self._db_conn[self.collection] if self.collection else None

    def disconnect(self):
        self.conn.close()

    def list_databases(self) -> list:
        databases = [name["name"] for name in self.conn.list_databases()]
        return databases

    def list_collections(self) -> list:
        collections = [name["name"] for name in self.db_conn.list_collections()]
        return collections


class MongoVS(MongoDB):
    def fetch_documents(
        self, use_collections: Union[list[str], None] = None, query: dict = {}, skip: int = 0, max_docs: int = 0, batch_size: int = 0
    ) -> Generator:
        if not use_collections:
            collections = self.list_collections()
        else:
            collections = use_collections

        for collection in collections:
            docs_to_yield = []
            self.collection = collection

            with self.conn.start_session() as session:
                documents = (
                    self.col_conn.find(query, session=session, no_cursor_timeout=True).skip(skip).limit(max_docs).batch_size(batch_size)
                )

                try:
                    for document in documents:
                        docs_to_yield.append(document)
                        if len(docs_to_yield) == batch_size:
                            yield docs_to_yield
                            docs_to_yield = []

                    if docs_to_yield:
                        yield docs_to_yield
                finally:
                    self.disconnect()
                    session.end_session()


class MongoOps:
    def __init__(self, db: MongoDB):
        self.db = db

    @staticmethod
    def _generate_objectid():
        doc_id_hex = uuid4().hex[:24]
        object_id = ObjectId(doc_id_hex)
        return object_id

    def unique_objectid(self) -> ObjectId:
        doc_id = self._generate_objectid()
        while list(self.db.col_conn.find({"_id": doc_id})):
            doc_id = self._generate_objectid()
        return doc_id

    @staticmethod
    def _map_timezone(timezone: str) -> float:
        minus_flag = False
        timezone = timezone.lower().replace("gmt", "")
        if timezone[0] == "-":
            minus_flag = True

        timezone = timezone[1:]
        hours, minutes = timezone.split(":")
        hours = int(hours)

        if minutes != "00":
            hours += 0.5
        if minus_flag:
            hours *= -1
        return hours

    # def normalize_upload_timestamp(self, timestamp: str, timezone_id) -> datetime | str:
    #     if timestamp == "<err>":
    #         return "<err>"

    #     mongodb_schema = load_mongodb_schema()
    #     collection_name = mongodb_schema["collections"]["timezone"]["name"]
    #     old_collection = self.db.collection
    #     self.db.collection = collection_name

    #     timezone_value = self.db.col_conn.find_one({"_id": ObjectId(timezone_id)})["value"]  # type: ignore
    #     timezone_hours = self._map_timezone(timezone_value)

    #     upload_time = datetime.strptime(timestamp, DATE_FORMAT) - timedelta(hours=timezone_hours)
    #     self.db.collection = old_collection
    #     return upload_time

    def normalize_media_category(self, media_category_id: ObjectId) -> ObjectId | None:
        trends_categories = {
            "Political": "Political News",
            "Economic": "Economic News",
            "Technology": "Technology News",
            "Military": "Military News",
        }

        old_collection = self.db.collection
        self.db.collection = "category"

        media_category_doc = self.db.col_conn.find_one({"_id": media_category_id})
        if not media_category_doc:
            self.db.collection = old_collection
            return None

        media_category_value = media_category_doc.get("value", "").strip()

        mapped_news_category_value = trends_categories.get(media_category_value)
        if not mapped_news_category_value:
            self.db.collection = old_collection
            return None

        news_category_doc = self.db.col_conn.find_one({"value": mapped_news_category_value})
        self.db.collection = old_collection

        if not news_category_doc:
            return None
        return news_category_doc["_id"]


class TrendSystem(MongoOps):
    def fetch_news_within_time(self, hours: int, confidential_id: ObjectId) -> list[dict]:
        self.db.collection = "news"
        time_threshold = datetime.now(timezone.utc) - timedelta(hours=hours)
        excluded_subcategories = [ObjectId("67a5c248e4518d688b903e61"), ObjectId("67a5c2746bb09737c30c5c0f")]

        query = [
            {
                "$match": {
                    "updated_by.time": {"$gte": time_threshold},
                    "subcategory_id": {"$nin": excluded_subcategories},
                    "category_id": {"$ne": None},
                    "confidential_id": confidential_id,
                    "error_flag": False,
                }
            },
            {"$group": {"_id": "$category_id", "count": {"$sum": 1}, "articles": {"$push": "$$ROOT"}}},
        ]

        result = list(self.db.col_conn.aggregate(query))
        total_articles = sum(article["count"] for article in result)
        print(f"Total number of docs in the past {hours} hours: {total_articles}")
        return result

    def _map_keyword_to_articles(self, articles: list) -> dict[ObjectId, dict]:
        self.db.collection = "keyword"
        keyword_to_articles = {}

        for article in articles:
            keyword_ids = article.get("keyword_ids", [])
            for keyword_id in keyword_ids:
                if keyword_id not in keyword_to_articles:
                    keyword_to_articles[keyword_id] = {}
                keyword_value = self.db.col_conn.find_one({"_id": keyword_id})["value"]  # type: ignore
                keyword_to_articles[keyword_id]["value"] = keyword_value

                if "articles" in keyword_to_articles[keyword_id]:
                    keyword_to_articles[keyword_id]["articles"].append(article["_id"])
                else:
                    keyword_to_articles[keyword_id]["articles"] = [article["_id"]]

        return keyword_to_articles

    def normalize_keyword(self, keyword: str) -> str:
        normalized_keyword = keyword.strip().lower()
        arabic_subs = {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
        for original, replacement in arabic_subs.items():
            normalized_keyword = normalized_keyword.replace(original, replacement)

        normalized_keyword = re.sub(r"\s+", " ", normalized_keyword)
        normalized_keyword = re.sub(r"[^\w\s]", "", normalized_keyword)
        return normalized_keyword

    def _map_normalized_keywords(self, keyword_to_articles: dict) -> dict:
        normalized_map = {}
        for key, value in keyword_to_articles.items():
            normalized_keyword = self.normalize_keyword(value["value"])
            if normalized_keyword not in normalized_map:
                normalized_map[normalized_keyword] = {"keyword_id": [], "value": value["value"], "count": 0, "articles": set()}

            # TODO: I do not think we need 'keyword_id' field to be a list. In fact, I don't even think we need the feed at all,
            # because we don't care about the ID of the field, we only care about its value, which is stored in the 'value' field.
            normalized_map[normalized_keyword]["count"] += len(value["articles"])
            normalized_map[normalized_keyword]["keyword_id"].append(key)
            normalized_map[normalized_keyword]["articles"].update(value["articles"])

        return normalized_map

    def _get_trending_keywords(self, normalized_keywords: dict) -> list:
        percentage = 0.10
        sorted_keywords = list(normalized_keywords.values())
        sorted_keywords.sort(key=lambda item: item["count"], reverse=True)

        trending_keywords = []
        top_count = sorted_keywords[0]["count"]
        if top_count <= 2:
            return []
        threshold = top_count - (top_count * percentage)

        for keyword in sorted_keywords:
            if keyword["count"] >= threshold:
                trending_keywords.append(keyword)

        return trending_keywords

    def fetch_trend_keywords(self, documents: list[dict], category_id: ObjectId) -> list:
        keyword_to_articles = self._map_keyword_to_articles(documents)
        if len(keyword_to_articles) == 0:
            print(f"No keywords were found for category: {category_id}\n")
            return []
        print(f"Found {len(keyword_to_articles)} keywords for category: {category_id}\n")

        normalized_keywords = self._map_normalized_keywords(keyword_to_articles)
        trending_keywords = self._get_trending_keywords(normalized_keywords)
        return trending_keywords

    def update_articles_with_keyword_trends_ids(self, trending_keywords: list):
        self.db.collection = "news"
        for trend in trending_keywords:
            for article_id in trend["article_ids"]:
                self.db.col_conn.update_one({"_id": article_id}, {"$addToSet": {"trend_ids": trend["trend_id"]}})

    def find_existing_trend_by_normalized_value(self, normalized_value: str, category_id: ObjectId) -> dict | None:
        existing_trends = self.db.col_conn.find({"category_id": category_id})
        for trend in existing_trends:
            existing_normalized = self.normalize_keyword(trend.get("value", ""))
            if existing_normalized == normalized_value:
                return trend
        return None

    def create_trend_document(self, value: str, category_id) -> ObjectId:
        self.db.collection = "trend"
        normalized_value = self.normalize_keyword(value)
        existing_trend = self.find_existing_trend_by_normalized_value(normalized_value, category_id)

        if existing_trend:
            if existing_trend.get("is_trending", False):
                print(f"SKIP Trend '{value}' already active.")
                return existing_trend["_id"]

            self.db.col_conn.update_one(
                {"_id": existing_trend["_id"]},
                {
                    "$set": {"is_trending": True},
                    "$push": {"time": {"start_date": datetime.now(timezone.utc), "end_date": ""}},
                },
            )
            print(f"Reactivated trend '{value}' with new start date.")
            return existing_trend["_id"]

        trend_doc = {
            "value": value,
            "description": "",
            "category_id": category_id,
            "is_trending": True,
            "related_keywords": [],
            "user_id": ObjectId("67d2bd100993d995a0bd9e24"),
            "time": [{"start_date": datetime.now(timezone.utc), "end_date": ""}],
            "frequency": 0,
        }

        result = self.db.col_conn.insert_one(trend_doc)
        print(f"Created new trend '{value}'")
        return result.inserted_id

    def get_active_trends(self, query: dict) -> list:
        return list(self.db.col_conn.find(query))

    def deactivate_trend(self, trend_id: ObjectId, updated_time: list):
        self.db.col_conn.update_one({"_id": trend_id}, {"$set": {"is_trending": False, "time": updated_time}})

    def skip_deactivation(self, trend: dict, normalized_trending: set[str]) -> bool:
        trend_value = trend["value"]
        normalized_trend = self.normalize_keyword(trend_value)
        return normalized_trend in normalized_trending

    def generate_updated_time(self, trend: dict) -> list:
        for entry in reversed(trend.get("time", [])):
            if entry.get("end_date", "") == "":
                entry["end_date"] = datetime.now(timezone.utc)
                return [entry]
        return []

    def deactivate_current_trend(self, category_id: ObjectId, trending_keywords: list):
        self.db.collection = "trend"

        normalized_trending = {self.normalize_keyword(keyword["value"]) for keyword in trending_keywords}
        active_trends = self.db.col_conn.find({"is_trending": True, "category_id": category_id})
        for trend in active_trends:
            if self.skip_deactivation(trend, normalized_trending):
                print(f"SKIP Still trending: {trend['value']}")
                continue

            updated_time = self.generate_updated_time(trend)  ### What's this?
            if updated_time:
                self.deactivate_trend(trend["_id"], updated_time)

    def check_existing_trend(self, keyword_ids: list[ObjectId], category_id: ObjectId) -> list[ObjectId]:
        old_collection = self.db.collection
        self.db.collection = "keyword"
        keywords = self.db.col_conn.find({"_id": {"$in": keyword_ids}})
        keywords = [keyword["value"] for keyword in keywords]
        normalized_keywords = set([self.normalize_keyword(keyword) for keyword in keywords])

        self.db.collection = "trend"
        active_trends = list(self.db.col_conn.find({"is_trending": True, "category_id": category_id}))

        matched_trend_ids = []
        for trend_doc in active_trends:
            trend_value = trend_doc.get("value", "")
            normalized_trend = self.normalize_keyword(trend_value)
            if normalized_trend in normalized_keywords:
                matched_trend_ids.append(trend_doc["_id"])

        self.db.collection = old_collection
        return matched_trend_ids


# TODO: This class needs refactoring.
class GenericMongoOps:
    def __init__(self, db: MongoDB):
        self.db = db

    def convert_null_to_important(self):
        self.db.collection = "files"
        documents = self.db.col_conn.find(
            {"path": {"$regex": "/ITC Databank/Media & News/News/Top Important News/Arabic/"}, "document_type": "file"}
        )
        files_ids = [document["_id"] for document in documents]

        self.db.collection = "news"
        result = self.db.col_conn.update_many(
            {"files_ids.text": {"$in": files_ids}}, {"$set": {"subcriteria_ids": [ObjectId("67a5f68bb5fec46341dfdfca")]}}
        )

        print(result.modified_count)

    def convert_null_to_dynamic(self):
        self.db.collection = "news"
        documents = self.db.col_conn.find({"subcriteria_ids": [None]})
        documents = [document["files_ids"]["text"] for document in documents]

        self.db.collection = "files"
        documents = self.db.col_conn.find({"_id": {"$in": documents}})
        subs_dict = {}
        for document in documents:
            subs_dict[document["_id"]] = document["path"].split("/")[4]

        self.db.collection = "subcriteria"
        new_subs_dict = {}
        for _id, subcriteria in subs_dict.items():
            subcriteria_id = self.db.col_conn.find_one({"value": subcriteria})["_id"]
            new_subs_dict[_id] = subcriteria_id

        self.db.collection = "news"
        modified_count = 0
        for _id, subcriteria in subs_dict.items():
            result = self.db.col_conn.update_one({"files_ids.text": _id}, {"$set": {"subcriteria_ids": [subcriteria]}})
            modified_count += result.modified_count

        print(f"Modified {modified_count} documents!")

    def count_null_subcriteria(self):
        self.db.collection = "news"
        documents = self.db.col_conn.find({"subcriteria_ids": [None]})

        counter = 0
        for _ in documents:
            counter += 1
        print(f"Number of null subcriterias: {counter}")

    def count_unmatched_subcriterias(self):
        self.db.collection = "news"
        documents = self.db.col_conn.find()
        news_dict = {}
        for document in documents:
            news_dict[document["files_ids"]["text"]] = document["subcriteria_ids"][0]

        self.db.collection = "files"

        documents = self.db.col_conn.find({"document_type": "file"})
        files_dict = {}
        for document in documents:
            files_dict[document["_id"]] = document["path"].split("/")[4]

        self.db.collection = "subcriteria"

        new_subs_dict = {}
        for _id, subcriteria in files_dict.items():
            subcriteria_id = self.db.col_conn.find_one({"value": subcriteria})["_id"]
            new_subs_dict[_id] = subcriteria_id

        self.db.collection = "news"

        counter = 0
        for _id, subcriteria in new_subs_dict.items():
            if news_dict[_id] != subcriteria:
                counter += 1

        print(f"Unmatched subcriterias: {counter}")

    def delete_null_subcriteria(self):
        self.db.collection = "news"
        documents = self.db.col_conn.find({"subcriteria_ids": [None]})

        counter = 0
        for document in documents:
            news_id = document["_id"]
            file_id = document["files_ids"]["text"]
            funcs_id = document["functions_id"]

            self.db.col_conn.delete_one({"_id": news_id})

            self.db.collection = "files"
            self.db.col_conn.delete_one({"_id": file_id})

            self.db.collection = "functionalities"
            self.db.col_conn.delete_one({"_id": funcs_id})

            counter += 1

        print(f"Deleted {counter} documents")

    def count_unused_keywords(self):
        self.db.collection = "news"
        all_keywords = []

        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "social_media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "keyword"
        keywords = self.db.col_conn.find({}, projection=["_id"])
        keywords = {keyword["_id"]: "" for keyword in keywords}

        not_used = [keyword for keyword in all_keywords if keyword not in keywords and keyword != "<err>"]
        not_used = set(not_used)
        print(f"Unused keywords: {len(not_used)}")

    def delete_unused_keywords(self):
        self.db.collection = "news"
        all_keywords = []
        keywords_to_delete = []

        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        self.db.collection = "social_media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_keywords += document["keyword_ids"]

        all_keywords = {keyword: "" for keyword in all_keywords}
        self.db.collection = "keyword"
        documents = self.db.col_conn.find()
        for document in documents:
            if not isinstance(document["value"], str) or document["_id"] not in all_keywords:
                keywords_to_delete.append(document["_id"])

        result = self.db.col_conn.delete_many({"_id": {"$in": keywords_to_delete}})
        print(f"Deleted {result.deleted_count} keywords")

    def count_unused_funcs(self):
        self.db.collection = "news"
        all_funcs = []
        funcs_to_delete = []

        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "social_media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        all_funcs = {func: "" for func in all_funcs}
        self.db.collection = "functionalities"
        documents = self.db.col_conn.find()
        for document in documents:
            if document["_id"] not in all_funcs:
                funcs_to_delete.append(document["_id"])

        print(f"Ununsed funcs: {len(funcs_to_delete)}")

    def delete_unused_funcs(self):
        self.db.collection = "news"
        all_funcs = []
        funcs_to_delete = []

        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        self.db.collection = "social_media"
        documents = self.db.col_conn.find()
        for document in documents:
            all_funcs.append(document["functions_id"])

        all_funcs = {func: "" for func in all_funcs}
        self.db.collection = "functionalities"
        documents = self.db.col_conn.find()
        for document in documents:
            if document["_id"] not in all_funcs:
                funcs_to_delete.append(document["_id"])

        result = self.db.col_conn.delete_many({"_id": {"$in": funcs_to_delete}})
        print(f"Deleted {result.deleted_count} funcs")

    def count_unused_files(self):
        self.db.collection = "news"
        all_files = []
        files_to_delete = []

        documents = self.db.col_conn.find()
        for document in documents:
            ids = [_id for _id in document["files_ids"].values()]
            all_files += ids

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            ids = [_id for _id in document["files_ids"].values()]
            all_files += ids

        all_files = {file: "" for file in all_files}
        self.db.collection = "files"
        documents = self.db.col_conn.find()
        for document in documents:
            if document["_id"] not in all_files:
                files_to_delete.append(document["_id"])

        print(f"Unused files: {len(files_to_delete)}")

    def delete_unused_files(self):
        self.db.collection = "news"
        all_files = []
        files_to_delete = []

        documents = self.db.col_conn.find()
        for document in documents:
            ids = [_id for _id in document["files_ids"].values()]
            all_files += ids

        self.db.collection = "caricature"
        documents = self.db.col_conn.find()
        for document in documents:
            ids = [_id for _id in document["files_ids"].values()]
            all_files += ids

        all_files = {file: "" for file in all_files}
        self.db.collection = "files"
        documents = self.db.col_conn.find()
        for document in documents:
            if document["_id"] not in all_files:
                files_to_delete.append(document["_id"])

        result = self.db.col_conn.delete_many({"document_type": "file", "_id": {"$in": files_to_delete}})
        print(f"Deleted {result.deleted_count} files")

    def count_duplicated_docs(self, collection: str):
        self.db.collection = collection
        media_urls = {}
        duplicated_docs = []

        docs = self.db.col_conn.find(projection=["article_url", "url", "post_url"])
        for doc in docs:
            if collection == "media":
                url = doc["url"]["post"]
            elif collection in ["news", "caricature"]:
                url = doc["article_url"]
            elif collection == "social_media":
                url = doc["post_url"]
            else:
                raise ValueError("<Error: invalid collection value>")

            if url in media_urls:
                duplicated_docs.append(doc["_id"])
            else:
                media_urls[url] = 0

        print(f"Total duplicates: {len(duplicated_docs)}")

    def delete_objectid_keywords(self):
        collections = ["news", "media", "caricature", "social_media"]

        self.db.collection = "keyword"

        keyword_errors = []
        docs = self.db.col_conn.find()
        for doc in docs:
            if not isinstance(doc["value"], str) or doc["value"] in ["", "<err>"]:
                keyword_errors.append(doc["_id"])

        for collection in collections:
            counter = 0
            self.db.collection = collection

            docs = self.db.col_conn.find({"keyword_ids": {"$in": keyword_errors}})
            for doc in docs:
                doc_keywords = [keyword for keyword in doc["keyword_ids"] if keyword not in keyword_errors]
                if len(doc_keywords) != len(doc["keyword_ids"]):
                    self.db.col_conn.update_one({"_id": doc["_id"]}, {"$set": {"keyword_ids": doc_keywords}})
                    counter += 1

            print(f"Modified {counter} records in collection '{collection}'")

        self.db.collection = "keyword"
        self.db.col_conn.delete_many({"_id": {"$in": keyword_errors}})
        print(f"Deleted {len(keyword_errors)} records in collection 'keyword'")

    def delete_empty_channels(self):
        self.db.collection = "channel"
        collections = ["media", "social_media"]
        empty_channels = {}

        docs = self.db.col_conn.find()
        for doc in docs:
            empty_channel = True

            for collection in collections:
                self.db.collection = collection

                documents = list(self.db.col_conn.find({"channel_id": doc["_id"], "error_flag": False, "media_nature": None}))
                if len(documents):
                    empty_channel = False
                    break

            if empty_channel:
                empty_channels[doc["_id"]] = doc["value"]

        print(f"Empty channels:\n{list(empty_channels.values())}\n\n")

        user_input = input(f"There are {len(empty_channels)} empty channels!\nDo you want to delete them? (Y/N)\n")
        if user_input.strip().lower() != "y":
            raise Exception("Process aborted.")

        self.db.collection = "channel"
        result = self.db.col_conn.delete_many({"_id": {"$in": list(empty_channels.keys())}})
        print(f"Deleted {result.deleted_count} channels!")

    def fetch_unassigned_channels(self):
        collections = ["media", "social_media"]

        possible_channels = []
        for collection in collections:
            self.db.collection = collection

            docs = self.db.col_conn.find({"error_flag": False, "media_nature": None}, projection=["_id", "channel_id"])
            for doc in docs:
                possible_channels.append(doc["channel_id"])

        self.db.collection = "channel"

        unassigned_channels = []
        possible_channels = set(possible_channels)
        for possible_channel in possible_channels:
            if not self.db.col_conn.find_one({"_id": possible_channel}):
                unassigned_channels.append(possible_channel)

        print(f"Unassigned channels:\n{unassigned_channels}")

    def fix_updated_time(self):
        collections_to_update = ["news", "media", "caricature", "social_media"]

        for collection_name in collections_to_update:
            counter = 0
            self.db.collection = collection_name

            documents = self.db.col_conn.find()
            for document in documents:
                publish_date = document["publish_date"]
                if publish_date == "<err>":
                    continue

                formatted_time = MongoOps(db).form_upload_time(publish_date, document["timezone_id"])
                self.db.col_conn.update_one({"_id": document["_id"]}, {"$set": {"updated_by.time": formatted_time}})
                counter += 1

            print(f"Updated {counter} documents in '{collection_name}' collection")

    def fix_added_time(self):
        collections_to_update = ["news", "media", "caricature", "social_media"]

        for collection_name in collections_to_update:
            counter = 0
            self.db.collection = collection_name

            documents = self.db.col_conn.find()
            for document in documents:
                time_now = document["created_by"]["time"]
                time_now += timedelta(hours=3)
                self.db.col_conn.update_one({"_id": document["_id"]}, {"$set": {"created_by.time": time_now}})
                counter += 1

            print(f"Updated {counter} documents in '{collection_name}' collection")

    def delete_empty_fields_in_functionalities(self):
        self.db.collection = "functionalities"

        docs = self.db.col_conn.find()
        for doc in docs:
            fields_to_unset = {key: "" for key, value in doc.items() if value == ""}
            if fields_to_unset:
                self.db.col_conn.update_one({"_id": doc["_id"]}, {"$unset": fields_to_unset})

        print("Done cleaning all empty fields from 'functionalities' collection.")


class NormalizeKeywords(GenericMongoOps):
    def get_duplicates(self) -> dict[ObjectId, ObjectId]:
        keywords = {}
        duplicated = {}

        docs = self.db.col_conn.find()
        for doc in docs:
            keyword = doc["value"].lower().strip()
            keyword_id = doc["_id"]

            if keyword in keywords:
                duplicated[keyword_id] = keywords[keyword]
            else:
                keywords[keyword] = keyword_id

        return duplicated

    def find_matching_docs(self, keyword_id: ObjectId) -> list[ObjectId]:
        matching_docs = self.db.col_conn.find({"keyword_ids": keyword_id}, projection=["_id"])
        matching_docs = [doc["_id"] for doc in matching_docs]
        return matching_docs

    def switch_keywords(self, duplicates: dict[ObjectId, ObjectId]):
        collections = ["news", "caricature", "media", "social_media"]

        for collection in collections:
            counter = 0
            self.db.collection = collection

            for duplicated_kw, new_kw in duplicates.items():
                matching_docs = self.find_matching_docs(duplicated_kw)

                result = self.db.col_conn.update_many({"_id": {"$in": matching_docs}}, {"$pull": {"keyword_ids": duplicated_kw}})
                self.db.col_conn.update_many({"_id": {"$in": matching_docs}}, {"$push": {"keyword_ids": new_kw}})
                counter += result.modified_count

            print(f"Modified keywords in {counter} documents for '{collection}' collection")

    def delete_duplicated_keywords(self, duplicates: list):
        self.db.collection = "keyword"
        result = self.db.col_conn.delete_many({"_id": {"$in": duplicates}})
        print(f"Deleted {result.deleted_count} keywords from 'keyword' collection")

    def run(self):
        duplicates = self.get_duplicates()
        self.switch_keywords(duplicates)
        self.delete_duplicated_keywords(list(duplicates.keys()))


class ReportsSaver(MongoDB):
    def __init__(self):
        self.db = MongoDB()
        self.db.connect()

    def insert_report(
        self,
        language: str,
        report_type: str,
        report_data: dict,
        period_hours: int = None,
        start_time: datetime = None,
    ) -> ObjectId:
        now = datetime.now(timezone.utc)
        start_time = start_time or (now - timedelta(hours=period_hours))

        functions_id = self._insert_functionalities(report_type, report_data)

        report_doc = {
            "title": self.get_title(language, report_type),
            "criteria": self.get_id("criteria", "Reports"),
            "subcriteria": self.get_id("subcriteria", report_type),
            "language_id": self.get_id("language", language),
            "functions_id": functions_id,
            "time": {
                "start_date": now - timedelta(hours=period_hours),
                "end_date": now,
                "created_date": now,
            },
        }

        self.db.collection = "report"
        return self.db.col_conn.insert_one(report_doc).inserted_id

    def _insert_functionalities(self, report_type: str, data: dict | list) -> ObjectId:
        self.db.collection = "functionalities"

        if report_type == "Search Export Reports":
            return self.db.col_conn.insert_one({k: v for k, v in data.items() if k in {"summary", "conclusion"}}).inserted_id

        if report_type == "Key Subjects Reports":
            return self.db.col_conn.insert_one(
                {k: v for k, v in data.items() if k in {"subject", "prediction", "recommendation"}}
            ).inserted_id

        elif report_type == "Monitoring Evaluation Report":
            return self.db.col_conn.insert_one({k: v for k, v in data.items() if k == "summary"}).inserted_id

        elif report_type == "Daily Top Reports":
            return self.db.col_conn.insert_one({"top_important_titles": data}).inserted_id

        elif report_type == "Daily Estimation":
            doc = {}
            for cat in ["political", "economic", "military", "technology"]:
                paragraph = data.get(cat, "").strip()
                if paragraph:
                    doc[cat] = {"content": paragraph}
            return self.db.col_conn.insert_one(doc).inserted_id

        else:
            doc = {}
            for category in ["political", "economic", "military", "technology"]:
                category_data = data.get(category, {})
                if isinstance(category_data, dict):
                    summary = category_data.get("summary", "").strip()
                    bullets = category_data.get("bullets", "").strip()
                    prediction = category_data.get("prediction", "").strip()
                    recommendation = category_data.get("recommendation", "").strip()
                    if summary or bullets or prediction or recommendation:
                        doc[category] = {
                            "bullets": bullets,
                            "summary": summary,
                            "prediction": prediction,
                            "recommendation": recommendation,
                        }

            return self.db.col_conn.insert_one(doc).inserted_id

    def get_id(self, collection: str, value: str) -> ObjectId:
        self.db.collection = collection
        result = self.db.col_conn.find_one({"value": value})
        return result["_id"]

    def get_title(self, language: str, report_type: str) -> str:
        if language == "English":
            if report_type == "Search Export Reports":
                return "Search Export Report"
            elif report_type == "Key Subjects Reports":
                return "Key Subjects Report"
            elif report_type == "Monitoring Evaluation Report":
                return "Monitoring Evaluation Report"
            elif report_type == "Weekly Report":
                return "Weekly Brief Report"
            elif report_type == "Daily Report":
                return "Daily Brief Report"
            elif report_type == "Daily Estimation":
                return "Daily Estimation Report"
            elif report_type == "Daily Top Reports":
                return "Daily Top Report"
            else:
                return "Unknown Report"
        elif language == "Arabic":
            if report_type == "Search Export Reports":
                return "تقرير تصدير البحث"
            elif report_type == "Key Subjects Reports":
                return "تقرير الموضوعات الرئيسية"
            elif report_type == "Monitoring Evaluation Report":
                return "تقرير تقييم الرصد"
            elif report_type == "Weekly Report":
                return "الموجز الأسبوعي لأبرز الأخبار"
            elif report_type == "Daily Report":
                return "الموجز اليومي لأبرز الأخبار"
            elif report_type == "Daily Estimation":
                return "تقدير يومي"
            elif report_type == "Daily Top Reports":
                return "أهم الأخبار اليومية"
            else:
                return "تقرير غير معروف"


class ChannelCol(MongoDB):
    COLLECTION_NAME = "channel"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
        collection: Optional[str] = None,
    ):
        self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)

    def delete_channel(self, channel_id: str):
        channel = self.col_conn.find_one({"_id": ObjectId(channel_id)})
        if not channel:
            raise ValueError(f"<Error: channel with ID {channel_id} does not exist>")

        self.col_conn.delete_one({"_id": ObjectId(channel_id)})
        self.col_conn.update_many(
            {
                "language_id": channel["language_id"],
                "subcriteria_ids": channel["subcriteria_ids"][0],
                "order": {"$gt": channel["order"]},
            },
            {"$inc": {"order": -1}},
        )

        print(f"Deleted channel ID: {channel_id}")

    def _validate_channel(self, doc: dict | None):
        required_fields = ["subcriteria_ids", "language_id", "category_ids", "channel_type_id", "value"]
        if doc is None:
            raise ValueError("<Error: channel ID provided does not exist in 'channel' collection>")

        for field in required_fields:
            if field not in doc:
                raise ValueError(f"<Error: missing required field: '{field}'>")

        if not isinstance(doc["subcriteria_ids"], list) or not doc["subcriteria_ids"]:
            raise ValueError("<Error: 'subcriteria_ids' field must be a non-empty list>")
        if not isinstance(doc["category_ids"], list) or not doc["category_ids"]:
            raise ValueError("<Error: 'category_ids' must be a non-empty list>")

    def _get_group_docs(self, language_id, subcriteria_id):
        return list(self.col_conn.find({"language_id": language_id, "subcriteria_ids": subcriteria_id, "order": {"$ne": -1}}))

    def get_importance_mapping(self) -> dict:
        self.collection = "language"
        languages = self.col_conn.find({})
        language_map = {doc["value"]: doc["_id"] for doc in sorted(languages, key=lambda x: x["value"])}

        self.collection = "subcriteria"
        subcriteria = self.col_conn.find({})
        subcriteria_map = {doc["value"]: doc["_id"] for doc in sorted(subcriteria, key=lambda x: x["value"])}

        self.collection = "category"
        category_order = ["Political", "Security", "Economy", "Investment", "Technology & AI", "Social", "Health"]
        categories = self.col_conn.find({})
        category_map = {doc["value"]: doc["_id"] for doc in categories}
        category_importance = [category_map[name] for name in category_order if name in category_map]

        self.collection = "channel_type"
        channel_types = self.col_conn.find({})
        channel_type_map = {doc["value"]: doc["_id"] for doc in channel_types}
        channel_type_importance = [channel_type_map[name] for name in ["Organization", "Person"] if name in channel_type_map]

        self.collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        return {
            "language_map": language_map,
            "subcriteria_map": subcriteria_map,
            "category_importance": category_importance,
            "channel_type_importance": channel_type_importance,
        }

    def _channel_sort_key(self, doc: dict) -> tuple[int, int, str]:
        importance_mapping = self.get_importance_mapping()
        category_id = doc.get("category_ids", [None])[0]
        channel_type_id = doc["channel_type_id"]
        value = doc["value"].lower()

        cat_index = (
            importance_mapping["category_importance"].index(category_id)
            if category_id in importance_mapping["category_importance"]
            else len(importance_mapping["category_importance"])
        )
        type_index = (
            importance_mapping["channel_type_importance"].index(channel_type_id)
            if channel_type_id in importance_mapping["channel_type_importance"]
            else len(importance_mapping["channel_type_importance"])
        )

        return (cat_index, type_index, value)

    def _update_orders(self, sorted_docs):
        for index, doc in enumerate(sorted_docs):
            self.col_conn.update_one({"_id": doc["_id"]}, {"$set": {"order": index + 1}})

    def add_channel(self, channel_id: str | ObjectId):
        channel_doc = self.col_conn.find_one({"_id": channel_id})
        self._validate_channel(channel_doc)

        language = channel_doc["language_id"]  # type: ignore
        subcriteria = channel_doc["subcriteria_ids"][0]  # type: ignore

        group_docs = self._get_group_docs(language, subcriteria)
        group_docs.append(channel_doc)

        sorted_docs = sorted(group_docs, key=self._channel_sort_key)
        self._update_orders(sorted_docs)

        self.col_conn.update_one({"_id": channel_id}, {"$set": {"active": True}})
        print(f"Channel '{channel_id}' has been ordered and activated!")

    def auto_order_new_channels(self):
        pending = list(self.col_conn.find({"order": -1, "active": False}))
        print(f"[Auto-Order] Found {len(pending)} new channels to process.")

        for channel in pending:
            channel_id = channel["_id"]
            try:
                self.add_channel(channel_id)
            except Exception as e:
                print(f"[Auto-Order] Failed to process channel {channel_id}\nError:\n{e}\n\n")


class NewsCol(MongoDB):
    COLLECTION_NAME = "news"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
    ):
        collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)
        self._doc_id: ObjectId | None = None

    @property
    def doc_id(self) -> ObjectId | None:
        return self._doc_id

    @doc_id.setter
    def doc_id(self, value: ObjectId):
        self._doc_id = value

    def _fetch_user_id(self, user_name: str) -> ObjectId:
        old_collection = self.collection
        self.collection = "users"

        user_doc = self.col_conn.find_one({"username": user_name})
        self.collection = old_collection

        if not user_doc:
            raise ValueError(f"User '{user_name}' not found in the 'users' collection.")

        return user_doc["_id"]

    def _fetch_id_from_value(self, value, col_name: str) -> ObjectId | None:
        old_collection = self.collection
        self.collection = col_name

        document = self.col_conn.find_one({"value": value})
        self.collection = old_collection
        if not document:
            return None
        return document["_id"]

    def _fetch_keyword_id(self, value: str, user_id: ObjectId, timestamp: datetime) -> ObjectId | str:
        value = value.lower().strip()
        if value == STR_ERR_VAL:
            return STR_ERR_VAL

        collection_name = "keyword"
        schema = self.mongodb_schema["collections"][collection_name]["schema"]
        old_collection = self.collection
        self.collection = collection_name

        document = self.col_conn.find_one({"value": value})
        if document:
            self.collection = old_collection
            return document["_id"]

        schema["_id"] = MongoOps(self).unique_objectid()
        schema["value"] = value
        schema["created_by"]["user_id"] = user_id
        schema["created_by"]["time"] = timestamp
        schema["updated_by"]["user_id"] = user_id
        schema["updated_by"]["time"] = timestamp

        result = self.col_conn.insert_one(schema)
        self.collection = old_collection
        return result.inserted_id

    def _validate_string(self, key: str, value, user_id: ObjectId, timestamp: datetime):
        id_to_objectid = ["timezone_id", "status_id", "trending_ids", "confidential_id", "user_id"]
        str_to_objectid = {
            "criteria_id": "criteria",
            "subcriteria_ids": "subcriteria",
            "countries_ids": "country",
            "category_id": "category",
            "subcategory_id": "subcategory",
            "language_id": "language",
        }

        if key in id_to_objectid:
            return ObjectId(value)
        if key in str_to_objectid:
            col_name = str_to_objectid[key]
            return self._fetch_id_from_value(value, col_name)
        if key == "keyword_ids":
            return self._fetch_keyword_id(value, user_id, timestamp)
        return value

    def validate_value_dtype(self, key: str, value, user_id: ObjectId, timestamp: datetime):
        if isinstance(value, str):
            value = self._validate_string(key, value, user_id, timestamp)
        elif isinstance(value, list):
            for index, val in enumerate(value):
                value[index] = self._validate_string(key, val, user_id, timestamp)
        return value

    @staticmethod
    def map_val(key: str, val):
        if key == "files_ids":
            val = {"text": val}
        elif key == "source_info":
            val = {"url": val[0], "name": val[1], "icon": val[2]}
        return key, val

    def insert_document(self, user_name: str, timestamp: datetime, **kwargs):
        document = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["schema"]
        user_id = self._fetch_user_id(user_name)

        for key, value in kwargs.items():
            validated_value = self.validate_value_dtype(key, value, user_id, timestamp)
            key, validated_value = self.map_val(key, validated_value)
            if key not in document:
                raise KeyError(f"<Error: field '{key}' does not exist in collection fields>\nPossible fields: {list(document.keys())}")
            document[key] = validated_value

        document["_id"] = MongoOps(self).unique_objectid()
        document["created_by"]["user_id"] = ObjectId(user_id)
        document["created_by"]["time"] = timestamp
        document["updated_by"]["user_id"] = ObjectId(user_id)
        document["updated_by"]["time"] = MongoOps(self).normalize_upload_timestamp(kwargs["publish_date"], kwargs["timezone_id"])

        document["trend_ids"] = TrendSystem(self).check_existing_trend(document["keyword_ids"], document["category_id"])
        self.col_conn.insert_one(document)


class FilesCol(MongoDB):
    COLLECTION_NAME = "files"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
    ):
        collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)
        self._file_id: ObjectId | None = None

    @property
    def file_id(self) -> ObjectId | None:
        return self._file_id

    @file_id.setter
    def file_id(self, value: ObjectId):
        self._file_id = value

    @staticmethod
    def _remove_forbidden_chars(string: str) -> str:
        string = re.sub(r'[\\/:*?"<>|]', "", string)
        return string

    @staticmethod
    def _create_uuid() -> str:
        uid = "~" + str(uuid4()).split("-")[0]
        return uid

    @staticmethod
    def _safe_open_file(path: str, mode: str = "r", encoding: str = "utf-8") -> Tuple[str, Any]:
        chars_to_subtract = 3
        loop_limit = 0

        folder_path = os.path.dirname(path)
        file_path, file_extension = os.path.splitext(os.path.basename(path))

        file_name = file_path.split("~")[0]
        uuid_prefix = file_path.split("~")[1]

        while loop_limit < 100:
            full_path = f"{folder_path}/{file_name}~{uuid_prefix}{file_extension}"
            try:
                with open(full_path, "w", encoding=encoding) as f:
                    pass
                break
            except OSError:
                file_name = file_name[:-chars_to_subtract]
                loop_limit += 1

        if mode not in ["rb", "wb"]:
            io_obj = open(full_path, mode, encoding=encoding)  # type: ignore
        else:
            io_obj = open(full_path, mode)  # type: ignore
        return full_path, io_obj  # type: ignore

    def _create_file_on_storage(self, file_path: str, content: str, title: str, article_url: str) -> Tuple[int, str]:
        directory = os.path.dirname(file_path)
        os.makedirs(directory, exist_ok=True)

        file_path, io = self._safe_open_file(file_path, "w", encoding="utf-8-sig")
        io.write(f"{title}\n\n")
        io.write(f"{content}\n\n")
        io.write(f"Source: {article_url}")
        io.close()
        return os.path.getsize(file_path), file_path

    def download_and_store_image(self, file_path: str, image_url: str) -> Tuple[int, str]:
        response = requests.get(image_url)

        file_path, io = self._safe_open_file(file_path, "wb")
        io.write(response.content)
        io.close()
        return os.path.getsize(file_path), file_path

    def _map_parent_id(self, path: str) -> ObjectId:
        document = self.col_conn.find_one({"path": path, "document_type": "folder"})
        return document["_id"]

    def store_in_databank(self, file_path: str, path_array: list, temp_location: str):
        with open(file_path, "rb") as f:
            file_content = f.read()
        file_obj = io.BytesIO(file_content)

        os.makedirs(os.path.dirname(temp_location), exist_ok=True)
        shutil.move(file_path, temp_location)

        files = {"file": (os.path.basename(file_path), file_obj)}
        data = {"folderNames": json.dumps(path_array)}

        response = requests.post(DATABANK_API, data=data, files=files)
        if response.ok:
            os.remove(temp_location)

    def insert_document(
        self,
        title: str,
        language: str,
        criteria: str,
        subcriterias: list,
        category: str,
        subcategory: str,
        content: str,
        article_url: str,
        scraper_type: str,
        images_urls: Optional[list] = None,
    ):
        document = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["schema"]

        name = self._remove_forbidden_chars(title)
        name += self._create_uuid()

        is_caricature = scraper_type == SourceTypes.CARICATURE.value
        extension = "jpg" if is_caricature else "txt"
        mimetype = "image/jpeg" if is_caricature else "text/plain"

        path_array = [*STORAGE_BASE_PATH.split("/"), criteria, subcriterias[0], language, category, subcategory]
        path_array = [element for element in path_array if element is not None]

        storage_folder_path = f"/{STORAGE_BASE_PATH}/{criteria}/{subcriterias[0]}/{language}/{category}/{subcategory}"
        storage_folder_path = storage_folder_path.replace("/None", "")

        storage_path_string = f"{storage_folder_path}/{name}.{extension}"
        storage_file_path = f"//{STORAGE_IP}{storage_path_string}"

        # if is_caricature and not images_urls:
        #     self.file_id = None
        #     return
        # if is_caricature and images_urls:
        #     image_url = images_urls[0]
        #     file_size, file_path = self.download_and_store_image(storage_file_path, image_url)
        # else:
        #     file_size, file_path = self._create_file_on_storage(storage_file_path, content, title, article_url)

        # temp_file_path = file_path.replace(f"//{STORAGE_IP}/{STORAGE_BASE_PATH}", STORAGE_TEMP_PATH)

        document["_id"] = MongoOps(self).unique_objectid()
        document["parent_id"] = self._map_parent_id(storage_folder_path)
        document["name"] = name
        # document["size"] = file_size
        document["size"] = 0
        document["mimetype"] = mimetype
        document["document_type"] = "file"
        document["extension"] = extension
        document["path"] = storage_path_string

        result = self.col_conn.insert_one(document)
        self.file_id = result.inserted_id
        # self.store_in_databank(file_path, path_array, temp_file_path)


class FunctionsCol(MongoDB):
    COLLECTION_NAME = "media_functionalities"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
    ):
        collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)
        self._functions_id: ObjectId | None = None

    @property
    def functions_id(self) -> ObjectId | None:
        return self._functions_id

    @functions_id.setter
    def functions_id(self, value: ObjectId):
        self._functions_id = value

    def insert_document(self, content: str, scraper_type: str):
        if scraper_type == SourceTypes.NEWS.value:
            document_key = "content"
            collection_name = "news_functionalities"
        elif scraper_type == SourceTypes.MEDIA.value:
            document_key = "transcript"
            collection_name = "media_functionalities"
        elif scraper_type == SourceTypes.CARICATURE.value:
            document_key = "analysis"
            collection_name = "caricature_functionalities"
        elif scraper_type == SourceTypes.SOCIAL_MEDIA.value:
            document_key = "analysis"
            collection_name = "social_media_functionalities"
        else:
            raise ValueError(
                f"<Error: invalid value for parameter 'scraper_type'>\nPossible values: {[_type.value for _type in SourceTypes]}"
            )

        document = self.mongodb_schema["collections"][collection_name]["schema"]
        document["_id"] = MongoOps(self).unique_objectid()
        if content:
            document[document_key] = content

        result = self.col_conn.insert_one(document)
        self.functions_id = result.inserted_id


class MediaCol(NewsCol):
    COLLECTION_NAME = "media"

    def _validate_string(self, key: str, value, user_id: ObjectId, timestamp: str):
        id_to_objectid = ["status_id", "trending_ids", "confidential_id", "user_id", "channel_id", "timezone_id"]
        str_to_objectid = {
            "criteria_id": "criteria",
            "subcriteria_id": "subcriteria",
            "countries_ids": "country",
            "category_id": "category",
            "subcategory_id": "subcategory",
            "language_id": "language",
        }

        if key in id_to_objectid:
            return ObjectId(value)
        if key in str_to_objectid:
            col_name = str_to_objectid[key]
            return self._fetch_id_from_value(value, col_name)
        if key == "keyword_ids":
            return self._fetch_keyword_id(value, user_id, timestamp)
        return value

    def insert_document(self, user_name: str, timestamp, transcript: str, **kwargs):  # type: ignore
        document = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["schema"]
        user_id = self._fetch_user_id(user_name)

        for key, value in kwargs.items():
            validated_value = self.validate_value_dtype(key, value, user_id, timestamp)
            if key not in document and key != "media_nature":
                raise KeyError(f"<Error: field '{key}' does not exist in collection fields>\nPossible fields: {list(document.keys())}")
            document[key] = validated_value

        document["_id"] = MongoOps(self).unique_objectid()
        document["created_by"]["user_id"] = ObjectId(user_id)
        document["created_by"]["time"] = timestamp
        document["updated_by"]["user_id"] = ObjectId(user_id)
        document["updated_by"]["time"] = MongoOps(self).normalize_upload_timestamp(kwargs["publish_date"], kwargs["timezone_id"])
        document["has_transcript"] = True if transcript else False

        mapped_category_id = MongoOps(self).normalize_media_category(document.get("category_id", ""))
        if mapped_category_id:
            document["trend_ids"] = TrendSystem(self).check_existing_trend(document["keyword_ids"], mapped_category_id)
        else:
            document["trend_ids"] = []

        self.col_conn.insert_one(document)
        self.doc_id = document["_id"]


class SocialMediaCol(MediaCol):
    COLLECTION_NAME = "social_media"

    def insert_document(self, user_name: str, timestamp, **kwargs):  # type: ignore
        document = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["schema"]
        user_id = self._fetch_user_id(user_name)

        for key, value in kwargs.items():
            validated_value = self.validate_value_dtype(key, value, user_id, timestamp)
            if key not in document and key != "media_nature":
                raise KeyError(f"<Error: field '{key}' does not exist in collection fields>\nPossible fields: {list(document.keys())}")
            document[key] = validated_value

        document["_id"] = MongoOps(self).unique_objectid()
        document["created_by"]["user_id"] = ObjectId(user_id)
        document["created_by"]["time"] = timestamp
        document["updated_by"]["user_id"] = ObjectId(user_id)
        document["updated_by"]["time"] = datetime.strptime(kwargs["publish_date"], DATE_FORMAT)

        mapped_category_id = MongoOps(self).normalize_media_category(document.get("category_id", ""))
        if mapped_category_id:
            document["trend_ids"] = TrendSystem(self).check_existing_trend(document["keyword_ids"], mapped_category_id)
        else:
            document["trend_ids"] = []

        self.col_conn.insert_one(document)
        self.doc_id = document["_id"]


class CaricatureCol(NewsCol):
    COLLECTION_NAME = "caricature"

    @staticmethod
    def map_val(key: str, val):
        if key == "files_ids":
            val = {"image": val}
        elif key == "source_info":
            val = {"url": val[0], "name": val[1], "icon": val[2]}
        return key, val

    def _fetch_artist_id(self, value: str) -> ObjectId | str:
        if value == STR_ERR_VAL:
            return STR_ERR_VAL

        collection_name = "author"
        schema = self.mongodb_schema["collections"][collection_name]["schema"]
        old_collection = self.collection
        self.collection = collection_name

        document = self.col_conn.find_one({"value": value})
        if document:
            self.collection = old_collection
            return document["_id"]

        schema["_id"] = MongoOps(self).unique_objectid()
        schema["value"] = value
        schema["description"] = ""

        result = self.col_conn.insert_one(schema)
        self.collection = old_collection
        return result.inserted_id

    def _validate_string(self, key: str, value, user_id: ObjectId, timestamp: str):
        id_to_objectid = ["timezone_id", "status_id", "trending_ids", "confidential_id", "user_id"]
        str_to_objectid = {
            "criteria_id": "criteria",
            "subcriteria_id": "subcriteria",
            "countries_ids": "country",
            "category_id": "category",
            "subcategory_id": "subcategory",
            "language_id": "language",
        }

        if key in id_to_objectid:
            return ObjectId(value)
        if key in str_to_objectid:
            col_name = str_to_objectid[key]
            return self._fetch_id_from_value(value, col_name)
        if key == "keyword_ids":
            return self._fetch_keyword_id(value, user_id, timestamp)
        if key == "author_ids":
            return self._fetch_artist_id(value)
        return value

    def insert_document(self, user_name: str, timestamp: datetime, **kwargs):
        document = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["schema"]
        user_id = self._fetch_user_id(user_name)

        for key, value in kwargs.items():
            validated_value = self.validate_value_dtype(key, value, user_id, timestamp)
            key, validated_value = self.map_val(key, validated_value)
            if key not in document:
                raise KeyError(f"<Error: field '{key}' does not exist in collection fields>\nPossible fields: {list(document.keys())}")
            document[key] = validated_value

        document["_id"] = MongoOps(self).unique_objectid()
        document["created_by"]["user_id"] = ObjectId(user_id)
        document["created_by"]["time"] = timestamp
        document["updated_by"]["user_id"] = ObjectId(user_id)
        document["updated_by"]["time"] = MongoOps(self).normalize_upload_timestamp(kwargs["publish_date"], kwargs["timezone_id"])

        mapped_category_id = MongoOps(self).normalize_media_category(document.get("category_id", ""))
        if mapped_category_id:
            document["trend_ids"] = TrendSystem(self).check_existing_trend(document["keyword_ids"], mapped_category_id)
        else:
            document["trend_ids"] = []
        self.col_conn.insert_one(document)


class CommentCol(MongoDB):
    COLLECTION_NAME = "comment"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
    ):
        collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)

    # TODO: Requires minor refactoring.
    def insert_comments(self, comments: list) -> list:
        if not isinstance(comments, list) or len(comments) == 0:
            return []

        schema = self.mongodb_schema["collections"][self.collection]["schema"]
        comment_documents = []

        for comment in comments:
            new_comment = schema.copy()
            new_comment["_id"] = MongoOps(self).unique_objectid()
            new_comment["text"] = comment.get("text", "")
            new_comment["likes_count"] = comment.get("likes_count", 0)
            new_comment["timestamp"] = comment.get("timestamp", "")
            new_comment["username"] = comment.get("username", "")

            comment_documents.append(new_comment)

        self.col_conn.insert_many(comment_documents)
        return [comment["_id"] for comment in comment_documents]


class ReportCol(MongoDB):
    COLLECTION_NAME = "report"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
    ):
        collection = self.mongodb_schema["collections"][self.__class__.COLLECTION_NAME]["name"]
        super().__init__(username, password, host, port, database, collection)

    def insert_functionalities(self, schema: dict, **kwargs) -> ObjectId:
        old_collection = self.collection
        self.collection = "functionalities"

        for key, value in kwargs.items():
            if key not in schema:
                raise ValueError(f"<Error: functionality field '' does not exist in the schema>\nPossible fields: {list(schema.keys())}")
            schema[key] = value

        result = self.col_conn.insert_one(schema)
        self.collection = old_collection
        return result.inserted_id

    def map_report_type(self, report_type: str) -> Tuple[str, ObjectId, dict]:
        if report_type not in reports_types:
            raise ValueError(f"<Error: report type '{report_type}' does not exist in the database>\nPossible values: {reports_types}")

        mapper = {
            ReportsTypes.SEARCH_EXPORT.value: (
                "Search Export",
                ObjectId("6856bb99d51813f225744955"),
                self.mongodb_schema["collections"]["search_export_report_functionalities"]["schema"],
            ),
            ReportsTypes.TOP_IMPORTANT.value: (
                "Top Important",
                ObjectId("684fc671bdbf747fca3dcba0"),
                self.mongodb_schema["collections"]["top_important_report_functionalities"]["schema"],
            ),
            ReportsTypes.KEY_SUBJECTS.value: (
                "Key Subjects",
                ObjectId("684fd780bdbf747fca3dcba1"),
                self.mongodb_schema["collections"]["key_subjects_report_functionalities"]["schema"],
            ),
            ReportsTypes.ESTIMATION.value: (
                "Daily Estimation",
                ObjectId("684fd7b1bdbf747fca3dcba2"),
                self.mongodb_schema["collections"]["daily_estimation_report_functionalities"]["schema"],
            ),
            ReportsTypes.MONITORING.value: (
                "Daily Export Monitoring",
                ObjectId("684fd7c1bdbf747fca3dcba3"),
                self.mongodb_schema["collections"]["monitoring_report_functionalities"]["schema"],
            ),
        }

        title, subcriteria_id, functionalities_schema = mapper[report_type]
        return title, subcriteria_id, functionalities_schema

    def _fetch_id_from_value(self, value, col_name: str) -> ObjectId | None:
        old_collection = self.collection
        self.collection = col_name

        document = self.col_conn.find_one({"value": value})
        self.collection = old_collection
        if not document:
            return None
        return document["_id"]

    def insert_document(
        self,
        report_type: str,
        language: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        news_ids: Optional[list] = None,
        **kwargs,
    ):
        document = self.mongodb_schema["collections"][self.COLLECTION_NAME]["schema"]

        criteria_id = ObjectId("684fc50dbdbf747fca3dcb9a")
        title, subcriteria_id, functionalities_schema = self.map_report_type(report_type)
        language_id = self._fetch_id_from_value(language, "language")

        functions_id = self.insert_functionalities(functionalities_schema, **kwargs)
        timestamp_now = datetime.now(timezone.utc)

        document["title"] = title
        document["criteria_id"] = criteria_id
        document["subcriteria_id"] = subcriteria_id
        document["language_id"] = language_id
        document["functions_id"] = functions_id
        document["time"]["start_date"] = start_date if start_date else timestamp_now
        document["time"]["end_date"] = end_date if end_date else timestamp_now
        document["time"]["created_date"] = timestamp_now
        if news_ids is not None:
            document["news_id"] = news_ids

        self.col_conn.insert_one(document)


class Logger(MongoDB):
    collection_name = "error_log"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
        collection: Optional[str] = None,
    ):
        super().__init__(username, password, host, port, database, collection)
        self.connect()
        self.collection = self.mongodb_schema["collections"][Logger.collection_name]["name"]

    def insert_document(self, article_url: str, function: str, error_msg: str, timestamp: str):
        document = self.mongodb_schema["collections"][Logger.collection_name]["schema"]

        document["_id"] = MongoOps(self).unique_objectid()
        document["article_url"] = article_url
        document["function"] = function
        document["error_msg"] = error_msg
        document["time"] = timestamp

        self.col_conn.insert_one(document)


class ItcReports(MongoDB):
    collection_name = "itc_reports"

    def __init__(
        self,
        username: str = MONGODB_USERNAME,
        password: str = MONGODB_PASSWORD,
        host: str = MONGODB_HOST,
        port: str = MONGODB_PORT,
        database: str = MONGODB_DATABASE,
        collection: Optional[str] = None,
    ):
        super().__init__(username, password, host, port, database, collection)
        self.connect()
        self.collection = self.mongodb_schema["collections"][ItcReports.collection_name]["name"]

    def insert_document(self, title: str, content: str, year: str, report_type: str, path: str):
        document = self.mongodb_schema["collections"][ItcReports.collection_name]["schema"]

        document["_id"] = MongoOps(self).unique_objectid()
        document["title"] = title
        document["content"] = content
        document["year"] = year
        document["type"] = report_type
        document["path"] = path

        self.col_conn.insert_one(document)

    def fetch_stored_paths(self, query: dict) -> list:
        cursor = self.col_conn.find({}, query)
        return list(cursor)


if __name__ == "__main__":
    db = MongoDB()
    db.connect()
