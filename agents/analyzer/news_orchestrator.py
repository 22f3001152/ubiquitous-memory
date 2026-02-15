"""
Integration example showing how to use search.py with blog_crawler.py and store.py
"""

import asyncio
from agents.analyzer.search import search_hacker_news
from agents.analyzer.blog_crawler import crawl_articles
from agents.analyzer.store import ArticleStore


async def main():
    """
    Main integration example:
    1. Search Hacker News with LLM filtering
    2. Crawl filtered articles to extract content
    3. Store articles in SQLite database
    4. Display aggregated data
    """

    # Initialize database
    print("="*80)
    print("INITIALIZING DATABASE")
    print("="*80)
    store = ArticleStore("search_data.db")

    print("\n" + "="*80)
    print("STEP 1: Searching and Filtering Articles from Hacker News")
    print("="*80)

    # Get filtered articles from Hacker News (1 page with LLM filtering)
    filtered_articles = await search_hacker_news(
        query="",              # No keyword filter
        max_pages=1,           # Search 1 page
        use_llm_filter=True    # Use LLM to filter relevant articles
    )

    print(f"\n✓ Found {len(filtered_articles)} relevant articles")

    # Limit to first 5 articles for demonstration
    articles_to_crawl = filtered_articles[:5]

    print("\n" + "="*80)
    print("STEP 2: Crawling Articles to Extract Content and References")
    print("="*80)

    # Crawl articles to get raw data
    crawled_data = await crawl_articles(
        articles=articles_to_crawl,
        max_concurrent=2  # Crawl 2 articles at a time
    )

    print("\n" + "="*80)
    print("STEP 3: Filtering and Storing Articles in Database")
    print("="*80)

    # Filter out articles with no meaningful content
    articles_with_content = []
    articles_skipped = 0

    for article in crawled_data:
        # Skip articles with errors or no content
        if article.get('error'):
            print(f"⚠ Skipping '{article['title']}' - Error: {article['error']}")
            articles_skipped += 1
            continue

        # Skip articles with very little or no content
        content_length = article.get('content_length', 0)
        if content_length < 100:  # Skip if less than 100 characters
            print(f"⚠ Skipping '{article['title']}' - No meaningful content (length: {content_length})")
            articles_skipped += 1
            continue

        articles_with_content.append(article)

    print(f"\n✓ Filtered: {len(articles_with_content)} articles with content, {articles_skipped} skipped")

    # Store only articles with content in database
    if articles_with_content:
        stored_count = store.insert_articles_batch(articles_with_content)
        print(f"✓ Stored {stored_count} articles in database")
    else:
        print("⚠ No articles with content to store")
        stored_count = 0

    # Get database statistics
    stats = store.get_statistics()
    print(f"\n📊 Database Statistics:")
    for key, value in stats.items():
        print(f"   - {key}: {value}")

    print("\n" + "="*80)
    print("STEP 4: Display Aggregated Data")
    print("="*80)

    # Display the aggregated data
    for i, article_data in enumerate(crawled_data, 1):
        print(f"\n{'='*80}")
        print(f"Article {i}: {article_data['title']}")
        print(f"{'='*80}")
        print(f"URL: {article_data['url']}")
        print(f"Content Length: {article_data.get('content_length', 0)} characters")

        metadata = article_data.get('metadata', {})
        if metadata.get('author'):
            print(f"Author: {metadata['author']}")

        if metadata.get('published_date'):
            print(f"Published: {metadata['published_date']}")

        if metadata.get('description'):
            print(f"Description: {metadata['description']}")

        has_code = len(article_data.get('code_snippets', [])) > 0
        print(f"\nHas Code Snippets: {has_code}")
        print(f"Reference Links: {len(article_data.get('links', []))}")

        if article_data.get('error'):
            print(f"⚠ Error: {article_data['error']}")
        else:
            content = article_data.get('content', '')
            if content:
                print(f"\nContent Preview:")
                print(f"{content[:300]}...")

            code_snippets = article_data.get('code_snippets', [])
            if code_snippets:
                print(f"\nCode Snippets Found: {len(code_snippets)}")
                print(f"First snippet preview:")
                print(f"{code_snippets[0][:150]}...")

            links = article_data.get('links', [])
            if links:
                print(f"\nTop References:")
                for j, ref in enumerate(links[:5], 1):
                    print(f"  {j}. {ref['text']}")
                    print(f"     → {ref['url']}")

    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Total articles processed: {len(crawled_data)}")
    print(f"Articles with content: {sum(1 for d in crawled_data if d.get('content_length', 0) > 100)}")
    print(f"Articles with code: {sum(1 for d in crawled_data if len(d.get('code_snippets', [])) > 0)}")
    print(f"Total references found: {sum(len(d.get('links', [])) for d in crawled_data)}")

    return crawled_data


if __name__ == "__main__":
    # Run the integration
    result = asyncio.run(main())

    print("\n" + "="*80)
    print("Integration complete! Dictionary structure ready for further analysis.")
    print("="*80)

