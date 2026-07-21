import asyncio
from textwrap import dedent
from ai_ops.chains import ToolsChain , GenericChain


class DummyOperator:
    def validate_language(self, lang, method):
        if lang not in ["Arabic", "English"]:
            raise ValueError(f"Unsupported language in {method}: {lang}")


class AnalysisPrompts:
    def __init__(self):
        self.operator = DummyOperator()

    def analysis_prompt(self, language: str, angled_extracted_claims: str):
        """
        Generates a prompt that analyzes the provided angled extracted claims and produces a structured, strategic analysis.
        """
        self.operator.validate_language(language, self.analysis_prompt.__name__)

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
            - A single analytical paragraph (6–8 sentences) offering strategic insights drawn from the claims.
        """

        user_prompt = f"""
        Here are the angled extracted claims:

        {angled_extracted_claims}

        Provide a strategic analysis in {language} that synthesizes these insights into a single coherent assessment.
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()


# === Run it ===
async def main():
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


    prompt = AnalysisPrompts()
    chain = GenericChain()

    prompt.analysis_prompt(language="Arabic", angled_extracted_claims=angled_claims)
    analysis_input = [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": prompt.user_prompt}
    ]

    print("\n=== 🧠 Running Strategic Analysis Prompt ===")
    response = await chain.send_prompt(prompt=analysis_input, log=False)
    print("✅ Strategic Analysis Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
