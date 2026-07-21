from fastapi import APIRouter
from pydantic import BaseModel

from textwrap import dedent

router = APIRouter()

class ArticleInput(BaseModel):
    title: str
    content: str
    language: str = "Arabic"


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class ResearchPrompts:
    def __init__(self, article_title: str, article_content: str):
        self.article_title = article_title
        self.article_content = article_content
        self.operator = DummyOperator()

    def fact_extraction_prompt(self, language: str):
        self.operator.validate_language(language, self.fact_extraction_prompt.__name__)

        system_prompt = f"""
        You are an AI assistant trained to extract factual claims from content.
        Your task is to read the provided material and list only verifiable, objective factual statements.

        **Operational Steps:**
            1) Carefully read the content (e.g., article).
            2) Extract only statements that represent objective, verifiable facts.
            3) Avoid including opinions, subjective statements, predictions, or hypotheticals.

        **Behavioural Guidelines:**
            - Do NOT include greetings or explanations.
            - Do NOT paraphrase — extract verbatim.
            - Do NOT speculate.
            - Use formal and structured tone.

        * Response Format Guidelines: *
            - **Important:** Always respond in {language} language.
            - Use bullet points or numbered list.
            - Ensure clarity and neutrality.
        """

        user_prompt = f"""
        Extract all verifiable factual statements from the following content:

        {self.article_title}
        {self.article_content}

        **Important:** Always respond in {language} language.
        """

        return {
            "system_prompt": dedent(system_prompt).strip(),
            "user_prompt": dedent(user_prompt).strip()
        }


@router.post("/test/fact-prompt")
async def test_fact_prompt(input_data: ArticleInput):
    prompt = ResearchPrompts(input_data.title, input_data.content)
    return prompt.fact_extraction_prompt(input_data.language)
