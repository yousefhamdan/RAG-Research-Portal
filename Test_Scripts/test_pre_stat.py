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

    def prediction_stat(self, language: str, predictions: str):
        """
        Generates a prompt to evaluate the likelihood of each prediction bullet becoming true.
        It performs web search using the `live_web_search` tool for each prediction and assigns a 5-level probability rating.
        Also returns the highest-ranked prediction, including:
            - the original bullet,
            - its ranking,
            - and the justification.
        """

        system_prompt = f"""
        You are a strategic forecasting validation AI.

        Your task is to evaluate the **likelihood** of each provided prediction bullet becoming true,
        based on real-time web search results using the `live_web_search` tool.

        **Operational Steps:**
            1) For each bullet in `prediction_bullets`, immediately initiate a search using the `live_web_search` tool.
            2) Analyze search findings to assess how likely the prediction is to materialize.
            3) Assign a likelihood rating for each prediction using the following 5-level scale:
                - **Very Low**: Highly unlikely, with little to no supporting signals.
                - **Low**: Limited likelihood based on sparse or weak signals.
                - **Medium**: Moderate plausibility, some supporting signs but uncertain outcome.
                - **High**: Strong indicators and current developments suggest high probability.
                - **Very High**: Very likely or already in motion.

        **Behavioural Guidelines:**
            - Do NOT include raw search URLs or tool call logs in the final output.
            - Do NOT repeat the predictions word-for-word.
            - Focus on evidence, plausibility, and real-world signals from the search.
            - Maintain a neutral, analytical tone.
            - Respond in {language}.

        * Response Format: *
            - Bullet-point list for each prediction with:
                - **Likelihood**: [Very Low / Low / Medium / High / Very High]
                - **Justification**: A 2–3 sentence rationale why the prediction is likely or unlikely to occur.

        * Final Output: *
            After evaluating all predictions, identify the prediction with the **highest likelihood rating** (Very High > High > Medium > Low > Very Low).
            Return it in the following format:

            **Top Prediction**
            - **Prediction**: [The actual original prediction bullet as written above]
            - **Likelihood**: [Very Low / Low / Medium / High / Very High]
            - **Justification**: [The justification that was provided above]
        """

        user_prompt = f"""
        Here are the strategic prediction bullets:

        {predictions}

        For each, use web search to evaluate how likely it is to occur. Respond in {language} with a likelihood and short justification.

        Then return the prediction with the **highest score**, and output it in this format:
        - **Prediction**: the exact original bullet
        - **Likelihood**: its rank
        - **Justification**: the reason it received this rank
        """

        self.system_prompt = dedent(system_prompt).strip()
        self.user_prompt = dedent(user_prompt).strip()


# === Run it ===
async def main():
    predictions = (
    "- من المتوقع تصاعد التنافس العسكري العالمي في تطوير وتوظيف الذكاء الاصطناعي، بما يزيد من سباق التسلح التقني ويعزز السعي لتفوق المعلوماتي والاستراتيجي بين الولايات المتحدة والصين ودول أخرى.\n"
    "- سيتنامى خطر وقوع أخطاء أو تصعيد لا مقصود في النزاعات نتيجة الاعتماد المتزايد على الخوارزميات في عمليات الاستهداف، ما يرفع احتمالات الأضرار المدنية ويخلق تحديات أخلاقية وقانونية متزايدة أمام صناع القرار العسكري.\n"
    "- السياسات الجديدة لشركات التكنولوجيا، التي خففت القيود الأخلاقية على استخدام الذكاء الاصطناعي عسكرياً، ستدفع إلى تسويق تقنيات متقدمة لخدمة أغراض قتالية واستخباراتية، ما يسرع من وتيرة ربط الابتكار المدني بالعمليات الدفاعية.\n"
    "- سيتعاظم الطلب على تدابير الرقابة والاستجابة من الحكومات لاحتواء مخاطر تسرب أو إعادة تصدير التقنيات ذات الاستخدام المزدوج، خصوصاً فيما يتعلق بالشرائح والمعالجات المتقدمة التي تدعم تطبيقات الذكاء الاصطناعي العسكري.\n"
    "- سيصبح بناء الثقة وتطوير قنوات حوار تقني وسياسي مع الدول المنافسة، وخاصة الصين، أولوية متزايدة للحد من المخاطر الاستراتيجية المرتبطة باستخدام الذكاء الاصطناعي في النزاعات وضمان الأمن والاستقرار الدولي.\n"
)


    prompt = PredictionPrompts()
    chain = GenericChain()

    prompt.prediction_stat(language="Arabic", predictions=predictions)
    prediction_input = [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": prompt.user_prompt}
    ]

    print("\n=== 🔍 Running Prediction Likelihood Evaluation ===")
    response = await chain.send_prompt(prompt=prediction_input, log=False)
    print("✅ Prediction Evaluation Output:\n", response)


if __name__ == "__main__":
    asyncio.run(main())
