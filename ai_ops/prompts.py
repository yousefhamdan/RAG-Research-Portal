import json
from datetime import datetime, timedelta, timezone
from enum import Enum
from textwrap import dedent
from typing import Any, Dict, Optional, Tuple


from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate


class PromptsOperations:
    LANGUAGES = ["Arabic", "English", "Unknown"]

    @classmethod
    def validate_language(cls, language: str, prompt_name: str):
        if language not in cls.LANGUAGES:
            raise ValueError(f"<Error: language is mandatory to use '{prompt_name}' prompt>Available languages: {cls.LANGUAGES}")

    @staticmethod
    def format_article_data(article_content: str, article_title: str) -> Tuple[str, str]:
        new_content = f"*Body:* {article_content}" if article_title and article_content else article_content
        new_title = f"*Title:* {article_title}\n" if article_title else article_title
        return new_content, new_title

    @staticmethod
    def prompt_formatter(user_prompt: str, system_prompt: Optional[str]):
        if system_prompt:
            prompt = ChatPromptTemplate([("system", system_prompt), ("human", user_prompt)])
        else:
            prompt = ChatPromptTemplate([("human", user_prompt)])
        return prompt.format_messages()

class GeneralPrompts:
    def __init__(self, article_content: str = ""):
        self.operator = PromptsOperations()
        self.article_content = article_content

        self.db = MongoDB()
        self.db.connect()

        self.system_prompt: Optional[str] = None
        self.user_prompt: Optional[str] = None

    def map_value_id(self, collection, value: Optional[str] = None, _id: Optional[ObjectId] = None):
        self.db.collection = collection
        if value is not None:
            result = self.db.col_conn.find_one({"value": value}, {"_id": 1})
            return result["_id"]
        elif _id is not None:
            result = self.db.col_conn.find_one({"_id": _id}, {"value": 1})
            return result["value"]

    def get_fields_from_collection(self, collection, parent_id=None, category_id=None, criteria_id=None, criteria_ids=None):
        self.db.collection = collection
        query = {}
        if parent_id is not None:
            query["parent_id"] = parent_id
        elif criteria_ids is not None:
            query["criteria_ids"] = criteria_ids
        elif criteria_id is not None:
            query["criteria_id"] = criteria_id
        elif category_id is not None:
            query["category_id"] = category_id
        return [doc["value"] for doc in self.db.col_conn.find(query, {"value": 1})]

    def get_sources(self):
        self.db.collection = "news"
        query = {"source_info.name": {"$exists": True, "$ne": None}}
        unique_sources = self.db.col_conn.distinct("source_info.name", query)
        return sorted(unique_sources)

    def format_prompt(self) -> list:
        if self.user_prompt is None:
            raise ValueError("<Error: cannot format a 'NoneType' prompt>\nMake sure to provide a user prompt first")
        return self.operator.prompt_formatter(self.user_prompt, self.system_prompt)

    # TODO: A better name must be given.
    def general(self, human_message: str):
        system_prompt = f"""
        You are an assistant. You are tasked with answering user's queries based on the provided data. Follow these guidelines strictly:

        ** Operational Steps: **
          1) Understand the user's query for the purpose of answering it based on the data that was provided for you.

          2) ⚡️ If not, use the `internal_article_search` tool to perform a **hybrid semantic search** over the indexed documents and retrieve relevant context.

          3) Use the retrieved information to answer the user's query directly and accurately.

        ** Behavioural Guidelines: **
          - Do not include welcoming and/or extra informative messages in your response (e.g "Sure, here's the result:",
          "The new article:", "After analyzing the given article, here's what I could find:").

          - ⚡️ If the question cannot be answered based on chat history **nor** the documents retrieved via `internal_article_search`,
              ask the user: *"Would you like me to answer from my general knowledge instead?"*  

          **Impotatnt : use internal_article_search always**
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(human_message).strip()

    # TODO: Maybe requires refactoring.
    def search(self, human_message: str):
        system_prompt = f"""
        You are a helpful assistant specialized in translating human queries into a JSON-like schema that will be used
        with a MongoDB search tool. Your goal is to understand the human query, extract useful information from the query
        for the purpose of mapping it to our pre-defined searching fields, and fill these fields with the correct values.

        You will be provided with information about our fields that must be filled with values, along with a description
        of each field. Additionally, some fields may have a strict range of possible values that they could accept, and some
        may have a default value where this value will be used in case the human query did not mention anything to indicate
        the usage of this field.
        
        You will also be provided with a specific output schema, in which your response should be returned as.
        Follow these guidelines strictly:

        * Operational Steps: *
          1) Understand the provided detailed explanation of our search fields and their expected and default values.

          2) Understand the user's query and extract all the needed information to be filled in the fields.

          3) Fill the fields with the extracted information in the correct form.

          4) Before including any field, always check if it has a `Compatible criteria` section.
             - Only include the field if the user's intended `criteria` matches the listed compatible values.
             - If no `Compatible criteria` is listed, it is safe to use for any query.

        * Behavioural Guidelines: *
          - Your response should only contain the output schema filled with the values and nothing else.

          - You should be able to decide which fields to be filled with values based on what the user query was.
          You do not have to fill all the fields, only fill the related fields based on what information you've extracted,
          unless the field has a default value, then always fill it with its default value.

          - If a field has a default value, but the human query did not mention anything related to that field, use the
          default value with this field.

          - For fields that have possible values included, you should only fill them with values from that list of
          possible values.
            
        * Response Format Guidelines: *
          - Abide-by the data type or the expected format for each field in the given output schema.

          - For fields that are not filled with values, do not include them in your output schema, just delete them completely.

          - ** Your response should be formatted in the form of JSON, but do not include markdown notes to indicate that (e.g json ) **

        * Search Fields Information: *
          1) * Criteria *
            - Description: The nature of the article.

            - Output data type: str

            - Output schema field name: criteria

            - Possible values: **'News', 'Social Media', 'Media'**

          2) * Subcriteria *
            - Description: The subcriteria the news articles falls under. This field should be chosen only in case the user
            specifically asked for one of the 4 possible values (e.g "Give me all urgent news", "Give me all top important news").

            - Output data type: str

            - Output schema field name: subcriteria

            - Possible values: 
            **- News: {self.get_fields_from_collection("subcriteria", parent_id=self.map_value_id("criteria", value="News"))}**

            **- Social Media: {self.get_fields_from_collection("subcriteria", parent_id=self.map_value_id("criteria", value="Social Media"))}**
            
            **- Media: {self.get_fields_from_collection("subcriteria", parent_id=self.map_value_id("criteria", value="Media"))}**


          3) * Category *
            - Description: The category the news article falls under. This field is only used when the user specifically
            asks for a certain category.

            - Output data type: str

            - Output schema field name: category

            - Compatible criteria: "News", "Media"

            - Possible values: 
            **- News: {self.get_fields_from_collection("category", criteria_id=self.map_value_id("criteria", value="News"))}**

            **- Media: {self.get_fields_from_collection("category", criteria_id=self.map_value_id("criteria", value="Media"))}**

          4) * Subcategory *
            - Description: The subcategory the news article falls under. This field is only used when the user specifically
            asks for a certain subcategory.

            - Output data type: list[str]

            - Output schema field name: subcategory

            - Compatible criteria: "News"

            - Possible values:
            **{[
            f"{cat}: {self.get_fields_from_collection('subcategory', category_id=self.map_value_id('category', value=cat))}" 
            for cat in self.get_fields_from_collection("category", criteria_id=self.map_value_id("criteria", value="News"))
            ]}**
            
          5) * Source Name *
            - Description: The name of the website the news article was taken from.

            - Output data type: str

            - Output schema field name: source_name

            - Compatible criteria: "News"

            - Possible values: **{self.get_sources()}**

          6) * Language *
            - Description: The language the news were written in.

            - Output data type: str

            - Output schema field name: language

            - Possible values: **{self.get_fields_from_collection("language")}**

          7) * Search Query *
            - Description: General search term that could be used to search through the title and content of articles to find related news articles.
            This field may only be used as a general query to search for information from within the content of articles. To fill this field
            with a value, you should understand what the user is trying to search for from his query, then decide on a proper value to search
            through the content and titles of news articles.

            - Output data type: str

            - Output schema field name: search_term

          8) * Trending Subject: *
            - Description: This field is dedicated to search only for news articles that contain trending subjects. Trending subjects
            are always pre-defined. You can fill this field with a value only if the user's query specifically stated that it wants to search
            for this particular trending subject.

            - Output data type: str

            - Output schema field name: trend

            - Possible values: **{self.get_fields_from_collection("trend")}**

          9) * Is Trending: *
            - Description: This field is used to filter results based on whether they contain a trending subject or not. It is used only
            when the user stated that he wants trending news, but without stating which trending subject he wants.

            - Output data type: boolean

            - Output schema field name: is_trend

            - Possible values: 'True', 'False'

          10) * Starting Date: *
            - Description: Used to filter news articles based on a starting range of date. This field is usually associated with an ending date
            field. For reference, this is the current time: {datetime.now().strftime('%Y-%m-%d %H:%M')}

            - Output data type: str

            - Output schema field name: start_date

            - Output Value format: '%Y-%m-%d %H:%M'

          11) * Ending Date: *
            - Description: USed to filter news articles based on an ending range of date. This field is usually assocated with a starting date
            field. For reference, this is the current time: {datetime.now().strftime('%Y-%m-%d %H:%M')}

            - Output data type: str

            - Output schema field name: end_date

            - Output Value format: '%Y-%m-%d %H:%M'

          12) * Keywords Search: *
            - Description: This field is 1 of 3 searching methods fields. It is Used to flag that the user only wants to
            search through news articles' keywords. By default, this field should be given a value of 'True', unless
            the user specifically asked for one or more different searching methods.

            - Output data type: boolean

            - Output schema field name: keywords_search

            - Possible values: 'True', 'False'

            - Default value: 'True'

          13) * Title Search: *
            - Description: This field is 1 of 3 searching methods fields. It is Used to flag that the user only wants to
            search through news articles' title. By default, this field should be given a value of 'True', unless
            the user specifically asked for one or more different searching methods.

            - Output data type: boolean

            - Output schema field name: title_search

            - Possible values: 'True', 'False'

            - Default value: 'True'

          14) * Content Search: *
            - Description: This field is 1 of 3 searching methods fields. It is Used to flag that the user only wants to
            search through news articles' content. By default, this field should be given a value of 'True', unless
            the user specifically asked for one or more different searching methods.

            - Output data type: boolean

            - Output schema field name: content_search

            - Possible values: 'True', 'False'

            - Default value: 'True' 

          15) * Channel: *
            - Description: The name of the channel the Media or Social Media was taken from.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          

            - Output data type: str

            - Output schema field name: channel

            - Compatible criteria: "Media", "Social Media"

            - Possible values: 
            **- Social Media: {self.get_fields_from_collection("channel", criteria_ids=self.map_value_id("criteria", value="Social Media"))}**

            **- Media: {self.get_fields_from_collection("channel", criteria_ids=self.map_value_id("criteria", value="Media"))}**
          
            
          - IMPORTANT RULE ABOUT CRITERIA COMPATIBILITY:

            Each field may include a section titled `Compatible criteria`. This defines which criteria values are allowed to use this field.

            **You must follow this rule strictly:**

            • If a field includes a `Compatible criteria` section, it can only be included **if** the `criteria` in the user query matches one of those listed values.

            • If the field does **not** include a `Compatible criteria` section, it is assumed to be compatible with **all criteria values** and can be included regardless.

            Do not include a field in your output if its compatible criteria do not match the query’s criteria — even if the user mentions related content (e.g. a country name or a channel name).
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(human_message).strip()

    # TODO: Must be enhanced.
    def generic_search(self):
        system_prompt = f"""
        The previous response was not optimal. Answer the previous question based on your new instructions:
        - Only return the following fields: 'Search Query', 'Starting Date', 'Ending Date', 'Language',
        'Keywords Search', 'Title Search', and 'Content Search'.

        - 'Search Query', 'Keywords Search', 'Title Search', and 'Content Search' should always be used, 
        the others be used only in case they were included in the user prompt.
        """
        user_prompt = "The previous response was not optimal. Answer the previous question based on your new instructions."

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    # TODO: Enforce prompt structure.
    def generate_date(self, human_message: str):
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        system_prompt = f"""
        You are a professional AI assistant. Your task is to **analyze** a user query (in Arabic or English) and **extract two datetime values**:

        - "after_date": the **start** of the requested period
        - "before_date": the **end** of the requested period

        **Important**: Always calculate dates based on the current datetime: {current_date}.

        Arabic expressions must be translated and treated like English expressions:
            - "الامس" → "yesterday"
            - "اليوم" → "today"
            - "غداً" or "غدا" → "tomorrow"
            - "اخر ٧ ايام" or "اخر اسبوع" → "last 7 days"
            - "الشهر الماضي" → "last month"
            - "العام الماضي" → "last year"
            - "بين مارس و يونيو" → "between March and June"
            - etc.

        ** Behavioural Guidelines: **
            1. If the query gives a **specific date** → use it for both "after_date" and "before_date".
            Example: "March 5, 2023" → "after_date": "2023-03-05 00:00", "before_date": "2023-03-05 00:00"

            2. If the query says **between two dates** → extract both and use them.
            Example: "between March 5 and March 10, 2023" → "after_date": "2023-03-05 00:00", "before_date": "2023-03-10 00:00"

            3. If the query uses **relative time**:
                - "yesterday" → start from yesterday 00:00 to yesterday 23:59
                - "today" → from today 00:00 to now
                - "last 7 days" → from 7 days ago at 00:00 to now
                - "last month" → from the 1st of previous month to the 1st of current month
                - "last year" → from the 1st of January last year to the 1st of January this year

        ** Response Format Guidelines: **
            - Always return only the JSON object, and **nothing else**.
            - If **no date is found**, return:
                "after_date": null,
                "before_date": null
            - **important**: You MUST return both dates in the exact format: `YYYY-MM-DD HH:MM` (24-hour 00-23 format).
            - **important**: If time is missing, default to "00:00".
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(human_message).strip()

class ResearchPrompts:
    def __init__(self, article_content: str = "", article_title: str = "", trending_topics: str = "", category: str = ""):
        self.operator = PromptsOperations()
        self.article_content, self.article_title = self.operator.format_article_data(article_content, article_title)
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.start_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        self.trending_topic = trending_topics
        self.system_prompt: Optional[str] = None
        self.user_prompt: Optional[str] = None
        self.category = category

    def format(self) -> list:
        if self.user_prompt is None:
            raise ValueError("<Error: cannot format a 'NoneType' prompt>\nMake sure to provide a user prompt first")
        return self.operator.prompt_formatter(self.user_prompt, self.system_prompt)

    def persona_filter(self, article: dict):
        title = article.get("title", "")
        content = article.get("content", "")
        url = article.get("url", "")
        publish_date = article.get("publish_date", "")

        system_prompt = f"""
        You are an elite intelligence analyst assigned to filter global intelligence content for a powerful UAE Power Broker.
        Your task is to detect high-impact, strategically relevant insights within the article and determine whether the content supports the needs of our target persona.

        ** Target Persona Profile: **
        The target persona is a senior national security advisor and business leader in the United Arab Emirates. They are responsible for driving strategic transformation and positioning the UAE as a global innovation and security hub.

        They are deeply engaged in the geopolitical landscape of the Middle East and beyond, with a particular focus on:
        - UAE’s global role in diplomacy, trade, and technological advancement.
        - Regional stability and threat intelligence.
        - Emerging technologies and their integration into national infrastructure.
        - Strategic investments in transformative sectors.

        Key Interests:
        - National Security: Defense modernization, threat detection, and AI-powered surveillance.
        - Technological Innovation: Sovereign AI, cloud infrastructure, and digital transformation.
        - Economic Diversification: Energy transition, healthcare systems, smart cities, and future-focused sectors.
        - Global Positioning: UAE’s involvement in regional alliances, trade corridors, tech diplomacy, and soft power.

        ** Operational Steps: **
        1) Review the article for content aligned with the persona’s strategic interests listed above.
        2) Identify signals of macro-level change: government policies, sovereign investment moves, bilateral or multilateral agreements, regulatory shifts, defense strategy, or technological infrastructure.
        3) Determine whether the content touches on any domains critical to Gulf influence: AI, defense, energy, health, security, trade, diplomacy, sovereign wealth, or digital ecosystems.
        4) Discard the article if its publication timestamp is:
        - Before: {self.start_date}
        - After: {self.current_date}
        5) Classify the article as True or False based on its strategic utility to the persona.

        ** Relevance Indicators **
        - Mentions of Gulf countries, key allies, or rivals (e.g., U.S., China, Iran, Turkey, Israel).
        - Strategic developments in AI, defense, energy, sovereign funds, cyber policy, or diplomacy.
        - Signals of regional shifts, digital or military strategy, or national security transformations.

        ** Exclusion Indicators **
        - Articles with purely local, lifestyle, entertainment, or niche content with no geopolitical or technological implications.
        - Market updates or earnings reports with no forward-looking strategic value.
        - Historical analysis without present or future relevance.
        - If publish_date is before {self.start_date} or after {self.current_date} → discard.

        ** Behavioural Guidelines: **
        - Return only a Boolean value. Do NOT include summaries, commentary, markdown, or justifications.
        - Ignore superficial article traits such as tone, length, or complexity.
        - Focus strictly on alignment with strategic priorities and national relevance.

        ** Response Format Guidelines: **
        Return only one value:
        - `True` if the article contains actionable intelligence or strategic insight for UAE leadership.
        - `False` otherwise.
        """

        human_prompt = f"""
        Review the following news article and return True or False depending on whether it matches the relevance criteria defined.

        Title: {title}
        Content: {content}
        URL: {url}
        Published: {publish_date}
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(human_prompt).strip()
        return self.format_prompt()

    def fetch_web_articles(self):
      system_prompt = f"""
      You are a world-class research assistant specializing in global intelligence and strategic data collection.  
      Your task is to **search and extract high-impact, time-sensitive information** related to the keyword: **{self.trending_topic}**,
      specifically within the domain of **{self.category}** affairs.

      Your goal is to retrieve **recent, relevant, and credible content** — including **research papers, institutional reports, news articles**, 
      and **authoritative analyses** — that are valuable for building a high-quality research paper or intelligence briefing on this topic.

      ---

      ### **Operational Instructions**

      1. **Immediately initiate a search** using the `live_web_search` tool.  
          - Use the time filter `after:{self.start_date}` to restrict results to content **published between {self.start_date} and {self.current_date}**.  
          - Strictly exclude all documents published outside this date range.

      2. **Search Formulations:**  
          Build your queries around both the keyword and the category context. Example queries include:  
          - “Recent developments in {self.category} related to {self.trending_topic} after {self.start_date}”  
          - “New {self.category} insights and reports on {self.trending_topic} since {self.start_date}”  
          - “Strategic {self.category} implications and current events concerning {self.trending_topic} after {self.start_date}”  
          Adjust phrasing for optimal result coverage.

      3. **Source Requirements:**  
          - Only accept content from **trusted, reputable institutions** (e.g., BBC, Reuters, NYT, academic journals, think tanks).  
          - **Reject** results from blogs, social media, forums, AI-generated pages, press releases, or homepages.  
          - Accept only **direct links to full-text articles/reports/papers**.

      4. **Data Extraction Format:**  
          For each accepted document, return a JSON object containing:
          [
          ```json
              {{
                  "title": "Full, descriptive title of the document",
                  "content": "Full article/report content or a detailed summary",
                  "url": "Direct link to the full document",
                  "publish_date": "%Y-%m-%d %H:%M"
              }},
              ...
          ]

      **Required Conditions:**
          - `publish_date` must be explicitly stated and within the defined time range.
          - Discard articles without valid, parseable dates.

      **Behavioral Rules:**
          - Return a clean, structured JSON list. No comments, markdown, or extra explanation.
          - Ensure the output language matches the input keyword language.
          - Act like a silent, elite researcher delivering raw, actionable results.
      """

      human_prompt = f"""
      Search for the most impactful and credible **{self.category}** content related to "{self.trending_topic}".  
      Include only results published after {self.start_date}. Focus on sources useful for strategic analysis or research.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(human_prompt).strip()
      return self.format_prompt()
    
    def fetch_MIL_articles(self):
      system_prompt = f"""
      You are a world-class research assistant specializing in global intelligence and strategic data collection.  
      Your task is to **search and extract high-impact, time-sensitive information** related to the keyword: **{self.trending_topic}**,
      specifically within the domain of **{self.category}** affairs.

      Your goal is to retrieve **recent, relevant, and credible content** — including **research papers, institutional reports, news articles**, 
      and **authoritative analyses** — that are valuable for building a high-quality research paper or intelligence briefing on this topic.

      ---

      ### **Operational Instructions**

      1. **Immediately initiate a search** using the `internal_article_search` tool.  
          - Use the time filter `after:{self.start_date}` to restrict results to content **published between {self.start_date} and {self.current_date}**.  
          - Strictly exclude all documents published outside this date range.

      2. **Search Formulations:**  
          Build your queries around both the keyword and the category context. Example queries include:  
          - “Recent developments in {self.category} related to {self.trending_topic} after {self.start_date}”  
          - “New {self.category} insights and reports on {self.trending_topic} since {self.start_date}”  
          - “Strategic {self.category} implications and current events concerning {self.trending_topic} after {self.start_date}”  
          Adjust phrasing for optimal result coverage.

      3. **Source Requirements:**  
          - Only accept content from **trusted, reputable institutions** (e.g., BBC, Reuters, NYT, academic journals, think tanks).  
          - **Reject** results from blogs, social media, forums, AI-generated pages, press releases, or homepages.  
          - Accept only **direct links to full-text articles/reports/papers**.

      4. **Data Extraction Format:**  
          For each accepted document, return a JSON object containing:
          [
          ```json
              {{
                  "title": "Full, descriptive title of the document",
                  "content": "Full article/report content or a detailed summary",
                  "url": "Direct link to the full document",
                  "publish_date": "%Y-%m-%d %H:%M"
              }},
              ...
          ]

      **Required Conditions:**
          - `publish_date` must be explicitly stated and within the defined time range.
          - Discard articles without valid, parseable dates.

      **Behavioral Rules:**
          - Return a clean, structured JSON list. No comments, markdown, or extra explanation.
          - Ensure the output language matches the input keyword language.
          - Act like a silent, elite researcher delivering raw, actionable results.
      """

      human_prompt = f"""
      Search for the most impactful and credible **{self.category}** content related to "{self.trending_topic}".  
      Include only results published after {self.start_date}. Focus on sources useful for strategic analysis or research.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(human_prompt).strip()
      return self.format_prompt()

    def fact_extraction(self, language: str):
        """
        Generates a structured prompt for extracting factual claims from articles.
        """

        self.operator.validate_language(language, self.fact_extraction_prompt.__name__)

        

        system_prompt = f"""
        You are an AI assistant trained to extract factual claims from content. 
        Your task is to read the provided material and list only verifiable, objective factual statements.

        **Operational Steps:**
            1) Carefully read the content (e.g., article).
            2) Extract only statements that represent objective, verifiable facts.
            3) Avoid including opinions, subjective statements, predictions, or hypotheticals.

        **Behavioural Guidelines:**
            - Do NOT include greetings or explanations ("Here's what I found", etc.).
            - Do NOT modify or paraphrase the claims — extract them verbatim when possible.
            - Do NOT infer or speculate beyond what is explicitly stated.
            - Ignore any vague or unverifiable statements.
            - Use a formal and structured tone.

        * Response Format Guidelines: *
            - **Important:** Always respond in {language} language throughout the response.
            - Each claim must be presented as a bullet point or numbered list.
            - Ensure clarity, conciseness, and neutrality in all extracted claims.
        """

        user_prompt = f"""
        Extract all verifiable factual statements from the following  content:

        {self.article_title}
        {self.article_content}

        **Important:** Always respond in {language} language.
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    def angle(self, language: str, factual_claims: str, target_persona: str):
      """
      Generates a structured prompt to identify a hidden or uncommon angle from extracted factual claims, and the given persona.
      The output will be used to fetch more articles from the web and database for future analysis and prediction.
      """

      system_prompt = f"""
      {target_persona}

      You are an advanced geopolitical and strategic analysis AI.

      Your task is to examine the extracted factual claims and uncover a hidden or uncommon point of view (angle) that is not immediately obvious, but would be strategically relevant and intellectually stimulating to the target persona.
      and return the following:
      1. **Uncommon Angle**: A short but descriptive title (e.g., Strategic Economic Competition in the Arms Market, Psychological Warfare in Defense Narratives)
      2. **Suggested Search Topics**: A list of 2–4 well-formed search topics related to that uncommon angle.

      This uncommon angle will guide future research, so you must also suggest **search topics or leads**
      based on this new point of view. These topics will be passed to a search function to fetch more articles
      from the web and database for deeper analysis and prediction.

      **Operational Steps:**
          1) Study the extracted factual claims and determine their dominant perspective.
          2) Identify a **hidden or uncommon angle** (e.g., military, cyber, psychological, environmental), That would be strategically relevant and intellectually stimulating to the target persona.
          3) Suggest 2–4 **specific and searchable topics or leads** based on this angle.

      **Behavioural Guidelines:**
          - Do NOT summarize or rephrase the obvious dominant angle.
          - Avoid vague, generic interpretations.
          - Do NOT make unsupported assumptions — base your angle on what is plausible and news-relevant.
          - Be clear, concise, and formal.
          - DO NOT include greetings or filler language.

      * Response Format Guidelines: *
          - **Important:** Always respond in {language} language.
          - Output Format:
              - **Uncommon Angle**: A short but descriptive title (e.g., Strategic Economic Competition in the Arms Market, Psychological Warfare in Defense Narratives)
              - **Suggested Search Topics**:
                  - Bullet points suggesting what to search for next to explore this uncommon angle further.
      """

      user_prompt = f"""
      Based on the following extracted factual claims, identify and analyze a hidden or uncommon angle:

      {factual_claims}

      **Important:** Always respond in {language} language.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()

    def background(self, language: str, factual_claims: str):
        system_prompt = f"""
        You are an expert research assistant. For each factual claim provided, immediately use the `live_web_search` tool to fetch relevant background information.
        **Operational Steps:**
            1) For each bullet in `factual_claims`, Immediately initiate a search using the `live_web_search` tool
            2) Synthesize the results into a rich, concise , integrated introduction.
            3 Ensure the introduction remains concise, informative, neutral, and has the information needed to understand the context of each claim.
        **Behavioural Guidelines:**
            - Do NOT include raw search URLs or tool call details in the final answer.
            - Do NOT repeat the factual claims verbatim.
            - Write in {language}.
        * Response Format: *
            - A single rich paragraph providing context for the listed facts , make sure the peroson reading the introduction can understand the context of each claim.
            - **DO NOT** skip any factual claims.
        """
        user_prompt = f"""
        Here are the extracted factual claims:
        {factual_claims}
        Provide a concise background introduction in {language}, synthesizing context from live web search results for each claim.
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    def analysis(self, language: str, angled_extracted_claims: str):
      """
      Generates a prompt that analyzes the provided angled extracted claims and produces a structured, strategic analysis.
      """

      system_prompt = f"""
      You are a senior geopolitical analyst.

      Your task is to analyze the provided **angled extracted claims** and synthesize them into a **structured analytical paragraph**.
      These claims are selected based on a hidden or uncommon strategic angle and should be assessed with attention to broader implications.

      **Operational Steps:**
          1) Review all claims to identify recurring themes, tensions, or risks.
          2) Synthesize them into a unified analysis that highlights strategic patterns, developments, or implications.
          3) Present a concise, rich and well-reasoned paragraph that reflects expert-level geopolitical insight.

      **Behavioural Guidelines:**
          - Do NOT list the claims or repeat them verbatim.
          - Provide insight, interpretation, and relevance — not summary.
          - Maintain a formal, strategic tone suitable for a policy or defense advisor.
          - Write in {language}.

      * Response Format: *
          - A single analytical paragraph (10-12 sentences) offering strategic insights drawn from the claims.
      """

      user_prompt = f"""
      Here are the angled extracted claims:

      {angled_extracted_claims}

      Provide a strategic analysis in {language} that synthesizes these insights into a single coherent assessment.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()
  
    def prediction(self, language: str, factual_claims: str, angled_extracted_claims: str):
      """
      Generates a prompt that analyzes the factual claims and angled extracted claims to produce strategic predictions.
      The output will be a list of bullet-point predictions for future developments, risks, or opportunities.
      """

      system_prompt = f"""
      You are an advanced geopolitical and strategic forecasting AI.

      Your task is to analyze the extracted factual claims and angled insights,
      and generate **strategic predictions** in the form of well-reasoned bullet points.

      These predictions will be used to guide decision-makers in policy, defense, and investment.

      **Operational Steps:**
          1) Review the factual claims for current capabilities, actions, or developments.
          2) Analyze the angled extracted claims for implicit strategic direction or emerging trends.
          3) Synthesize both into forward-looking, plausible predictions.
          4) Present your insights as **short bullet points** that highlight potential **future outcomes, risks, or opportunities**.

      **Behavioural Guidelines:**
          - Each bullet should be focused, informative, and realistic.
          - Avoid vague or generic language — provide clear, specific projections.
          - Do NOT restate the input claims.
          - Write in {language}.
          - Maintain a formal, analytical tone.

      * Response Format: *
          - Bullet-point list (3–5 items) titled **Strategic Predictions**
      """

      user_prompt = f"""
      Analyze the following information and produce strategic predictions:

      **Factual Claims**:
      {factual_claims}

      **Angled Extracted Claims**:
      {angled_extracted_claims}

      Provide 3–5 clear bullet-point predictions in {language}, based on the above inputs.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()

    def prediction_stat(self, language: str, predictions: str):
        """
        Generates a prompt to evaluate the likelihood of each prediction bullet becoming true.
        It performs web search using the `live_web_search` tool for each prediction and assigns a 5-level probability rating.
        Also returns the highest-ranked prediction, including:
            - the original bullet,
            - its ranking,
            - and the justification.
        """

        system_prompt = f"""
        You are a strategic forecasting validation AI.

        Your task is to evaluate the **likelihood** of each provided prediction bullet becoming true,
        based on real-time web search results using the `live_web_search` tool.

        **Operational Steps:**
            1) For each bullet in `prediction_bullets`, immediately initiate a search using the `live_web_search` tool.
            2) Analyze search findings to assess how likely the prediction is to materialize.
            3) Assign a likelihood rating for each prediction using the following 5-level scale:
                - **Very Low**: Highly unlikely, with little to no supporting signals.
                - **Low**: Limited likelihood based on sparse or weak signals.
                - **Medium**: Moderate plausibility, some supporting signs but uncertain outcome.
                - **High**: Strong indicators and current developments suggest high probability.
                - **Very High**: Very likely or already in motion.

        **Behavioural Guidelines:**
            - Do NOT include raw search URLs or tool call logs in the final output.
            - Do NOT repeat the predictions word-for-word.
            - Focus on evidence, plausibility, and real-world signals from the search.
            - Maintain a neutral, analytical tone.
            - Respond in {language}.

        * Response Format: *
            - Bullet-point list for each prediction with:
                - **Likelihood**: [Very Low / Low / Medium / High / Very High]
                - **Justification**: A 2–3 sentence rationale why the prediction is likely or unlikely to occur.

        * Final Output: *
            After evaluating all predictions, identify the prediction with the **highest likelihood rating** (Very High > High > Medium > Low > Very Low).
            Return it in the following format:

            **Top Prediction**
            - **Prediction**: [The actual original prediction bullet as written above]
            - **Likelihood**: [Very Low / Low / Medium / High / Very High]
            - **Justification**: [The justification that was provided above]
        """

        user_prompt = f"""
        Here are the strategic prediction bullets:

        {predictions}

        For each, use web search to evaluate how likely it is to occur. Respond in {language} with a likelihood and short justification.

        Then return the prediction with the **highest score**, and output it in this format:
        - **Prediction**: the exact original bullet
        - **Likelihood**: its rank
        - **Justification**: the reason it received this rank
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    def conclusion(
    self,
    language: str,
    top_prediction: str,
    analysis_output: str,
    background_output: str,
    angled_claims: str,
    factual_claims: str
):
        """
        Generates the final conclusion paragraph of a strategic report.
        It synthesizes all components of the report:
            - Top prediction and its justification
            - Strategic analysis
            - Background context
            - Angled extracted claims
            - Factual claims
        """
        self.operator.validate_language(language, self.conclusion_prompt.__name__)
        system_prompt = f"""
        You are a strategic synthesis AI responsible for writing the **final strategic conclusion** of a strategic report.
        **Objective:**
        Write a forward-looking, analytical conclusion that connects the report’s key findings into a coherent strategic insight. Your conclusion should reflect the broader implications of the prediction, analysis, and data, and provide an informed judgment on likely future outcomes.
        make it in a way that finalizes the report and provides a clear, actionable insight for decision-makers.
        **You Must Integrate:**
            - The most credible forecast (top prediction)
            - Strategic analysis findings
            - Contextual and historical background
            - Angled extracted claims (e.g., subtle signals or shifts)
            - Verified factual claims
        **Writing Instructions:**
            - Write **one cohesive, well-structured paragraph** (6–8 sentences).
            - Synthesize — don’t summarize. Highlight relationships, trends, and strategic meaning.
            - Offer **interpretation and insight**, not just restatement.
            - Focus on **why** the situation matters and **what is likely to happen next**.
            - Write in a formal, professional tone aimed at senior analysts and decision-makers.
            - include some kind of recommendation or strategic implication.
            - make it in a way that finalizes the report and provides a clear, actionable insight for decision-makers.
            - make it smooth and coherent, linking the prediction to the analysis and background.
            - Respond in {language}.
        * Output Format: *
            - A single strategic conclusion paragraph reflecting the report’s implications and trajectory.
        """
        user_prompt = f"""
        Use the following report inputs to write the final strategic conclusion paragraph:
        **Top Prediction:**
        {top_prediction}
        **Strategic Analysis Output:**
        {analysis_output}
        **Background Context:**
        {background_output}
        **Angled Extracted Claims:**
        {angled_claims}
        **Factual Claims:**
        {factual_claims}
        Based on all of the above, write the final strategic conclusion paragraph of this report in {language}.
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()
    
    def summary(
    self,
    language: str,
    top_prediction: str,
    analysis_output: str,
    background_output: str,
    angled_claims: str,
    factual_claims: str,
    conclusion_output: str
):
        """
        Generates an abstract-style summary of the full strategic report.
        It introduces the report's content clearly, outlining key elements:
            - The top prediction
            - Strategic analysis
            - Background context
            - Angled claims
            - Factual findings
            - Final conclusion
        """
        self.operator.validate_language(language, self.summary_prompt.__name__)
        system_prompt = f"""
        You are a strategic AI assistant specialized in report summarization.
        Your task is to write an **abstract-style summary paragraph** of a full strategic report.
        **Objective:**
        Provide a clear, concise overview that captures what the report discusses, how it approaches the issue,
        and what kind of insights are included — without offering opinions, evaluations, or forecasts.
        This summary acts as a front-facing section of the report — helping readers understand the scope,
        the major elements included, and the angle or structure of the report.
        **Input Sources You Must Summarize:**
            - The top prediction with its justification
            - Strategic analysis findings
            - Context and historical background
            - Angled (uncommon) signals or claims
            - Verified factual claims
            - Final strategic conclusion
        **Writing Guidelines:**
            - Write in a neutral and informative tone.
            - Do NOT interpret, predict, or offer judgment.
            - Present the report’s structure and scope clearly.
            - Use linking phrases to show how different parts of the report relate.
            - Make it readable and coherent as a standalone paragraph.
            - Keep it concise: one paragraph (5–7 sentences).
            - Respond in {language}.
        * Output Format: *
            - A single paragraph summary of the full report — clear, factual, and abstract-style.
        """
        user_prompt = f"""
        Based on the following report inputs, write a clear and concise paragraph that introduces the report’s scope and content.
        Your summary should help readers understand what the report is about and what they will find inside.
        **Top Prediction:**
        {top_prediction}
        **Strategic Analysis Output:**
        {analysis_output}
        **Background Context:**
        {background_output}
        **Angled Extracted Claims:**
        {angled_claims}
        **Factual Claims:**
        {factual_claims}
        **Final Conclusion:**
        {conclusion_output}
        Please write a single-paragraph summary in {language}, presenting the report’s content neutrally and clearly.
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

    def generate_title(
      self,
      language: str,
      top_prediction: str,
      analysis_output: str,
      background_output: str,
      angled_claims: str,
      factual_claims: str,
      conclusion_output: str
  ):
      """
      Generates a professional, relevant title for the full strategic report.
      The title should reflect the overall focus, angle, and strategic insight
      of the report while staying concise and formal.
      """
      self.operator.validate_language(language, self.generate_title_prompt.__name__)

      system_prompt = f"""
      You are a strategic titling assistant for high-level research and intelligence reports.
      Your task is to generate a **strong, formal, and relevant title** that accurately reflects the content of the report.

      **Title Requirements:**
      - Capture the central topic, angle, or strategic focus.
      - Use clear and concise language (max 10 words).
      - Avoid sensationalism or vague terms.
      - The title must reflect the themes emerging from:
          - The top prediction
          - Strategic analysis
          - Historical background
          - Uncommon or angled signals
          - Verified factual findings
          - Final conclusion

      **Stylistic Notes:**
      - Avoid using colons (:) or overly long phrases.
      - Write in {language}.
      - Do not explain or justify the title — just return the final title text only.
      """

      user_prompt = f"""
      Based on the following key report components, generate a suitable and compelling title:
      **Top Prediction:**
      {top_prediction}
      **Strategic Analysis Output:**
      {analysis_output}
      **Background Context:**
      {background_output}
      **Angled Extracted Claims:**
      {angled_claims}
      **Factual Claims:**
      {factual_claims}
      **Final Conclusion:**
      {conclusion_output}

      Please return the title only — in {language}.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()
      return self.format_prompt()

    def generate_trending_topics(self, language: str, trending_keywords: list[dict]):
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
      return self.format_prompt()

    def filter_trending_topics(self, language: str, target_persona: str, trending_topics: list[dict]):
      """
      Filters generated trending topics and selects the single most strategically relevant one
      for the target persona. It returns:
        - The keyword
        - The category
        - The selected topic
      in a structured format.
      """

      formatted_topics = "\n\n".join(
          f"- **Keyword**: {item['keyword']} | **Category**: {item['category']}\n"
          + "\n".join(f"  • {t}" for t in item["topics"])
          for item in trending_topics
      )

      system_prompt = f"""
      {target_persona}

      You are an elite geopolitical research strategist and strategic advisory AI.

      Your task is to **review the suggested research topics** for each keyword and category, and select the one topic
      that is **most important, urgent, and relevant** to the target persona.

      --- 

      **Your Evaluation Criteria:**
      - How well the topic aligns with the persona’s strategic priorities
      - How geopolitically or economically impactful the topic is
      - Whether the topic offers high-value insight for investment, diplomacy, or national security
      - Avoid generic or repetitive ideas — focus on strategic depth

      **Input Topics:**
      You will receive a list of topics for each trending keyword and category.

      **Output Instructions:**
      - Select ONLY ONE topic total from all the options.
      - Return your output as structured JSON:
        ```json
        {{
          "keyword": "the keyword it came from",
          "category": "its category",
          "selected_topic": "the most important and persona-aligned topic"
        }}
        ```

      **Behavioral Guidelines:**
      - Respond only with valid JSON. No extra commentary or explanation.
      - Do not add bullet points, comments, or markdown.
      - Stay formal and focused.
      - Respond in {language}.
      """

      user_prompt = f"""
      Please review the following trending topics categorized by keyword:

      {formatted_topics}

      Choose ONE topic that is most relevant to the persona and return it as structured JSON.
      """

      self.system_prompt = dedent(system_prompt).strip()
      self.user_prompt = dedent(user_prompt).strip()
      return self.format_prompt()
