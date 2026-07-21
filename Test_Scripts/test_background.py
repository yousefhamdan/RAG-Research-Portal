import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain, GenericChain

class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")

class ResearchPrompts:
    def __init__(self, article_title, article_content):
        self.article_title = article_title
        self.article_content = article_content
        self.operator = DummyOperator()

    def background_prompt(self, language: str, factual_claims: str):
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
        """

        user_prompt = f"""
        Here are the extracted factual claims:

        {factual_claims}

        Provide a concise background introduction in {language}, synthesizing context from live web search results for each claim.
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()

async def main():
    # Example factual claims to test
    factual_claims = (
    "- يشمل دمج الذكاء الاصطناعي في العمليات العسكرية إصلاحات في التعليم والتدريب العسكري.\n"
    "- يتضمن التعليم دمج دراسات متعددة التخصصات تجمع بين التكنولوجيا والأخلاق والفلسفة والاستراتيجية العسكرية.\n"
    "- الجيش الأمريكي يطور قادة متمكنين من البيانات لتقليل الاعتماد على المحللين.\n"
    "- الذكاء الاصطناعي التوليدي يعيد تشكيل الاستراتيجيات العسكرية ويضيف أبعاداً جديدة للتكتيكات.\n"
    "- يتميز الذكاء الاصطناعي بقدرته على معالجة البيانات الضخمة وتوليد نماذج تنبؤية لدعم اتخاذ القرار.\n"
    "- الاستثمارات والشراكات بين وكالات الدفاع وشركات التكنولوجيا تسرع الابتكار في الذكاء الاصطناعي العسكري.\n"
    "- توسع هذه التطورات من قدرات وتأثير قطاع الذكاء الاصطناعي في المجال الدفاعي.\n"
    "- الولايات المتحدة تواجه منافسة دولية في تطوير الذكاء الاصطناعي العسكري.\n"
    "- الرأي العام الأمريكي يدعم الاستمرار في الاستثمار في الذكاء الاصطناعي العسكري.\n"
    "- يُوصى بتعزيز التعاون الفني والسياسي مع الحلفاء والشركاء في مجال الذكاء الاصطناعي.\n"
    "- يُقترح أيضاً اتخاذ تدابير لبناء الثقة وتقليل المخاطر مع الصين.\n"
    "- جيش التحرير الشعبي الصيني أبدى اهتماماً باستخدام الذكاء الاصطناعي التوليدي في المهام الاستخباراتية.\n"
    "- طوّر الجيش الصيني أنظمة تطبق الذكاء الاصطناعي التوليدي في الأعمال الاستخباراتية.\n"
    "- من المحتمل أن الجيش الصيني اشترى الذكاء الاصطناعي التوليدي لأغراض استخباراتية.\n"
    "- من المرجح أن الجيش وصناعة الدفاع الصينية عدّلوا النماذج اللغوية الكبيرة لتتناسب مع المهام الاستخباراتية.\n"
    "- قررت ماليزيا فرض تصاريح على تصدير الشرائح المتقدمة للذكاء الاصطناعي الأمريكية.\n"
    "- تهدف الخطوة إلى منع إعادة التصدير إلى الصين.\n"
    "- تدخل السياسة الجديدة حيز التنفيذ فوراً.\n"
    "- المدير التنفيذي لشركة إنفيديا صرّح بأن الجيش الصيني سيتجنب رقائق شركته بسبب خطر التقييد.\n"
    "- أكد أن الحكومة الأمريكية لا داعي للقلق من استخدام منتجات إنفيديا عسكرياً.\n"
)




    prompt_obj = ResearchPrompts("", "")
    prompt_obj.background_prompt("Arabic", factual_claims=factual_claims)

    chain = ToolsChain()
    response = await chain.send_prompt(
        prompt=[
            {"role": "system", "content": prompt_obj.system_prompt},
            {"role": "user", "content": prompt_obj.user_prompt}
        ],
        log=False
    )

    print("\n📖 Background Introduction:\n", response)

if __name__ == "__main__":
    asyncio.run(main())
