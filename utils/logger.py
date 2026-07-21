import json
from datetime import datetime
from typing import Optional

from db.mongodb import MongoDB

with open("misc/mongodb_schema.json", "r", encoding="utf-8-sig") as f:
    schema = json.load(f)
log_collection = schema["collections"]["chatbot_log"]["name"]
log_schema = schema["collections"]["chatbot_log"]["schema"]

db = MongoDB(collection=log_collection)
db.connect()


def get_current_time() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M %S.%f")


def log_response(
    news_id: Optional[str],
    system_message: str,
    user_message: str,
    ai_response: str,
    user_id: str,
    session_id: str,
):
    document = log_schema.copy()

    document["news_id"] = news_id
    document["system_message"] = system_message
    document["human_message"] = user_message
    document["ai_response"] = ai_response
    document["user_id"] = user_id
    document["created_by"]["session_id"] = session_id
    document["created_by"]["time"] = get_current_time()
    document["session_id"] = session_id

    db.col_conn.insert_one(document)
