import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain, GenericChain


class ResearchPrompts:
    def __init__(self, article_title: str, article_content: str):
        self.article_title = article_title
        self.article_content = article_content

    def angle_prompt(self, language: str, factual_claims: str, target_persona: str):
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


# === Test ===

async def main():
    chain = GenericChain()

    # === Sample Inputs ===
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



    target_persona = """
    The target persona is a senior national security advisor and business leader in the United Arab Emirates. They are responsible for leading key investments to diversify the economy.
    The target persona is deeply engaged in the geopolitical landscape of the Middle East, with a particular focus on the UAE’s strategic role, as well as global developments affecting international and regional stability, trade, and technological advancement.
    Your client’s interests include fostering the UAE as a global hub for innovation and economic growth, strengthening regional alliances, and identifying investment opportunities in emerging markets.
    The persona is a senior advisor on national security and geopolitical strategies, focusing on integrating cutting-edge technologies like AI into defense and security operations.
    The persona is a business leader with a strategic focus on technological innovation, economic diversification, and managing investments in key sectors such as defense, energy, healthcare, and AI.

    Key Expertise:
    - National Security: Overseeing defense initiatives, focusing on AI and data-driven solutions to enhance national security.
    - Technological Leadership: Leading efforts in AI, cloud computing, and cybersecurity to secure critical infrastructure and drive innovation.
    - Strategic Investments: Managing investments in sectors like AI, technology, energy, and healthcare to ensure economic growth and resilience.

    Key Competitors & Strategic Rivals:
    - Qatar: Expands influence in tech, media, and defense through sovereign investments and global partnerships.
    - Saudi Arabia: Uses large-scale capital to assert dominance in AI, infrastructure, and defense localization across the Gulf.
    - Mohammed bin Salman (MBS): A centralizing leader pursuing disruptive investment, aggressive diplomacy, and strategic competition with the persona’s influence across sovereign, technological, and geopolitical domains.
    """
    

    prompt_obj = ResearchPrompts("Dummy", "Dummy")
    prompt_obj.angle_prompt("Arabic", factual_claims, target_persona)

    messages = [
        {"role": "system", "content": prompt_obj.system_prompt},
        {"role": "user", "content": prompt_obj.user_prompt}
    ]

    print("\n=== 🧠 Running Angle Prompt ===")
    response = await chain.send_prompt(messages, log=False)
    print("✅ Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
