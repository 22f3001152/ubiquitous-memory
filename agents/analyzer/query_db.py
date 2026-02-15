"""
Simple script to query and display data from the search_data.db database
"""

from agents.analyzer.store import ArticleStore


def main():
    """Query and display stored articles."""

    store = ArticleStore("search_data.db")

    print("="*80)
    print("DATABASE QUERY TOOL")
    print("="*80)

    # Get statistics
    stats = store.get_statistics()
    print(f"\n📊 Database Statistics:")
    for key, value in stats.items():
        print(f"   - {key}: {value}")

    # Get all articles
    print(f"\n{'='*80}")
    print("STORED ARTICLES")
    print("="*80)

    articles = store.get_all_articles(limit=10)

    for i, article in enumerate(articles, 1):
        print(f"\n{i}. {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   Content Length: {article['content_length']} characters")
        print(f"   Author: {article['author']}")
        print(f"   Published: {article['published_date']}")
        print(f"   Has Code: {article['has_code']}")
        print(f"   References: {len(article.get('references', []))} links")
        print(f"   Code Snippets: {len(article.get('code_snippets', []))}")
        print(f"   Created: {article['created_at']}")

        if article.get('content'):
            print(f"   Content Preview: {article['content'][:150]}...")

    # Example: Search articles
    print(f"\n{'='*80}")
    print("SEARCH EXAMPLE: Articles about 'AI'")
    print("="*80)

    search_results = store.search_articles("AI")
    print(f"\nFound {len(search_results)} articles matching 'AI':")

    for article in search_results[:5]:
        print(f"  - {article['title']}")
        print(f"    {article['url']}")

    # Example: Get specific article by URL
    if articles:
        print(f"\n{'='*80}")
        print("DETAILED VIEW: First Article")
        print("="*80)

        first_url = articles[0]['url']
        detailed = store.get_article_by_url(first_url)

        print(f"\nTitle: {detailed['title']}")
        print(f"URL: {detailed['url']}")
        print(f"Author: {detailed['author']}")
        print(f"Published: {detailed['published_date']}")
        print(f"\nDescription: {detailed['description']}")

        if detailed.get('references'):
            print(f"\n🔗 References ({len(detailed['references'])} total):")
            for ref in detailed['references'][:10]:
                print(f"  - {ref['text']}")
                print(f"    → {ref['url']}")

        if detailed.get('code_snippets'):
            print(f"\n💻 Code Snippets ({len(detailed['code_snippets'])} total):")
            for i, snippet in enumerate(detailed['code_snippets'][:3], 1):
                print(f"\n  Snippet {i}:")
                print(f"  {snippet[:200]}...")


if __name__ == "__main__":
    main()

