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

    def conclusion_prompt(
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

    prompt.conclusion_prompt(
        language="Arabic",
        top_prediction=top_prediction,
        analysis_output=analysis_output,
        background_output=background_output,
        angled_claims=angled_claims,
        factual_claims=factual_claims
    )

    conclusion_input = [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": prompt.user_prompt}
    ]

    print("\n=== 🧠 Running Strategic Conclusion Prompt ===")
    response = await chain.send_prompt(prompt=conclusion_input, log=False)
    print("✅ Strategic Conclusion Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
