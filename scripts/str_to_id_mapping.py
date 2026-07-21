from utils.mongodb import MongoDB


def str_to_id(key: str, val: list | str) -> list | str:
    db = MongoDB(collection=key)
    db.connect()

    if isinstance(val, str):
        document = db.col_conn.find_one({"value": val})
        val = str(document["_id"])
    else:
        for index, value in enumerate(val):
            document = db.col_conn.find_one({"value": value})
            val[index] = str(document["_id"])

    return val
