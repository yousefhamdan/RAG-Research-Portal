import asyncio
from textwrap import dedent
from ai_ops.chains import GenericChain, ToolsChain


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class StrategicPrompts:
    def __init__(self):
        self.operator = DummyOperator()

    def summary_prompt(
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



# === Run it ===
async def main():
    prompt = StrategicPrompts()
    chain = ToolsChain()

    top_prediction = (""" من المتوقع تصاعد التنافس العسكري العالمي في تطوير وتوظيف الذكاء الاصطناعي، بما يزيد من سباق التسلح التقني ويعزز السعي لتفوق المعلوماتي والاستراتيجي 
بين الولايات المتحدة والصين ودول أخرى."""
        
)

    analysis_output = ("""
                    تشير التحولات الأخيرة في سياسات الشركات الكبرى المطورة لتقنيات الذكاء الاصطناعي إلى مرحلة فاصلة يتسارع فيها اندماج هذه التقنيات في بنية الحروب الحديثة، حيث جرى تجاوز خطوط حمراء أخلاقية كانت تفصل بين الاستخدامات المدنية والعسكرية. فالسماح باستثمار الذكاء الاصطناعي في المراقبة والاستهداف أعاد تشكيل مفهوم التفوق الحربي، الأمر الذي بدا جليًا في ميدان العمليات، كما عكسته تجربة العدوان الأخير على غزة، إذ تحوّل الذكاء الاصطناعي إلى عنصر فاعل في تسريع حلقات القتل وتوسيع نطاق استهداف الخصوم، لكنه في ا
لوقت ذاته أظهر خطورة متزايدة على المدنيين نتيجة تآكل القدرة البشرية على التدقيق الأخلاقي والمعياري في قرارات القتل. إن تصاعد وتيرة الحروب المُدارة خوارزميًا ينذر بنقل
 زمام المبادرة تدريجيًا من القادة العسكريين إلى الآلات، بما يفتح الباب أمام ديناميات تصعيدية لا تخضع بالضرورة لرقابة سياسية أو ضوابط قانونية، مع فراغ تشريعي وأخلاقي ع
لى المستوى الدولي. وفي ظل غياب حوكمة فعّالة، تبرز مخاطر عسكرة الذكاء الاصطناعي كعامل يُعيد رسم موازين القوة ووسائل الردع، لكنه يفاقم من هشاشة الاستقرار العالمي عبر تك
ثيف الحسم اللحظي للمعارك ورفع كُلفة الخطأ غير المقصود إلى مستويات كارثية.
                    """
    )

    background_output = ("""
 تتسارع وتيرة دمج الذكاء الاصطناعي في القطاعات العسكرية حول العالم، حيث يجري تطوير استراتيجيات ومناهج تعليمية جديدة تجمع بين التكنولوجيا والأخلاق والفلسفة والاستراتيجية لتعزيز كفاءة الجنود والقادة، 
كما هو الحال في الجيش الأمريكي الذي يعمل على إعداد قادة قادرين على التعامل مع البيانات الضخمة وتقليل الاعتماد على المحللين التقليديين. الذكاء الاصطناعي التوليدي بات يعيد تشكيل الاستراتيجيات والتكتيكات العسكرية من خلال قدرته على تحليل كميات هائلة من البيانات وإنشاء نماذج تنبؤية تدعم اتخاذ القرار.
 هذا التطور يحفز استثمارات وشراكات متزايدة بين وكالات الدفاع وشركات التكنولوجيا، ما يسرّع الابتكار ويوسع أثر الذكاء الاصطناعي في القطاع الدفاعي، في ظل تنافس عالمي متزايد 
خاصة بين الولايات المتحدة والصين. الرأي العام الأمريكي يميل إلى دعم الاستمرار في الاستثمار بهذه التقنيات، مع توصيات بتعزيز التعاون مع الحلفاء واتخاذ تدابير لبناء الثقة وتقليل المخاطر مع الصين. من جانبها،
 أبدى جيش التحرير الشعبي الصيني رغبة واضحة في توظيف الذكاء الاصطناعي التوليدي في المهام الاستخباراتية، مع تطوير وشراء أنظمة متطورة وتعديل النماذج اللغوية لتناسب احتياجاته. في سياق القيود التكنولوجية، اتخذت ماليزيا إجراءات فورية بفرض تصاريح على تصدير الشرائح الأمريكية المتقدمة للذكاء الاصطناعي بهدف الحد من إعادة تصديرها إلى الصين، في حين صرّح المدير التنفيذي لشركة إنفيديا بأن الجيش الصيني سيتجنب رقائق شركته بسبب مخاطر التقييد، مؤكداً أن منتجات الشركة ليست مص
در قلق للحكومة الأمريكية من الناحية العسكرية. تعكس هذه التطورات سباقاً عالمياً محموماً وتوازنات سياسية واقتصادية معقدة حول مستقبل الذكاء الاصطناعي العسكري.
                    """ )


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
    factual_claims = ("""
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
        """ )

    conclusion_output = ("""
              إن تصاعد سباق التسلح التقني في مجال الذكاء الاصطناعي يعكس انتقالاً نوعياً في بنية الصراع الدولي، حيث تؤدي التحولات في سياسات كبرى الشركات التقنية وتزايد اندماج الذكا
ء الاصطناعي في العمليات العسكرية إلى إعادة تعريف مفاهيم التفوق والقوة والردع. تتقاطع هذه الديناميات مع ممارسات ميدانية بارزة، كما ظهر جلياً في العدوان الأخير على غزة،
 لتؤكد أن الذكاء الاصطناعي بات عاملاً مركزياً في تسريع وتيرة الصراع وتوسيع نطاقه، مع ارتفاع المخاطر على المدنيين وتآكل الضوابط الأخلاقية بسبب تراجع الدور البشري في صن
اعة القرار الحربي. في ظل فراغ تشريعي وأخلاقي دولي، وتنافس متسارع بين الولايات المتحدة والصين في تطوير وتوظيف هذه التقنيات، تتعزز الحاجة إلى تبنّي أطر حوكمة فعّالة وآل
يات رقابة متعددة الأطراف للحد من الانزلاق نحو ديناميات تصعيدية غير محسوبة. إن تعزيز التعاون الدولي، وتطوير قواعد سلوك مشتركة، والاستثمار في بناء الثقة وتدابير تقليل المخاطر، باتت ضرورات استراتيجية للحفاظ على استقرار النظام العالمي ومنع تفاقم الأزمات الإنسانية الناجمة عن عسكرة الذكاء الاصطناعي. وفي ظل استمرار التحولات التقنية والسياسية، من المرجح أن نشهد تصاعداً في الاستقطاب العالمي حول معايير استخدام الذكاء الاصطناعي العسكري، مما يستدعي يقظة استراتيجية ومبادرات استباقية لضمان ألا تسبق القدرات 
التقنية الأطر التنظيمية والأخلاقية اللازمة.
    """)

    prompt.summary_prompt(
        language="Arabic",
        top_prediction=top_prediction,
        analysis_output=analysis_output,
        background_output=background_output,
        angled_claims=angled_claims,
        factual_claims=factual_claims,
        conclusion_output=conclusion_output
    )

    summary_input = [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": prompt.user_prompt}
    ]

    print("\n=== 📄 Running Strategic Summary Prompt ===")
    response = await chain.send_prompt(prompt=summary_input, log=False)
    print("✅ Summary Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
