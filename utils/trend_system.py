from mongodb import MongoDB, TrendSystem

from config import TREND_HOURS
from scripts.ai.articles_clustering import get_confidential_id


def main():
    confidential_id = get_confidential_id("Public")
    grouped_articles = mongo_ops.fetch_news_within_time(TREND_HOURS, confidential_id)
    for category_group in grouped_articles:
        category_id = category_group["_id"]
        articles = category_group.get("articles", [])

        trending_keywords = mongo_ops.fetch_trend_keywords(articles, category_id)
        if not trending_keywords:
            print(f"No Trending keywords for category: {category_id}\n")
            continue
        print(f"Trending keywords for category {category_id}:\n{trending_keywords}\n\n")

        # TODO: The following code needs careful reviewing and, most likely, refactoring. Anything before this
        # point has been refactored, but may require more refactoring based on the code after this point.
        mongo_ops.deactivate_current_trend(category_id, trending_keywords)

        for keyword in trending_keywords:
            trend_value = keyword["value"]
            trend_id = keyword["keyword_id"]
            existing_trends = mongo_ops.check_existing_trend(trend_id, category_id=category_id)

            if existing_trends:
                continue

            inserted_id = mongo_ops.create_trend_document(value=trend_value, category_id=category_id)
            article_ids = keyword["articles"]
            mongo_ops.update_articles_with_keyword_trends_ids([{"trend_id": inserted_id, "article_ids": article_ids}])


if __name__ == "__main__":
    db = MongoDB()
    db.connect()
    mongo_ops = TrendSystem(db)

    main()
