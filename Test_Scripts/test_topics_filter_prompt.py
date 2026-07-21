import asyncio
from textwrap import dedent
from ai_ops.chains import GenericChain


class ResearchPrompts:
    def __init__(self, trending_topics: list[dict]):
        self.trending_topics = trending_topics

    def filter_trending_topics_by_persona(self, language: str, target_persona: str):
        formatted_topics = "\n\n".join(
            f"- **Keyword**: {item['keyword']} | **Category**: {item['category']}\n"
            + "\n".join(f"  • {t}" for t in item["topics"])
            for item in self.trending_topics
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
        {{
          "keyword": "the keyword it came from",
          "category": "its category",
          "selected_topic": "the most important and persona-aligned topic"
        }}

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


async def main():
    trending_topics = [
  {
    "keyword": "الذكاء الاصطناعي",
    "category": "Military News",
    "topics": [
      "تقييم فعالية أنظمة الاستشعار المدعومة بالذكاء الاصطناعي في رصد الطائرات المسيّرة منخفضة التكلفة",
      "كيف تغيّر لوائح تصدير الرقائق المتقدمة ميزان القوى في تطوير الذكاء الاصطناعي العسكري بين الصين والولايات المتحدة",
      "انعكاسات دمج نماذج اللغات الضخمة في مراكز القيادة والسيطرة على سرعة اتخاذ القرار القتالي",
      "فرص ومخاطر استخدام الذكاء الاصطناعي التوليدي في عمليات الحرب المعلوماتية خلال النزاعات الإقليمية",
      "تحليل المبادئ التوجيهية الجديدة لحلف الناتو بشأن استقلالية الأسلحة القائمة على الذكاء الاصطناعي"
    ]
  },
  {
    "keyword": "العملية العسكرية الروسية في أوكرانيا",
    "category": "Political News",
    "topics": [
      "تأثير التعديل الأخير على قانون التعبئة الروسي في إعادة تشكيل الجبهات جنوب أوكرانيا",
      "دلالات انضمام صربيا لمبادرة وساطة جديدة بين موسكو وكييف ومدى واقعيتها",
      "انعكاسات استخدام روسيا لطائرات مسيّرة إيرانية مُحدثة على مواقف الاتحاد الأوروبي التصعيدية",
      "قراءة في تحوّل الموقف التركي بعد اجتماع سوتشي الأخير وإمكانية فتح ممرات إنسانية إضافية",
      "تحليل تداعيات قصف البنية التحتية للطاقة الأوكرانية على خطط إعادة الإعمار المموّلة غربياً لعام 2026"
    ]
  },
  {
    "keyword": "الرسوم الجمركية",
    "category": "Economic News",
    "topics": [
      "تقدير أثر الرسوم الأمريكية الجديدة على واردات الصلب من الهند في سلاسل التوريد العالمية",
      "كيف تغيّر زيادة التعرفة الصينية على السيارات الكهربائية الأوروبية خريطة الاستثمارات المشتركة",
      "فرص دول الخليج في جذب الشركات المتضررة من الرسوم الجمركية المتبادلة بين واشنطن وبكين",
      "تحليل استجابة أسواق السلع الزراعية لرسوم البرازيل الحمائية بعد ارتفاع أسعار الغذاء العالمية",
      "دراسة تدابير الاتحاد الإفريقي المقترحة لتقليل الاعتماد على الواردات بعد موجة الرسوم الجمركية الأخيرة"
    ]
  }
]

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

    prompt_obj = ResearchPrompts(trending_topics)
    prompt_obj.filter_trending_topics_by_persona("Arabic", target_persona)

    chain = GenericChain()
    messages = [
        {"role": "system", "content": prompt_obj.system_prompt},
        {"role": "user", "content": prompt_obj.user_prompt}
    ]

    print("\n=== 🧠 Running Persona Filtering Prompt ===")
    response = await chain.send_prompt(messages, log=False)
    print("✅ Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
