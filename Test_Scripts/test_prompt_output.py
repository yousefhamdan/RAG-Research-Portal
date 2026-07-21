import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain


# === Your exact prompt logic ===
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


# === Async test runner ===
async def main():
    articles = [
        {
            "title": "تولبار.. مدرعة تركية متعددة المهام",
            "content": "تراهن تركيا على مدرعة تولبار لتعزيز قدراتها العسكرية..."
        },
        {
            "title": "الهجمات السيبرانية على البنى التحتية",
            "content": "شهدت المؤسسات الحكومية في المنطقة سلسلة من الهجمات السيبرانية..."
        },
        {
            "title": "  الدبابة الروسية T-90MS.. إمكانيات هجومية وتحصين ضد المسيّرات ",
            "content": '''كشفت روسيا عن النسخة التصديرية لدبابتها الشهيرة T-90MS التي تعتبرها من بين الأفضل في العالم؛ بسبب قدراتها القتالية والدفاعية المتقدمة.
                وتُعتبر الدبابة المعدَّلة، التي تعرضها روسيا ضمن فعاليات معرض آيدكس IDEX الدولي 2025 في أبوظبي بالإمارات، نسخة مطوَّرة من دبابة T-90 الشهيرة.
                وتتميز الدبابة بقدرات محسَّنة في مجالات الحماية، والتنقل، ونظام إدارة النيران، والتحكم القيادي، كما حصلت على منظومة Sosna-U للتصويب، والتي تمكّنها من رصد الأهداف في الليل والنهار، وعلى مسافات تصل إلى 5. 5 كيلومتر.
                كما تم تجهيز الدبابة بمدفع من عيار 125 ملم، قادر على تدمير الدبابات المعادية على مسافة تصل إلى 5 كيلومترات، وعلى رشاش من عيار 7. 62 ملم، وعلى وحدة قتالية مجهَّزة برشاش من عيار 12. 7 ملم.
                الدبابة الروسية T-90MS
                وقال ألكسندر تارنتين، المسؤول في شركة "روستيك" الروسية، إن تطوير صناعة الدبابات يتركز حالياً على تعزيز الحماية، خاصة ضد الأسلحة التي تستهدفها من الأعلى، مثل الطائرات المسيّرة.
                وأضاف تارنتين: "لهذا السبب، قمنا بتنفيذ مجموعة من الإجراءات التي أثبتت فعاليتها بالكامل في وزارة الدفاع الروسية، ونقوم الآن بتقديم هذه الحلول في الدبابة T-90MS"، مضيفاً أن "جميع هذه الميزات متوفرة أيضاً في النسخة التصديرية" من الدبابة.
                قدرات محسَّنة
                بتفصيل أكثر، قال مسؤول "روستيك" إن أحد أهم هذه التحسينات هو "حماية الجزء العلوي من برج الدبابة من الذخائر التي تطلقها الطائرات المسيّرة؛ إذ تم تصميمه لمنع اختراق المسيّرات لمنطقة الزاوية العلوية للدبابة"، وأشار إلى أنه "تم تزويد الجزء الخلفي للدبابة بوحدات مطاطية خاصة توفر حماية للقسم الخاص بالمحرك ونظام النقل من الهجمات العلوية".
                وأوضح أن "القسم الخلفي لنظام النقل، تم تزويده بشبكة معدنية تمنع الطائرات المسيّرة من الوصول إلى الدبابة، كما تمت إضافة وحدات حماية ديناميكية إضافية في جميع المناطق الأمامية والخلفية من الدبابة، مما يعزز مستوى الحماية بشكل عام".
                ويرى تارنتين أنه "بناءً على كل هذه الإجراءات، نعتقد أن دبابة T-90MS توفر حماية متكاملة ضد تهديدات الطائرات المسيّرة"، ومضى قائلاً: "بالإضافة إلى تعزيز الحماية، شهدت الدبابة T-90MS تحسينات كبيرة في أنظمة التنقل وقدرات المناورة؛ إذ تم تطوير نظام التعليق لزيادة كفاءة الحركة على مختلف التضاريس، مما يعزز قدرة الدبابة على العمل في البيئات القتالية القاسية".
                نظام إدارة النيران
                وفيما يتعلق بإدارة النيران في الدبابة T-90MS قال إنه "تم تجهيز الدبابة بنظام استهداف متطور يوفر دقة أعلى في إصابة الأهداف حتى في أثناء الحركة، كما تم تحسين نظام التحكم القيادي، مما يسمح لقائد الدبابة بالتنسيق الفوري مع الوحدات الأخرى في ساحة المعركة، مما يرفع من كفاءة العمليات العسكرية".
                النسخة التصديرية من T-90MS
                وفق تارنتين، فإن النسخة التصديرية من T-90MS ستكون متاحة بعدة تكوينات "لتلبية متطلبات الجيوش المختلفة حول العالم، مع إمكانية تخصيص أنظمة التسليح والحماية حسب احتياجات العملاء".
                وأعرب مسؤول "روستيك" عن فخره بالدبابة الجديدة، قائلاً: "بفضل كل هذه التحسينات، نعتقد أن الدبابة ليست فقط واحدة من أقوى الدبابات في الخدمة اليوم، بل إنها تُمثّل أيضاً مستقبل الحروب المدرَّعة بفضل تكامل أحدث التقنيات الدفاعية والهجومية فيها".
                تقنيات حماية متقدمة
                وتحدَّث تارنتين عن تزويد الدبابة T-90MS بنظام دفاع نشط، قادر على اكتشاف المقذوفات القادمة وتدميرها قبل أن تصيب الدبابة، مضيفاً أنه "تم تزويدها كذلك بأنظمة تشويش إلكتروني لمواجهة الأسلحة الموجّهة والصواريخ الذكية، مما يقلل من احتمالية إصابتها بشكل كبير".
                وفيما يخص التصميم الهندسي للدبابة، قال إنه "تم استخدام مواد متطورة في التدريع لتقليل الوزن، دون التأثير على مستوى الحماية، مما يساهم في تحسين سرعة الدبابة وكفاءتها التشغيلية".'''
                        }
    ]

    chain = ToolsChain()

    for idx, article in enumerate(articles):
        print(f"\n=== 📰 Article {idx + 1}: {article['title']} ===")

        prompt_obj = ResearchPrompts(article["title"], article["content"])
        prompt_obj.fact_extraction_prompt(language="Arabic")

        messages = [
            {"role": "system", "content": prompt_obj.system_prompt},
            {"role": "user", "content": prompt_obj.user_prompt}
        ]

        result = await chain.send_prompt(prompt=messages, log=False)
        print("✅ Extracted Facts:\n", result)


# === Run it ===
if __name__ == "__main__":
    asyncio.run(main())
