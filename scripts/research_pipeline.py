# step 1:  get the trending keywords and cat from mongo

# step 2: pass the data to the fetch chain.
# integrate the mongodb fetching docs
# integrate the token limt class

# step 3: filter chain

# step 4: fact extraction chain

# step 5: angle & background

# step 6: pass angle to the fetcher, filter, fact extraction chains.

# step 7: pass extracted fact for angle to analysis chain.

# step 8: pass both general & angle facts to prediction chain

# step 9: pass the prediction results to the prediction stat chain.

# step 10: pass results of steps = 4,5,7,8,9 to the conclusion chain

# step 11: pass the results of steps = 4,5,7,8,9,10 to the summary chain.

from scripts.articles_clustering import get_trending_keywords, fetch_trending_news
from routes.operations.reports_operations import TokenLimitPreventer
from scripts.map_prompt import research_mapper
from ai_ops.chains import GenericChain, ToolsChain


class ConnectionState:
    def __init__(self, user_id=None):
        self.chains = GenericChain(user_id=user_id)
        self.tool_chain = ToolsChain(user_id=user_id)


user_states = {}


async def main(user: str):
    global user_states
    user_states[str(user)] = ConnectionState(user_id=user)

    keywords = get_trending_keywords()
    keywords_id = get_trending_keywords(value_or_id="id")

    web_fetch_prompt = research_mapper(prompt_name="fetch_web_articles", keyword=keywords[0], language="Arabic")

    fetched_web_research_papers = await user_states[str(user)].tool_chain.send_prompt(web_fetch_prompt)
    user_states[str(user)].chains.set_state({"messages": []})

    fetched_news = fetch_trending_news(keywords_id[0])
    full_sources = [fetched_web_research_papers, fetched_news]
    # TO DO: MODFIY THIS AND SEE IF WE NEED IT
    # fetched_resourses = await TokenLimitPreventer(article_content, language, user_id=user).start()

    filter_sources_prompt = research_mapper(prompt_name="persona_filter", language="Arabic", sources=full_sources)

    filtered_sources = await user_states[str(user)].tool_chain.send_prompt(filter_sources_prompt)
    user_states[str(user)].chains.set_state({"messages": []})

    fact_extraction_prompt = research_mapper(prompt_name="fact_extraction", language="Arabic", sources=filtered_sources)

    fetched_web_research_papers = await user_states[str(user)].tool_chain.send_prompt(web_fetch_prompt)
    user_states[str(user)].chains.set_state({"messages": []})
