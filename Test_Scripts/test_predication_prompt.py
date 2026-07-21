import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain, GenericChain


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class PredictionPrompts:
    def __init__(self):
        self.operator = DummyOperator()

    def prediction_prompt(self, language: str, factual_claims: str, angled_extracted_claims: str):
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
            - Bullet-point titled **Strategic Predictions**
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


# === Run It ===
async def main():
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



    angled_claims = (
    "- غيّرت كبرى شركات AI سياساتها الأخلاقية لتفتح الباب أمام الاستخدام العسكري.\n"
    "- OpenAI أزالت حظرًا صريحًا كان موجودًا على استخدام خدماتها في أغراض حربية.\n"
    "- Google حذفت من ميثاق أخلاقياتها في 1445هـ (فبراير 2025م) عبارة تمنع استخدام الذكاء الاصطناعي في المراقبة أو تطوير الأسلحة.\n"
    "- شهدت الصراعات العسكرية الحديثة تصاعدًا غير مسبوق في دور تقنيات الذكاء الاصطناعي (AI) ضمن العمليات الحربية.\n"
    "- خلال العدوان الإسرائيلي الأخير على غزة، برزت هذه التقنيات كـ“عامل تغيير قواعد اللعبة” وفقًا لوصف الجيش “الإسرائيلي”.\n"
    "- ساعدت تقنيات الذكاء الاصطناعي الجيش “الإسرائيلي” في تتبع واستهداف خصومه بوتيرة أسرع من أي وقت مضى.\n"
    "- ارتفعت أعداد الضحايا المدنيين بشكل كبير بالتزامن مع هذا الاعتماد على الخوارزميات.\n"
    "- كان هناك نظام استهداف مدعوم بالذكاء الاصطناعي مُدرّب على تحديد هوية القاذفات الروسية بناءً على عمليات مسح ثلاثية الأبعاد للطائرات.\n"
    "- النظام يقوم بتحليل أنماط الطيران بالزمن الحقيقي.\n"
    "- النظام يوفر توصيات فورية للضباط حول الأولويات في الاستهداف.\n"
    "- تصاعدت وتيرة الحروب المدفوعة بالذكاء الاصطناعي.\n"
)


    prompt = PredictionPrompts()
    chain = GenericChain()

    prompt.prediction_prompt(language="Arabic", factual_claims=factual_claims, angled_extracted_claims=angled_claims)
    prediction_input = [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": prompt.user_prompt}
    ]

    print("\n=== 🔮 Running Strategic Prediction Prompt ===")
    response = await chain.send_prompt(prompt=prediction_input, log=False)
    print("✅ Strategic Prediction Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
