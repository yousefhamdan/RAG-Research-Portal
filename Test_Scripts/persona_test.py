import asyncio
from textwrap import dedent
from ai_ops.chains import GenericChain , ToolsChain

class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")

class PersonaFilterPrompt:
    def __init__(self, start_date: str, current_date: str):
        self.start_date = start_date
        self.current_date = current_date

    def build_prompt(self, article: dict):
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
        5) Classify the article as relevant based on its strategic utility to the persona.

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
        - Do NOT include summaries, commentary, markdown, or justifications.
        - Ignore superficial article traits such as tone, length, or complexity.
        - Focus strictly on alignment with strategic priorities and national relevance.

        ** Response Format Guidelines: **
        If the article is relevant, return it as a dictionary in the following format:

        {{
            "title": "ARTICLE_TITLE",
            "content": "ARTICLE_CONTENT",
            "url": "ARTICLE_URL",
            "publish_date": "YYYY-MM-DD HH:MM"
        }}

        If the article is not relevant, return nothing at all — do not return `False`, comments, or any other placeholder, dont return empty lists or objects.

        If you are reviewing multiple articles, return only the ones that are relevant, in a JSON list format like this:

        [
        {{ ... }},
        {{ ... }}
        ]

        This response will be passed as input to another prompt, so formatting must be clean JSON. Do not include any explanation, commentary, or extra text.
        """

        human_prompt = f"""
        Review the following news article and return only if it matches the relevance criteria defined.

        Title: {title}
        Content: {content}
        URL: {url}
        Published: {publish_date}
        """
        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(human_prompt).strip()
        return self.format_prompt()
    
    def format_prompt(self) -> dict:
        return {
            "system_prompt": self.system_prompt,
            "user_prompt": self.user_prompt
        }

async def main():
    articles = [
    {
        "title": "Innovating Defense: Generative AI's Role in Military Evolution | Article",
        "content": "The integration of AI in military operations necessitates reforms in military education and training. This includes incorporating interdisciplinary studies that blend technology with ethics, philosophy, and military strategy, thus preparing Soldiers and commanders for AI-augmented warfare. The U.S. Army is pivoting towards merging the two cultures by cultivating data-competent leaders who won’t have to rely on analysts to garner insights. By the end of this revolution, the world will surely be changed forever.",
        "url": "https://www.army.mil/article/286707/innovating_defense_generative_ais_role_in_military_evolution",
        "publish_date": "2025-07-09 00:00"
    },
    {
        "title": "Innovating Defense: Generative AI's Role in Military Evolution | Article",
        "content": "The integration of AI in military operations necessitates reforms in military education and training. This includes incorporating interdisciplinary studies that blend technology with ethics, philosophy, and military strategy, thus preparing Soldiers and commanders for AI-augmented warfare. The U.S. Army is pivoting towards merging the two cultures by cultivating data-competent leaders who won’t have to rely on analysts to garner insights. Generative AI stands as a pivotal development, reshaping traditional methodologies and introducing new dimensions in strategy and tactics. Its ability to process vast amounts of data, generate predictive models, and aid in decision-making processes not only enhances operational efficiency but also presents unique challenges in terms of ethical deployment and integration into established military structures.",
        "url": "https://www.army.mil/article/286707/innovating_defense_generative_ais_role_in_military_evolution",
        "publish_date": "2025-07-11 10:00"
    },
    {
        "title": "Artificial Intelligence (AI) in Military Market 2025-2030",
        "content": "Investments and collaborations between defense agencies and technology companies are accelerating innovation in military AI applications, expanding the sector’s capabilities and reach. Together, these factors highlight AI’s growing importance in defense, offering militaries enhanced efficiency, resilience, and tactical advantage in an evolving security landscape.",
        "url": "https://www.globenewswire.com/news-release/2025/06/27/3106390/0/en/Artificial-Intelligence-AI-in-Military-Market-2025-2030-Investment-Opportunities-in-Surveillance-Intelligence-Cybersecurity-Electronic-Warfare-and-Autonomous-Systems.html",
        "publish_date": "2025-07-15 09:00"
    },
    {
        "title": "Military Applications of Artificial Intelligence - RAND",
        "content": "A steady increase in the integration of AI in military systems is likely, with the United States facing significant international competition. The development of military AI presents a range of risks that need to be addressed. The U.S. public generally supports continued investment in military AI. The authors recommend that Air Force, Joint Staff, and other Department of Defense leaders work with the State Department to seek greater technical cooperation and policy alignment with allies and partners, while also exploring confidence-building and risk-reduction measures with China.",
        "url": "https://www.rand.org/pubs/research_reports/RR3139-1.html",
        "publish_date": "2025-07-12 14:00"
    },
    {
        "title": "Artificial Eyes: Generative AI in China's Military Intelligence",
        "content": "The People’s Liberation Army (PLA) has demonstrated clear interest in using generative artificial intelligence (AI) to support intelligence work, has designed methods and systems that apply generative AI to intelligence tasks, and has likely procured generative AI for intelligence purposes. Both the PLA and China’s defense industry have very likely adapted foreign and domestic large language models (LLMs) to develop specialized models that can effectively carry out intelligence tasks.",
        "url": "https://www.recordedfuture.com/research/artificial-eyes-generative-ai-chinas-military-intelligence",
        "publish_date": "2025-07-13 11:00"
    },
    {
        "title": "ماليزيا تُلزم الشركات بتصاريح لتصدير الرقائق الأميركية المتطورة",
        "content": "قررت ماليزيا إلزام الشركات بالحصول على تصاريح لتصدير وإعادة شحن شرائح الذكاء الاصطناعي الأميركية المتطورة، في خطوة تستهدف عمليات إعادة التصدير إلى الصين. ... وتدخل هذه السياسة حيّز التنفيذ فوراً.",
        "url": "https://asharqbusiness.com/technology/89871/%D9%85%D8%A7%D9%84%D9%8A%D8%B2%D9%8A%D8%A7-%D8%AA%D9%84%D8%B2%D9%85-%D8%A7%D9%84%D8%B4%D8%B1%D9%83%D8%A7%D8%AA-%D8%A8%D8%AA%D8%B5%D8%A7%D8%B1%D9%8A%D8%AD-%D9%84%D8%AA%D8%B5%D8%AF%D9%8A%D8%B1-%D8%A7%D9%84%D8%B1%D9%82%D8%A7%D8%A6%D9%82-%D8%A7%D9%84%D8%A3%D9%85%D9%8A%D8%B1%D9%83%D9%8A%D8%A9/",
        "publish_date": "2025-07-14 03:51"
    },
    {
        "title": "إنفيديا: الجيش الصيني لن يعتمد على رقائقنا بسبب إمكانية تقييدها",
        "content": "قال الرئيس التنفيذي لشركة إنفيديا إن الجيش الصيني سيتجنب استخدام التكنولوجيا الأميركية بسبب المخاطر المرتبطة بإمكانية تقييدها، مؤكدًا أن الحكومة الأميركية لا داعي لأن تقلق من استخدام منتجات الشركة عسكريًا. ...",
        "url": "https://asharqbusiness.com/technology/89851/%D8%A5%D9%86%D9%81%D9%8A%D8%AF%D9%8A%D8%A7-%D8%A7%D9%84%D8%B5%D9%8A%D9%86-%D9%84%D9%86-%D8%AA%D8%B9%D8%AA%D9%85%D8%AF-%D8%B9%D9%84%D9%89-%D8%B1%D9%82%D8%A7%D8%A6%D9%82%D9%86%D8%A7-%D8%A8%D8%B3%D8%A8%D8%A8-%D8%A5%D9%85%D9%83%D8%A7%D9%86%D9%8A%D8%A9-%D8%AA%D9%82%D9%8A%D9%8A%D8%AF%D9%87%D8%A7/",
        "publish_date": "2025-07-13 20:13"
    },
    {
        "title": "أمثلة لاستخدام الذكاء الاصطناعي في المجالات الطبية",
        "content": "يُحدث الذكاء الاصطناعي ثورة في الرعاية الصحية، من التشخيص الدقيق إلى خطط العلاج الشخصية وتحليل الصور الطبية. كما يساهم في تسريع اكتشاف الأدوية، وتحسين الإدارة، ودعم القرارات الطبية، مع التأكيد على أن دوره تكاملي مع الأطباء وليس بديلاً عنهم.",
        "url": "https://aawsat.com/%D8%AA%D9%83%D9%86%D9%88%D9%84%D9%88%D8%AC%D9%8A%D8%A7/5164328-7-%D8%A3%D9%85%D8%AB%D9%84%D8%A9-%D9%84%D8%A7%D8%B3%D8%AA%D8%AE%D8%AF%D8%A7%D9%85-%D8%A7%D9%84%D8%B0%D9%83%D8%A7%D8%A1-%D8%A7%D9%84%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A-%D9%81%D9%8A-%D8%A7%D9%84%D9%85%D8%AC%D8%A7%D9%84%D8%A7%D8%AA-%D8%A7%D9%84%D8%B7%D8%A8%D9%8A%D8%A9",
        "publish_date": "2025-07-13 17:13"
    },
    {
        "title": "ما أفضل تطبيقات الذكاء الاصطناعي على الهواتف الذكية؟",
        "content": "تستعرض هذه المقالة أبرز تطبيقات الذكاء الاصطناعي للهواتف الذكية مثل ChatGPT، Claude، Lensa، Microsoft Copilot، وPerplexity AI، موضحة كيفية تحسين الإنتاجية، التعليم، وتحرير الصور والفيديو، مع التنبيه إلى أهمية التدقيق في المحتوى المنتج.",
        "url": "https://aawsat.com/%D8%AA%D9%83%D9%86%D9%88%D9%84%D9%88%D8%AC%D9%8A%D8%A7/5164342-%D9%85%D8%A7-%D8%A3%D9%81%D8%B6%D9%84-%D8%AA%D8%B7%D8%A8%D9%8A%D9%82%D8%A7%D8%AA-%D8%A7%D9%84%D8%B0%D9%83%D8%A7%D8%A1-%D8%A7%D9%84%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A-%D8%B9%D9%84%D9%89-%D8%A7%D9%84%D9%87%D9%88%D8%A7%D8%AA%D9%81-%D8%A7%D9%84%D8%B0%D9%83%D9%8A%D8%A9%D8%9F",
        "publish_date": "2025-07-13 17:48"
    },
    {
        "title": "تحولات الذكاء الاصطناعي: مخاطر وفوائد هذه التقنية سريعة التطور",
        "content": "تستعرض المقالة تطور الذكاء الاصطناعي من خمسينات القرن الماضي حتى الآن، مع تسليط الضوء على المخاطر المحتملة مثل فقدان الوظائف، المعلومات المضللة، وانعدام الشفافية، مشددة على أهمية الموازنة بين الأتمتة والتفاعل البشري لحماية مستقبل المجتمعات.",
        "url": "https://aawsat.com/%D8%AA%D9%83%D9%86%D9%88%D9%84%D9%88%D8%AC%D9%8A%D8%A7/5164280-%D8%AA%D8%AD%D9%88%D9%84%D8%A7%D8%AA-%D8%A7%D9%84%D8%B0%D9%83%D8%A7%D8%A1-%D8%A7%D9%84%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A-%D9%85%D8%AE%D8%A7%D8%B7%D8%B1-%D9%88%D9%81%D9%88%D8%A7%D8%A6%D8%AF-%D9%87%D8%B0%D9%87-%D8%A7%D9%84%D8%AA%D9%82%D9%86%D9%8A%D8%A9-%D8%B3%D8%B1%D9%8A%D8%B9%D8%A9-%D8%A7%D9%84%D8%AA%D8%B7%D9%88%D8%B1",
        "publish_date": "2025-07-13 14:45"
    }
]


    prompt_builder = PersonaFilterPrompt(start_date="2025-07-08", current_date="2025-07-15")
    chain = ToolsChain()

    for i, article in enumerate(articles, start=1):
        prompt = prompt_builder.build_prompt(article)
        response = await chain.send_prompt(
            prompt=[
                {"role": "system", "content": prompt["system_prompt"]},
                {"role": "user", "content": prompt["user_prompt"]}
            ],
            log=False
        )
        print(f"\n==== ARTICLE #{i} ====")
        print("Result:", response)


if __name__ == "__main__":
    asyncio.run(main())
