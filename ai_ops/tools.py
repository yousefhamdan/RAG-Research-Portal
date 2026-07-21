import re
from typing import Tuple

import arabicstopwords.arabicstopwords as stp
import langdetect
import requests
from langchain.tools import Tool

from config import TAVILY_API_KEY
# from milvus.milvus_params import DISTANCE_LIMIT
# from milvus.vector_store import MilvusOperations
# from scripts.ai.map_prompt import general_mapper


# class HybridSearchTool:
#     def __init__(self):
#         self.threshold = DISTANCE_LIMIT
#         self.milvus = self.init_milvus()

#     @staticmethod
#     def init_milvus():
#         milvus = MilvusOperations()
#         milvus.connect()
#         return milvus

#     @staticmethod
#     def preprocess_arabic(query: str) -> str:
#         stopwords = stp.stopwords_list()
#         query = query.lower()
#         query = re.sub(r"[^\w\s]", "", query).strip()

#         words = query.split()
#         words = [word for word in words if word not in stopwords]
#         query = " ".join(words)
#         return query

#     @staticmethod
#     def preprocess_english(query: str) -> str:
#         question_words = [
#             "what",
#             "who",
#             "where",
#             "when",
#             "why",
#             "how",
#             "is",
#             "are",
#             "does",
#             "do",
#             "can",
#             "could",
#             "would",
#             "should",
#             "tell",
#             "show",
#             "give",
#         ]
#         query = query.lower()
#         query = re.sub(r"[^\w\s]", "", query).strip()

#         words = query.split()
#         words = [word for word in words if word not in question_words]
#         query = " ".join(words)
#         return query

#     def preprocess_query(self, query: str) -> str:
#         query_language = langdetect.detect(query)
#         if query_language == "ar":
#             query = self.preprocess_arabic(query)
#         elif query_language == "en":
#             query = self.preprocess_english(query)

#         return query

#     @staticmethod
#     def _construct_query(tool_name: str, messages) -> str:  # type: ignore
#         for tool_call in messages.tool_calls:
#             if tool_call["name"] == tool_name:
#                 return tool_call["args"]["__arg1"]

#     async def _extract_date_from_query(self, query: str) -> Tuple[str, str]:
#         from ai_ops.chains import BasicChain

#         prompt = general_mapper(prompt_name="generate_date", human_message=query)
#         response = await BasicChain().send_prompt(prompt, parser="json")

#         before_date = response["before_date"]
#         after_date = response["after_date"]
#         return before_date, after_date

#     async def search(self, inputs: dict) -> list:
#         tool_name = inputs["tool_name"]
#         messages = inputs["messages"]

#         query = self._construct_query(tool_name, messages[-1])
#         before_date, after_date = await self._extract_date_from_query(query)

#         query = self.preprocess_query(query)
#         retrieved_documents = await self.milvus.retrieve_documents(query, before_date=before_date, after_date=after_date)
#         retrieved_documents = [document["data"] for document in retrieved_documents if document["distance"] >= self.threshold]
#         return retrieved_documents


class WebSearchTool:
    def __init__(self):
        self.tavily_url = "https://api.tavily.com/search"
        self.max_results = 20
        self.results_days = 7

    @staticmethod
    def _construct_query(tool_name: str, messages) -> str:  # type: ignore
        for tool_call in messages.tool_calls:
            if tool_call["name"] == tool_name:
                return tool_call["args"]["__arg1"]

    def _configure_tavily(self, query: str) -> dict:
        options = {
            "query": query,
            "topic": "general",
            "search_depth": "advanced",
            "chunks_per_source": 3,
            "max_results": self.max_results,
            "time_range": None,
            "days": self.results_days,
            "include_answer": "advanced",
            "include_raw_content": False,
            "include_images": False,
            "include_image_descriptions": False,
            "include_domains": [],
            "exclude_domains": [],
        }
        return options

    async def search(self, inputs: dict) -> str:
        tool_name = inputs["tool_name"]
        messages = inputs["messages"]
        query = self._construct_query(tool_name, messages[-1])

        tavily_options = self._configure_tavily(query)
        headers = {"Authorization": f"Bearer {TAVILY_API_KEY}", "Content-Type": "application/json"}

        response = requests.request("POST", self.tavily_url, json=tavily_options, headers=headers)
        return response.text


# TODO: This is not used.
class CaricatureWebSearchTool(WebSearchTool):
    @staticmethod
    def _construct_query(tool_name: str, messages) -> str:
        """Override only to adapt dict-based tool_calls structure."""
        for tool_call in messages.get("tool_calls", []):
            if tool_call["name"] == tool_name:
                return tool_call["args"].get("__arg1", "")
        return ""


# hybrid_search_tool = Tool(
#     name="internal_article_search",
#     func=HybridSearchTool().search,
#     coroutine=HybridSearchTool().search,
#     description="Search internal article database using semantic similarity. Use this tool if the user asks for relevant stored articles or summaries.",
# )

web_search_tool = Tool(
    name="live_web_search",
    func=WebSearchTool().search,
    coroutine=WebSearchTool().search,
    description="Search the live web for external information. Use this when user asks for 'web search', 'latest news', or content not found in the database.",
)
