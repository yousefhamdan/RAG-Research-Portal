import json
import sys
from abc import abstractmethod
from datetime import datetime, timedelta, timezone

from bson.objectid import ObjectId

from utils.mongodb import MongoDB

CRITERIAS = ["urgent", "top important", "all"]


def load_mongodb_schema() -> dict:
    json_path = "misc/mongodb_schema.json"
    with open(json_path, "r") as f:
        mongodb_schema = json.load(f)

    return mongodb_schema


class Converter:
    mongodb_schema = load_mongodb_schema()

    def __init__(
        self,
        database: str,
        criteria: str,
    ):
        self.database = database.lower().strip()
        self.criteria = criteria.lower().strip()
        self._validate_params(self.database, self.criteria)

        self.db = MongoDB(database=self.database)
        self.db.connect()

    @staticmethod
    def _validate_params(database: str, criteria: str):
        databases = list(Converter.mongodb_schema["databases"].values())
        if database not in databases:
            raise ValueError(f"<Error: wrong database value provided\nPossible values: {databases}")
        if criteria not in CRITERIAS:
            raise ValueError(f"<Error: wrong criteria value provided\nPossible values: {CRITERIAS}")

    def fetch_criteria_id(self, criteria_name: str) -> ObjectId:
        collection = Converter.mongodb_schema["collections"]["criteria"]["name"]
        self.db.collection = collection

        result = self.db.col_conn.find_one({"value": criteria_name})
        criteria_id = result["_id"]  # type: ignore
        return criteria_id

    def fetch_news_docs(self, criteria_id: ObjectId):
        collection = Converter.mongodb_schema["collections"]["news"]["name"]
        self.db.collection = collection

        news_docs = self.db.col_conn.find({"criteria_id": criteria_id})
        return news_docs

    @abstractmethod
    @staticmethod
    def time_exceeds(time: datetime) -> bool:
        pass

    def exists_in_daily(self, article_url: str) -> bool:
        daily_id = self.fetch_criteria_id("Daily News")
        collection = Converter.mongodb_schema["collections"]["news"]["name"]
        self.db.collection = collection

        duplicated_document = self.db.col_conn.find_one({"article_url": article_url, "criteria_id": daily_id})
        if duplicated_document:
            return True
        return False

    def convert_to_important(self, article_id: ObjectId):
        important_id = self.fetch_criteria_id("Top Important News")
        collection = Converter.mongodb_schema["collections"]["news"]["name"]
        self.db.collection = collection

        self.db.col_conn.update_one({"_id": article_id}, {"$set": {"criteria_id": important_id}})
        print(f"Converted {article_id} to Top Important News!")

    def convert(self, criteria_name: str):
        counter = 0
        criteria_id = self.fetch_criteria_id(criteria_name)
        documents = self.fetch_news_docs(criteria_id)

        for document in documents:
            article_id = document["_id"]
            last_update = document["last_update"]
            category = document["category_id"]

            if self.time_exceeds(last_update) and category:
                self.convert_to_important(article_id)
                counter += 1

        print(f"Converted {counter} documents to Top Important News!")

    def delete_document(self, article_id: ObjectId):
        collection = Converter.mongodb_schema["collections"]["news"]["name"]
        self.db.collection = collection
        document = self.db.col_conn.find_one({"_id": article_id})
        self.db.col_conn.delete_one({"_id": document["_id"]})  # type: ignore

        collection = Converter.mongodb_schema["collections"]["files"]["name"]
        self.db.collection = collection
        self.db.col_conn.delete_one({"_id": document["file_id"]})  # type: ignore

        collection = Converter.mongodb_schema["collections"]["functions"]["name"]
        self.db.collection = collection
        self.db.col_conn.delete_one({"_id": document["functions_id"]})  # type: ignore

        print(f"Deleted {article_id}")

    def deduplicate(self, criteria_name: str):
        counter = 0
        criteria_id = self.fetch_criteria_id(criteria_name)
        documents = self.fetch_news_docs(criteria_id)

        for document in documents:
            article_id = document["_id"]
            article_url = document["article_url"]
            last_update = document["last_update"]

            if self.time_exceeds(last_update) and self.exists_in_daily(article_url):
                self.delete_document(article_id)
                counter += 1

        print(f"Deleted {counter} duplicated documents!")

    def start(self):
        if self.criteria in [CRITERIAS[0], CRITERIAS[2]]:
            Urgents(self.database, self.criteria)
        if self.criteria in [CRITERIAS[1], CRITERIAS[2]]:
            TopImportants(self.database, self.criteria)


class Urgents(Converter):
    def __init__(self, database: str, criteria: str = CRITERIAS[0]):
        super().__init__(database, criteria)
        self.convert("Urgent News")

    @staticmethod
    def time_exceeds(time: datetime) -> bool:
        current_time = datetime.now(timezone.utc)
        time_limit = current_time - timedelta(hours=4)

        return time < time_limit


class TopImportants(Converter):
    def __init__(self, database: str, criteria: str = CRITERIAS[1]):
        super().__init__(database, criteria)
        self.deduplicate("Top Important News")

    @staticmethod
    def time_exceeds(time: datetime) -> bool:
        current_time = datetime.now(timezone.utc)
        time_limit = current_time - timedelta(days=1)

        return time < time_limit


if __name__ == "__main__":
    database = sys.argv[1]
    criteria = sys.argv[2]

    Converter(database, criteria).start()
