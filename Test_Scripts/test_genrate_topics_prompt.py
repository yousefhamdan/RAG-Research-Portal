import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain, GenericChain
from datetime import datetime, timedelta, timezone


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class ResearchPrompts:
    def __init__(self):
        self.operator = DummyOperator()

    def generate_trending_topics_prompt(self, language: str, trending_keywords: list[dict]):
      """
      Generates strategic topic suggestions based on trending keywords and their associated categories.
      For each keyword-category pair, suggest multiple research-worthy subtopics or angles
      that are strategically important and relevant for high-level analysis.
      Filters search results based on the last 7 days only.


      Example input:
      trending_keywords = [
          {"keyword": "الذكاء الاصطناعي", "category": "Military"},
          {"keyword": "الغاز الطبيعي", "category": "Energy"},
      ]
      """
      now_time = datetime.now(timezone.utc)
      before_7_days_time = now_time - timedelta(days=7)

      formatted_input = "\n".join(
          f"- Keyword: **{item['keyword']}**, Category: **{item['category']}**"
          for item in trending_keywords
      )

      system_prompt = f"""
      You are a world-class strategic analyst and thematic research planner.

      Your task is to generate high-quality, strategically relevant research topics for each of the following trending keyword-category pairs.
      For each, immediately initiate a search using the `live_web_search` tool and ensure that **only results from the last 7 days** are considered,
      using the following time window:
      
      - Start: {before_7_days_time.strftime("%Y-%m-%d")}
      - End: {now_time.strftime("%Y-%m-%d")}

      ### **Instructions:**

      1. For each keyword-category pair:
          - Consider its geopolitical, technological, economic, or societal relevance.
          - Reflect on regional or global significance.
          - Think about how current events may offer deeper angles or emerging signals.
          - make sure the topics are relevant to the category of the keyword.
          - make sure the topcis are time sentitive and relevant to the current date.

      2. Generate **3–5 unique topic suggestions** for each entry.
          - Topics should be **clear, specific, and non-generic**.
          - Focus on **actionable or analytical angles**.
          - Avoid vague, academic, or overly broad topics.

      3. Format the output as a clean JSON object like:
      ```json
      [
        {{
          "keyword": "الذكاء الاصطناعي",
          "category": "Military",
          "topics": [
            "دور الذكاء الاصطناعي في إعادة تعريف التكتيكات الحربية الحديثة",
            "تحولات السياسات الأخلاقية للشركات التكنولوجية في المجال العسكري",
            "تصاعد المنافسة الصينية الأمريكية في عسكرة الذكاء الاصطناعي"
          ]
        }},
        ...
      ]
      ```

      **Constraints:**
      - Return only the JSON structure. No comments or headers.
      - All topics should be in the **same language** {language}.
      - Do not reuse or duplicate the keyword as-is — generate real topics, not keyword variations.
      """

      user_prompt = f"""
      The following trending keywords were detected, each with a category.
      Please generate actionable research topics for each, focusing on strategic relevance.

      {formatted_input}
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()

# === Run the prompt test ===
async def main():
    trending_keywords = [
        {"keyword": "الذكاء الاصطناعي", "category": "Military News"},
        {"keyword": "العملية العسكرية الروسية في أوكرانيا", "category": "Political News"},
        {"keyword": "الرسوم الجمركية", "category": "Economic News"},


    ]

    prompt_obj = ResearchPrompts()
    prompt_obj.generate_trending_topics_prompt("Arabic", trending_keywords)

    chain = GenericChain()
    response = await chain.send_prompt(
        prompt=[
            {"role": "system", "content": prompt_obj.system_prompt},
            {"role": "user", "content": prompt_obj.user_prompt}
        ],
        log=False
    )

    print("\n📌 Suggested Research Topics:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
