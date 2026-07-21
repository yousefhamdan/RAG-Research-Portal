from enum import Enum
from typing import Optional

from ai_ops.prompts import (
    GeneralPrompts,
    ResearchPrompts,
)


class GeneralPromptsEnum(Enum):
    GENERAL = "general"
    COUNTER = "counter"
    SEARCH = "search"
    GENERIC = "generic_search"
    GENERATE_DATE = "generate_date"


class ResearchPromptsEnum(str, Enum):
    FACT_EXTRACTION = "fact_extraction"           
    ANGLE = "angle"                                
    FILTER = "persona_filter"                     
    FETCH_WEB_ARTICLES = "fetch_web_articles"    
    COMPARE = "compare"                           
    CONCLUSIONS = "conclusions"                   
    PREDICTION = "prediction"                     
    PREDICTION_STATS = "prediction_stats"         
    BACKGROUND = "background"                     
    ANALYSIS = "analysis"                         
    SUMMARY = "summary"                           
    GENERATE_TITLE = "generate_title"    
    GENERATE_TRENDING_TOPICS = "generate_trending_topics" 
    FILTER_TRENDING_TOPICS = "filter_trending_topics"
    FETCH_MIL_ARTICLES = "fetch_MIL_articles"  



general_prompts = [prompt.value for prompt in GeneralPromptsEnum]
ResearchPromptsEnum = [prompt.value for prompt in ResearchPromptsEnum]




def general_mapper(prompt_name: str, language: Optional[str] = None, human_message: str = "", article_content: str = ""):
    if prompt_name not in general_prompts:
        raise ValueError(f"<Error: prompt name '{prompt_name}' is not a part of general prompts>Available prompts: {general_prompts}")
    prompts_obj = GeneralPrompts(article_content)

    if prompt_name == GeneralPromptsEnum.GENERAL.value:
        prompts_obj.general(human_message)
    elif prompt_name == GeneralPromptsEnum.SEARCH.value:
        prompts_obj.search(
            human_message,
        )
    elif prompt_name == GeneralPromptsEnum.GENERIC.value:
        prompts_obj.generic_search()
    elif prompt_name == GeneralPromptsEnum.GENERATE_DATE.value:
        prompts_obj.generate_date(human_message)
    return prompts_obj.format_prompt()



def research_mapper(
    prompt_name: str,
    article_content: str = "",
    article_title: str = "",
    language: Optional[str] = None,
    factual_claims: Optional[str] = None,
    angled_claims: Optional[str] = None,
    target_persona: Optional[str] = None,
    predictions: Optional[str] = None,
    analysis_output: Optional[str] = None,
    background_output: Optional[str] = None,
    conclusion_output: Optional[str] = None,
    top_prediction: Optional[str] = None,
    trending_topic: Optional[str] = None,
    category: Optional[str] = None,
    article: Optional[dict] = None,
    trending_keywords: Optional[dict] = None,
    trending_topics: Optional[dict] = None,
):
    prompts_obj = ResearchPrompts(
            article_content=article_content,
            article_title=article_title,
            trending_topics=trending_topic,
            category=category
        )

    if prompt_name == ResearchPromptsEnum.FACT_EXTRACTION.value:
        prompts_obj.fact_extraction(language)

    elif prompt_name == ResearchPromptsEnum.ANGLE.value:
        prompts_obj.angle(language, factual_claims, target_persona)

    elif prompt_name == ResearchPromptsEnum.FILTER.value:
        prompts_obj.persona_filter(article)

    elif prompt_name == ResearchPromptsEnum.FETCH_WEB_ARTICLES.value:
        prompts_obj.fetch_web_articles()

    elif prompt_name == ResearchPromptsEnum.BACKGROUND.value:
        prompts_obj.background(language, factual_claims)

    elif prompt_name == ResearchPromptsEnum.ANALYSIS.value:
        prompts_obj.analysis(language, angled_claims)

    elif prompt_name == ResearchPromptsEnum.PREDICTION.value:
        prompts_obj.prediction(language, factual_claims, angled_claims)

    elif prompt_name == ResearchPromptsEnum.PREDICTION_STATS.value:
        prompts_obj.prediction_stat(language, predictions)

    elif prompt_name == ResearchPromptsEnum.CONCLUSIONS.value:
        prompts_obj.conclusion(
            language,
            top_prediction,
            analysis_output,
            background_output,
            angled_claims,
            factual_claims
        )

    elif prompt_name == ResearchPromptsEnum.SUMMARY.value:
        prompts_obj.summary(
            language,
            top_prediction,
            analysis_output,
            background_output,
            angled_claims,
            factual_claims,
            conclusion_output
        )

    elif prompt_name == ResearchPromptsEnum.GENERATE_TITLE.value:
        prompts_obj.generate_title(
            language,
            top_prediction,
            analysis_output,
            background_output,
            angled_claims,
            factual_claims,
            conclusion_output
        )

    elif prompt_name == ResearchPromptsEnum.GENERATE_TRENDING_TOPICS.value:
        prompts_obj.generate_trending_topics(language ,trending_keywords)

    elif prompt_name == ResearchPromptsEnum.FILTER_TRENDING_TOPICS.value:
        prompts_obj.filter_trending_topics(language, trending_topics, target_persona) 

    elif prompt_name == ResearchPromptsEnum.FETCH_MIL_ARTICLES.value:
        prompts_obj.fetch_MIL_articles()

    else:
        raise ValueError(f"<Error: prompt name '{prompt_name}' is not valid>")

    return prompts_obj.format_prompt()
