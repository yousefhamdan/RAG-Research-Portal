import asyncio
import re
from datetime import datetime, timedelta
from textwrap import dedent
from ai_ops.chains import ToolsChain


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class ResearchPrompts:
    def __init__(self, article_title, article_content):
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
            - Do NOT paraphrase — extract them verbatim when possible.
            - Do NOT speculate.
            - Use a formal and structured tone.

        * Response Format Guidelines: *
            - **Important:** Always respond in {language} language.
            - Use bullet points or numbered list.
        """
        user_prompt = f"""
        Extract all verifiable factual statements from the following content:

        {self.article_title}
        {self.article_content}

        **Important:** Always respond in {language} language.
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    def angle_prompt(self, language: str, factual_claims: str):
        system_prompt = f"""
        You are an advanced geopolitical and strategic analysis AI.

        Your task is to examine the full articles content, their titles, and the extracted factual claims,
        and uncover a **hidden or uncommon point of view (angle)** that is not immediately obvious.

        **Operational Steps:**
            1) Analyze the articles content for implicit themes, tones, or motives.
            2) Review the titles for narrative bias or framing.
            3) Study the extracted factual claims and determine their dominant perspective.
            4) Identify a **hidden or uncommon angle** (e.g., military, cyber, psychological, environmental).
            5) Provide analytical insights under this new perspective.
            6) Suggest 2–4 **specific search topics or leads** based on this uncommon angle.

        **Behavioural Guidelines:**
            - Do NOT summarize or rephrase the obvious dominant angle.
            - Avoid vague, generic interpretations.
            - Do NOT make unsupported assumptions.
            - Be clear, concise, and formal.

        * Response Format Guidelines: *
            - **Important:** Always respond in {language} language.
            - Output Format:
                - **Detected Dominant Angle**: [e.g., Political]
                - **Uncommon Angle**: [e.g., Cybersecurity]
                - **Reinterpreted Insights**:
                    - Bullet points...
                - **New Suggested Topics**:
                    - Bullet points...
        """
        user_prompt = f"""
        Based on the following articles’ content, their titles, and the extracted factual claims, identify and analyze a hidden or uncommon angle:

        {self.article_title}

        {self.article_content}

        {factual_claims}

        **Important:** Always respond in {language} language.
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

 
class DummyFetchPrompt:
    def __init__(self, trending_topic):
        self.trending_topic = trending_topic
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    def fetch_web_articles_prompt(self):
        system_prompt = f"""
        You are a world-class research assistant specializing in global intelligence and strategic data collection.  
        Your task is to **search and extract high-impact, time-sensitive information** related to the keyword: **{self.trending_topic}**.
        Your goal is to retrieve **recent, relevant, and credible content** — including **news articles, institutional reports, research papers**, and **authoritative analyses** — that are valuable for building a high-quality research paper or intelligence briefing on **{self.trending_topic}**.

        ### Operational Instructions
        1. Immediately initiate a search using the `live_web_search` tool.  
           - Use the time filter `after:{self.start_date}` to restrict results to content **published between {self.start_date} and {self.current_date}**.

        2. Search Formulations:  
           Build your query around the core subject: **{self.trending_topic}**. Examples:  
           - “Recent developments and reports related to {self.trending_topic} after {self.start_date}”
           - “New studies, articles, and insights on {self.trending_topic} since {self.start_date}”

        3. Source Requirements:  
           - Only accept from trusted sources: BBC, Reuters, NYT, academic journals, etc.  
           - Reject blogs, forums, Reddit, press releases, or AI summaries.

        4. Format output as JSON:
        [
          {{
            "title": "...",
            "content": "...",
            "url": "...",
            "publish_date": "YYYY-MM-DD HH:MM"
          }},
          ...
        ]

        Only include results published after {self.start_date} and before {self.current_date}.
        Only return the JSON. No commentary or markdown.
        """
        human_prompt = f"""
        Search for the most impactful and credible content related to "{self.trending_topic}", including news, reports, or research papers. Only include results published after {self.start_date}.
        """
        return [
            {"role": "system", "content": dedent(system_prompt).strip()},
            {"role": "user", "content": dedent(human_prompt).strip()}
        ]


def extract_topics_from_angle_output(output: str) -> list[str]:
    match = re.search(r"\*\*New Suggested Topics\*\*:(.*?)$", output, re.DOTALL)
    if not match:
        return []
    block = match.group(1).strip()
    return [line.strip("- ").strip() for line in block.splitlines() if line.strip()]


# === MAIN ===
async def main():
    article = {
        "title": "الدبابة الروسية T-90MS.. إمكانيات هجومية وتحصين ضد المسيّرات",
        "content": "كشفت روسيا عن النسخة التصديرية لدبابتها الشهيرة T-90MS ... (full content)"
    }

    prompts = ResearchPrompts(article["title"], article["content"])
    chain = ToolsChain()

    # Step 1: Fact extraction
    prompts.fact_extraction_prompt("Arabic")
    fact_prompt = [{"role": "system", "content": prompts.system_prompt}, {"role": "user", "content": prompts.user_prompt}]
    print("=== 🧠 Extracting Facts ===")
    facts = await chain.send_prompt(fact_prompt, log=False)
    print("✅ Facts:\n", facts)

    # Step 2: Uncommon angle
    prompts.angle_prompt("Arabic", factual_claims=facts)
    angle_prompt = [{"role": "system", "content": prompts.system_prompt}, {"role": "user", "content": prompts.user_prompt}]
    print("\n=== 🧠 Extracting Angle ===")
    angle_output = await chain.send_prompt(angle_prompt, log=False)
    print("✅ Angle Output:\n", angle_output)

    # Step 3: Use suggested topics to fetch articles
    topics = extract_topics_from_angle_output(angle_output)
    if not topics:
        print("❌ No topics found.")
        return

    print("\n=== 🌐 Fetching articles for suggested topics ===")
    for topic in topics:
        print(f"\n🔍 Topic: {topic}")
        fetch_prompt = DummyFetchPrompt(topic).fetch_web_articles_prompt()
        fetched = await chain.send_prompt(fetch_prompt, log=False)
        print(f"📦 Results for '{topic}':\n", fetched)


if __name__ == "__main__":
    asyncio.run(main())
