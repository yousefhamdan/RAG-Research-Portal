import json

JSON_PATH = "misc/mongodb_schema.json"


def read_schema() -> dict:
    with open(JSON_PATH, "r", encoding="utf-8-sig") as f:
        schema = json.load(f)
    return schema
