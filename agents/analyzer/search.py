import asyncio
from langchain_community.document_loaders import AsyncChromiumLoader
from bs4 import BeautifulSoup
from typing import List, Dict, Optional


async def load_page(url: str) -> str:
    """Load a single page and return its HTML content."""
    loader = AsyncChromiumLoader([url], headless=True)
    html = await loader.aload()
    return html[0].page_content if html else ""


def extract_next_page_url(soup: BeautifulSoup, base_url: str = "https://news.ycombinator.com") -> Optional[str]:
    """Extract the 'More' link URL for pagination."""
    more_link = soup.find('a', class_='morelink')
    if more_link and more_link.get('href'):
        href = more_link.get('href')
        # Handle relative URLs
        if not href.startswith('http'):
            return f"{base_url}/{href}"
        return href
    return None


def extract_articles(html_content: str, query: str = "") -> List[Dict[str, str]]:
    """Extract article titles and URLs from HTML content."""
    soup = BeautifulSoup(html_content, 'html.parser')
    articles = []

    title_lines = soup.find_all('span', class_='titleline')

    for title_line in title_lines:
        link_tag = title_line.find('a')
        if link_tag:
            title = link_tag.get_text(strip=True)
            url = link_tag.get('href', '')

            # Filter by query if provided
            if not query or query.lower() in title.lower():
                articles.append({
                    'title': title,
                    'url': url
                })

    return articles


async def search(query: str = "", max_pages: int = 1) -> List[Dict[str, str]]:
    """
    Search Hacker News articles with pagination support.

    Args:
        query: Filter articles by keyword (case-insensitive)
        max_pages: Maximum number of pages to fetch (default: 1)

    Returns:
        List of articles with 'title' and 'url' keys
    """
    base_url = "https://news.ycombinator.com"
    current_url = f"{base_url}/newest"
    all_articles = []
    pages_fetched = 0

    while current_url and pages_fetched < max_pages:
        # Load the page
        html_content = await load_page(current_url)

        # Extract articles from current page
        articles = extract_articles(html_content, query)
        all_articles.extend(articles)

        pages_fetched += 1
        print(f"Fetched page {pages_fetched}: Found {len(articles)} articles")

        # Get next page URL
        if pages_fetched < max_pages:
            soup = BeautifulSoup(html_content, 'html.parser')
            current_url = extract_next_page_url(soup, base_url)
            if not current_url:
                print("No more pages available")
                break

    return all_articles

if __name__ == "__main__":
    print("=== Fetching 5 page ===")
    results = asyncio.run(search(query="", max_pages=5))

    print(f"\nTotal articles found: {len(results)}")
    for i, article in enumerate(results, 1):
        print(f"\n{i}. Title: {article['title']}")
        print(f"   URL: {article['url']}")

