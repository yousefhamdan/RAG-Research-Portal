import logging
from typing import List, Optional, Tuple, Union

from bson.objectid import ObjectId
from pydantic import BaseModel

from config import MONGODB_DATABASE
from utils.mongodb import MongoDB

# TODO: Requires refactoring.


class GenericResponse(BaseModel):
    response: str
    error: bool

def language_to_str(language: ObjectId) -> str:
    language_collection = "language"
    db = MongoDB(collection=language_collection)
    db.connect()

    language_string = db.col_conn.find_one({"_id": language})["value"]  # type: ignore
    return language_string


def unify_id(article_id: str | ObjectId) -> ObjectId:
    article_id = article_id if isinstance(article_id, ObjectId) else ObjectId(article_id)
    return article_id


# TODO: Requires minimal refactoring.
def fetch_article(
    article_id: str | ObjectId,
    prompt_name: str = "content",
    database: str = MONGODB_DATABASE,
    collection: str = "news",  # THIS MUST BE FIXED
) -> Tuple[str, str, str]:
    if prompt_name == "details":
        prompt_name = "content"

    FUNCTIONS_COLLECTION = "functionalities"
    article_id = unify_id(article_id)
    db = MongoDB(database=database, collection=collection)
    db.connect()

    article_doc = db.col_conn.find_one({"_id": article_id})
    article_title = article_doc["title"]  # type: ignore

    functions_id = article_doc["functions_id"]  # type: ignore
    db.collection = FUNCTIONS_COLLECTION
    function_doc = db.col_conn.find_one({"_id": functions_id})

    article_content = function_doc["content"]  # type: ignore
    functionality_data = function_doc.get(prompt_name, "")  # type: ignore
    db.disconnect()
    return article_content, article_title, functionality_data


# TODO: Requires minimal refactoring.
def store_result(
    article_id: str | ObjectId,
    prompt_name: str,
    result: str,
    database: str = MONGODB_DATABASE,
    collection: str = "news",  # THIS MUST BE FIXED
):
    FUNCTIONS_COLLECTION = "functionalities"
    article_id = unify_id(article_id)
    db = MongoDB(database=database, collection=collection)
    db.connect()

    article_doc = db.col_conn.find_one({"_id": article_id})
    functions_id = article_doc["functions_id"]  # type: ignore
    db.collection = FUNCTIONS_COLLECTION

    db.col_conn.update_one({"_id": functions_id}, {"$set": {prompt_name: result}})
    db.disconnect()


# TODO: Probably must be moved from this script.
class NewsFetcher:
    def __init__(self):
        self.mongodb = MongoDB()
        self.mongodb.connect()

    def get_news_document_data(self, mongo_id: str) -> dict:
        mongo_id_obj = ObjectId(mongo_id)
        self.mongodb.collection = "news"
        news_doc = self.mongodb.col_conn.find_one({"_id": mongo_id_obj})

        if not news_doc:
            return {"_id": mongo_id, "title": "", "image": ""}

        title = news_doc.get("title", "")
        image_urls = news_doc.get("images_urls", [])

        image = image_urls[0] if isinstance(image_urls, list) and image_urls else ""

        return {"_id": mongo_id, "title": title, "image": image}
