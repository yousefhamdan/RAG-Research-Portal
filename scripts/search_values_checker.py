from typing import Any


class MongoDBValuesChecker:
    def __init__(self, query: Any):
        self.query = query

    @property
    def mismatch(self) -> bool:
        return self._mismatch

    def start(self):
        self._mismatch = False
        ...
