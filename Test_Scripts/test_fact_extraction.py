import asyncio
from textwrap import dedent
from ai_ops.chains import GenericChain, ToolsChain

class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")

class FactExtractionPrompts:
    def __init__(self, article_title, article_content, url=None, publish_date=None):
        self.article_title = article_title
        self.article_content = article_content
        self.url = url
        self.publish_date = publish_date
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
        Extract all verifiable factual statements from the following article:

        Title: {self.article_title}
        URL: {self.url}
        Published: {self.publish_date}

        Content:
        {self.article_content}

        **Important:** Always respond in {language} language.
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()
        return self.system_prompt, self.user_prompt

async def main():
    articles = [
  {
    "title": "دور الذكاء الاصطناعي في حرب غزة: بين الاستخدامات العسكرية ... - وصل",
    "content": "من زاوية أخرى، أظهرت هذه الفضيحة أيضًا مدى تغلغل التفكير العسكري في رؤية الشركات التقنية للمستقبل. فخلال الحرب، غيّرت كبرى شركات AI سياساتها الأخلاقية لتفتح الباب أمام الاستخدام العسكري: OpenAI أزالت حظرًا صريحًا كان موجودًا على استخدام خدماتها في أغراض حربية، وGoogle بدورها حذفت من ميثاق أخلاقياتها في 1445هـ (فبراير 2025م) عبارة تمنع استخدام الذكاء الاصطناعي في المراقبة أو تطوير الأسلحة. أي أننا أمام حالة تطبيع متزايد لفكرة أن تقنيات الذكاء الاصطناعي ستكون أدوات في أيدي الجيوش وأجهزة الأمن. [...] يثير استخدام الذكاء الاصطناعي في ساحات القتال – لا سيما في نزاع غير متكافئ كالحرب على غزة – أسئلة أخلاقية وقانونية معقدة. فالتكنولوجيا التي يُروّج لها بأنها تساهم في “جعل الاستهداف أكثر دقة وفعالية”، قد تتحول إلى سلاح ذو حدين: إما أن تقلل الأضرار الجانبية بفضل الدقة المحسّنة، أو تفاقمها إذا ما اعتمد عليها عميانًا رغم ما يشوبها من قصور. نناقش هنا ثلاثة محاور أساسية: انتهاكات القانون الدولي الإنساني، مسألة المسؤولية عن القرارات الخوارزمية القاتلة، وجدلية حياد التكنولوجيا. [...] شهدت الصراعات العسكرية الحديثة تصاعدًا غير مسبوق في دور تقنيات الذكاء الاصطناعي (AI) ضمن العمليات الحربية. خلال العدوان الإسرائيلي الأخير على غزة، برزت هذه التقنيات كـ“عامل تغيير قواعد اللعبة” وفقًا لوصف الجيش “الإسرائيلي”، حيث ساعدت في تتبع واستهداف خصومه بوتيرة أسرع من أي وقت مضى. في المقابل، ارتفعت أعداد الضحايا المدنيين بشكل كبير بالتزامن مع هذا الاعتماد على الخوارزميات، مما أثار مخاوف جدّية من أن تكون الأدوات الرقمية قد ساهمت في وفيات الأبرياء عبر قرارات استهداف خاطئة.",
    "url": "https://wasl.news/%D8%AF%D9%88%D8%B1-%D8%A7%D9%84%D8%B0%D9%83%D8%A7%D8%A1-%D8%A7%D9%84%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A-%D9%81%D9%8A-%D8%AD%D8%B1%D8%A8-%D8%BA%D8%B2%D8%A9-%D8%A8%D9%8A%D9%86-%D8%A7%D9%84%D8%A7/",
    "publish_date": "2025-07-09 00:00"
  },
  {
    "title": "من يمتلك هذا المزيج العسكري في الحروب الحديثة سيتفوّق - الجزيرة نت",
    "content": "أما التقنية الأخرى فكانت نظام استهداف مدعومًا بالذكاء الاصطناعي مُدرّبًا على تحديد هوية القاذفات الروسية بناءً على عمليات مسح ثلاثية الأبعاد للطائرات، وتحليل أنماط الطيران بالزمن الحقيقي، وتوفير توصيات فورية للضباط حول الأولويات في الاستهداف. هذا التحول يطرح أسئلة فلسفية وأخلاقية حول مسؤولية البشر عن القرارات القاتلة التي تتخذها الخوارزميات، وإشكالية حياد التكنولوجيا في النزاعات المعاصرة، خاصة مع تصاعد وتيرة الحروب المدفوعة بالذكاء الاصطناعي.",
    "url": "https://www.aljazeera.net/politics/2025/7/10/%D8%A7%D9%84%D8%AD%D8%B1%D9%88%D8%A8-%D8%A7%D9%84%D8%AD%D8%AF%D9%8A%D8%AB%D8%A9-%D8%AA%D8%BA%D9%8A%D8%B1%D8%AA-%D9%88%D9%85%D9%86-%D9%8A%D9%85%D8%AA%D9%84%D9%83-%D9%87%D8%B0%D8%A7",
    "publish_date": "2025-07-10 09:45"
  },
  {
    "title": "عندما تتحوّل الحرب إلى منتجٍ تقنيّ | حكاية ما انحكت | SyriaUntold",
    "content": "ورغم ذلك، فإنّ الوعود المطروحة بشأن أنظمة الذكاء الاصطناعيّ العسكرية خياليّة. فالادعاءات بأنّ الذكاء الاصطناعيّ سيُساعد على حسم الحروب بسرعة، وأنّ الحرب هي مجرد مسألة خوارزميات، تُخفي وراءها معضلات فلسفية وأخلاقية عميقة. إذ أنّ نقل القرار القاتل إلى الآلة يطرح إشكالية المسؤولية والضمير، ويكشف هشاشة ادعاءات الحياد التكنولوجي، ويعيد طرح سؤال أساسي: من المسؤول؟ الإنسان أم الخوارزمية؟",
    "url": "https://syriauntold.com/2025/07/11/%D8%A7%D9%84%D8%B0%D9%83%D8%A7%D8%A1-%D8%A7%D9%84%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A-%D8%A7%D9%84%D8%B9%D8%B3%D9%83%D8%B1%D9%8A/",
    "publish_date": "2025-07-11 14:18"
  }
]

    

    chain = GenericChain()
    results = []

    for idx, article in enumerate(articles, 1):
        title = article["title"]
        content = article["content"]
        url = article["url"]
        publish_date = article["publish_date"]

        prompt_obj = FactExtractionPrompts(title, content, url, publish_date)
        system_prompt, user_prompt = prompt_obj.fact_extraction_prompt(language="Arabic")

        response = await chain.send_prompt(
            prompt=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            log=False
        )

        results.append({
            "article_number": idx,
            "title": title,
            "url": url,
            "publish_date": publish_date,
            "extracted_claims": response
        })

        print(f"\n📌 Article #{idx} ({publish_date})\n🌐 {url}\n📰 Title: {title}\n🔎 Extracted Claims:\n{response}")

if __name__ == "__main__":
    asyncio.run(main())
