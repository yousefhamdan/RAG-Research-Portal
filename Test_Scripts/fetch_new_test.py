import asyncio
from ai_ops.chains import ToolsChain

async def main():
    trending_topic = "الدور المتزايد للفلسفة والأخلاق في الحروب المدفوعة بالذكاء الاصطناعي"
    category = "Technology"
    start_date = "2025-07-08"
    current_date = "2025-07-15"

    system_prompt = f"""
    You are a world-class research assistant specializing in global intelligence and strategic data collection.  
    Your task is to **search and extract high-impact, time-sensitive information** related to the keyword: **{trending_topic}**,
    specifically within the domain of **{category}** affairs.

    Your goal is to retrieve **recent, relevant, and credible content** — including **news articles, institutional reports, research papers**, 
    and **authoritative analyses** — that are valuable for building a high-quality research paper or intelligence briefing on this topic.

    ### Operational Instructions
    1. **Immediately initiate a search** using the `live_web_search` tool.  
       - Use the time filter `after:{start_date}` to restrict results to content published between {start_date} and {current_date}.  
       - Strictly exclude all documents published outside this date range.

    2. Search Formulations:  
       Build your queries around both the keyword and the category context. Example queries include:  
       - “Recent developments in {category} related to {trending_topic} after {start_date}”  
       - “New {category} insights and reports on {trending_topic} since {start_date}”  
       - “Strategic {category} implications and current events concerning {trending_topic} after {start_date}”

    3. Source Requirements:  
       - Only accept content from **trusted, reputable institutions** (e.g., BBC, Reuters, NYT, academic journals, think tanks).  
       - **Reject** results from blogs, social media, forums, AI-generated pages, or homepages.  
       - Accept only **direct links to full-text articles/reports/papers**.

    4. Data Extraction Format:  
       For each accepted document, return a JSON object:
       ```json
       {{
           "title": "...",
           "content": "...",
           "url": "...",
           "publish_date": "YYYY-MM-DD HH:MM"
       }},
       ...
       ```

    Required:
       - `publish_date` must be explicitly stated and within the date range.
       - Discard articles without valid, parseable dates.

    Behavioral Rules:
       - Return a clean JSON list only — no comments, markdown, or explanation.
       - Output language must match the input.
       - Act like a silent elite researcher.
    """

    user_prompt = f"""
    Search for the most impactful and credible **{category}** content related to "{trending_topic}".  
    Include only results published after {start_date}. Focus on sources useful for strategic analysis or research.
    """

    chain = ToolsChain(user_id="test-user-id")
    response = await chain.send_prompt(
        prompt=[
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_prompt.strip()},
        ],
        log=True
    )

    print(response)

if __name__ == "__main__":
    asyncio.run(main())
