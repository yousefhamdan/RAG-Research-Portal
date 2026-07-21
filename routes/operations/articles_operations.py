from langchain_core.messages import AIMessage, HumanMessage
from sentence_transformers import SentenceTransformer, util

from ai_ops.chains import GenericChain
from scripts.ai.map_prompt import ArticlesPromptsEnum, articles_mapper


# TODO: Requires minimal refactoring.
class SemanticRelationChecker:
    def __init__(self):
        self.model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        self.chain = GenericChain()
        self.conversation = []
        self.score = -1.0

    async def verify_relevance(self, query: str, conversation: str) -> str:
        prompt = articles_mapper(ArticlesPromptsEnum.RELEVANCE_CHECK.value, human_message=query, article_content=conversation)
        result = await self.chain.send_prompt(prompt, log=False)
        result = result.lower().strip()
        if "not relevant" in result:
            return "Not relevant"
        return "Relevant"

    def construct_semantic_context(self, state: dict) -> None:
        messages = state.get("messages", [])

        if self.score == -1.0:
            for message in messages:
                if isinstance(message, HumanMessage):
                    self.conversation.append(message.content.strip())
                    break

        if self.score > 0.4:
            query = answer = None
            for message in reversed(messages):
                if isinstance(message, HumanMessage):
                    query = message.content.replace("User's query:", "").strip()
                if isinstance(message, AIMessage):
                    answer = message.content.strip()
                if query and answer:
                    self.conversation.extend([query, answer])
                    break

    # TODO: Code clarity review.
    async def is_query_related(self, query: str) -> float:
        conversation = "\n".join(self.conversation).strip()
        chunk_size = 500
        para_texts = []

        for p in conversation.split("\n"):
            stripped = p.strip()
            if len(stripped) > chunk_size:
                for i in range(0, len(stripped), chunk_size):
                    para_texts.append(stripped[i : i + chunk_size])
            elif len(stripped) > 30:
                para_texts.append(stripped)

        para_embeddings = self.model.encode(para_texts, convert_to_tensor=True)
        query_embedding = self.model.encode(f"query: {query}", convert_to_tensor=True)

        scores = util.pytorch_cos_sim(query_embedding, para_embeddings)[0]
        self.score = scores.max().item()
        return round(self.score, 4)
