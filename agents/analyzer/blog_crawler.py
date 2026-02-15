"""
Blog crawler to extract content, links, and references from filtered articles.
"""

import asyncio
import re
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

from langchain_community.document_loaders import AsyncChromiumLoader
from bs4 import BeautifulSoup, Tag


async def load_page_content(url: str) -> str:
    """Load a single page and return its HTML content."""
    try:
        loader = AsyncChromiumLoader([url], headless=True)
        html = await loader.aload()
        return html[0].page_content if html else ""
    except Exception as e:
        print(f"Error loading {url}: {e}")
        return ""


def extract_main_content(soup: BeautifulSoup) -> str:
    """
    Extract main text content from the page.
    Tries to find the main content area and extracts meaningful text.
    """
    # Common content containers
    content_selectors = [
        'article',
        'main',
        '[role="main"]',
        '.post-content',
        '.article-content',
        '.entry-content',
        '.content',
        '#content',
        '.markdown-body',  # GitHub
        '.story-body',     # Medium
    ]

    content_element = None
    for selector in content_selectors:
        content_element = soup.select_one(selector)
        if content_element:
            break

    # Fallback to body if no content container found
    if not content_element:
        content_element = soup.find('body')

    if not content_element:
        return ""

    # Remove script, style, and other non-content elements
    for element in content_element.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
        element.decompose()

    # Extract text from paragraphs, headings, lists
    text_parts = []
    for element in content_element.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote', 'pre']):
        text = element.get_text(strip=True)
        if text and len(text) > 20:  # Filter out very short snippets
            text_parts.append(text)

    return "\n\n".join(text_parts)


def extract_links(soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
    """
    Extract relevant links from the page.
    Filters out navigation, social media, and irrelevant links.
    """
    links = []
    seen_urls = set()

    # Find all links
    for link_tag in soup.find_all('a', href=True):
        href = link_tag.get('href', '').strip()
        link_text = link_tag.get_text(strip=True)

        if not href or not link_text:
            continue

        # Resolve relative URLs
        full_url = urljoin(base_url, href)

        # Skip already seen URLs
        if full_url in seen_urls:
            continue

        # Filter out common navigation/social links
        skip_patterns = [
            r'#',  # Skip anchors
            r'javascript:',
            r'mailto:',
            r'tel:',
            r'twitter\.com',
            r'facebook\.com',
            r'linkedin\.com/share',
            r'reddit\.com/submit',
            r'/login',
            r'/signup',
            r'/subscribe',
            r'/privacy',
            r'/terms',
            r'/cookie',
        ]

        should_skip = False
        for pattern in skip_patterns:
            if re.search(pattern, full_url, re.IGNORECASE):
                should_skip = True
                break

        if should_skip:
            continue

        # Only include links with meaningful text
        if len(link_text) > 3 and len(link_text) < 200:
            links.append({
                'text': link_text,
                'url': full_url
            })
            seen_urls.add(full_url)

    return links[:50]  # Limit to first 50 relevant links


def extract_code_snippets(soup: BeautifulSoup) -> List[str]:
    """Extract code snippets from the page."""
    code_snippets = []

    # Find code blocks
    for code_element in soup.find_all(['pre', 'code']):
        code_text = code_element.get_text(strip=True)
        if code_text and len(code_text) > 10:  # Filter very short snippets
            code_snippets.append(code_text[:500])  # Limit length

    return code_snippets[:10]  # Limit to first 10 code snippets


def extract_metadata(soup: BeautifulSoup) -> Dict[str, Optional[str]]:
    """Extract metadata from the page (author, date, description, etc.)."""
    metadata = {
        'author': None,
        'published_date': None,
        'description': None,
        'keywords': None
    }

    # Try to find author
    author_selectors = [
        ('meta', {'name': 'author'}),
        ('meta', {'property': 'article:author'}),
        ('.author',),
        ('.byline',),
        ('[rel="author"]',),
    ]

    for selector in author_selectors:
        if len(selector) == 2:
            element = soup.find(selector[0], selector[1])
        else:
            element = soup.select_one(selector[0])

        if element:
            if element.name == 'meta':
                metadata['author'] = element.get('content')
            else:
                metadata['author'] = element.get_text(strip=True)
            break

    # Try to find published date
    date_selectors = [
        ('meta', {'property': 'article:published_time'}),
        ('meta', {'name': 'date'}),
        ('time', {'datetime': True}),
        ('.published',),
        ('.post-date',),
    ]

    for selector in date_selectors:
        if len(selector) == 2:
            element = soup.find(selector[0], selector[1])
        else:
            element = soup.select_one(selector[0])

        if element:
            if element.name == 'meta':
                metadata['published_date'] = element.get('content')
            elif element.name == 'time':
                metadata['published_date'] = element.get('datetime', element.get_text(strip=True))
            else:
                metadata['published_date'] = element.get_text(strip=True)
            break

    # Extract description
    desc_element = soup.find('meta', {'name': 'description'}) or soup.find('meta', {'property': 'og:description'})
    if desc_element:
        metadata['description'] = desc_element.get('content')

    # Extract keywords
    keywords_element = soup.find('meta', {'name': 'keywords'})
    if keywords_element:
        metadata['keywords'] = keywords_element.get('content')

    return metadata


async def crawl_article(article: Dict[str, str]) -> Dict[str, any]:
    """
    Crawl a single article and extract all relevant information.

    Args:
        article: Dictionary with 'title' and 'url' keys

    Returns:
        Dictionary with extracted content and metadata
    """
    url = article['url']
    title = article['title']

    print(f"Crawling: {title}")

    # Handle Hacker News item links differently
    if url.startswith('item?id='):
        return {
            'title': title,
            'url': f"https://news.ycombinator.com/{url}",
            'content': "Hacker News discussion thread - no content to extract",
            'links': [],
            'code_snippets': [],
            'metadata': {},
            'error': None
        }

    try:
        # Load page content
        html_content = await load_page_content(url)

        if not html_content:
            return {
                'title': title,
                'url': url,
                'content': "",
                'links': [],
                'code_snippets': [],
                'metadata': {},
                'error': "Failed to load page"
            }

        # Parse HTML
        soup = BeautifulSoup(html_content, 'html.parser')

        # Extract all information
        content = extract_main_content(soup)
        links = extract_links(soup, url)
        code_snippets = extract_code_snippets(soup)
        metadata = extract_metadata(soup)

        return {
            'title': title,
            'url': url,
            'content': content[:5000] if content else "",  # Limit content length
            'content_length': len(content),
            'links': links,
            'code_snippets': code_snippets,
            'metadata': metadata,
            'error': None
        }

    except Exception as e:
        print(f"Error crawling {url}: {e}")
        return {
            'title': title,
            'url': url,
            'content': "",
            'links': [],
            'code_snippets': [],
            'metadata': {},
            'error': str(e)
        }


async def crawl_articles(articles: List[Dict[str, str]], max_concurrent: int = 3) -> List[Dict[str, any]]:
    """
    Crawl multiple articles concurrently.

    Args:
        articles: List of articles with 'title' and 'url' keys
        max_concurrent: Maximum number of concurrent crawls

    Returns:
        List of dictionaries with extracted content from each article
    """
    results = []

    # Process articles in batches to avoid overwhelming servers
    for i in range(0, len(articles), max_concurrent):
        batch = articles[i:i + max_concurrent]
        print(f"\nProcessing batch {i//max_concurrent + 1} ({len(batch)} articles)...")

        # Crawl batch concurrently
        batch_results = await asyncio.gather(*[crawl_article(article) for article in batch])
        results.extend(batch_results)

        # Add a small delay between batches
        if i + max_concurrent < len(articles):
            await asyncio.sleep(2)

    return results


def create_summary_dict(crawled_data: List[Dict[str, any]]) -> Dict[str, Dict[str, any]]:
    """
    Create a structured dictionary from crawled data for easy lookup.

    Args:
        crawled_data: List of crawled article data

    Returns:
        Dictionary with title as key and details as value
    """
    summary = {}

    for i, article_data in enumerate(crawled_data, 1):
        title = article_data['title']

        # Create a clean summary for this article
        details = {
            'url': article_data['url'],
            'content_preview': article_data['content'][:500] if article_data['content'] else "No content available",
            'content_length': article_data.get('content_length', 0),
            'has_code': len(article_data.get('code_snippets', [])) > 0,
            'reference_links_count': len(article_data.get('links', [])),
            'author': article_data.get('metadata', {}).get('author'),
            'published_date': article_data.get('metadata', {}).get('published_date'),
            'description': article_data.get('metadata', {}).get('description'),
            'references': article_data.get('links', [])[:10],  # Top 10 references
            'code_snippets': article_data.get('code_snippets', [])[:3],  # Top 3 code snippets
            'error': article_data.get('error')
        }

        summary[title] = details

    return summary


async def process_filtered_articles(articles: List[Dict[str, str]], max_concurrent: int = 3) -> Dict[str, Dict[str, any]]:
    """
    Main function to process filtered articles from search results.

    Args:
        articles: List of filtered articles from search.py
        max_concurrent: Maximum number of concurrent crawls

    Returns:
        Dictionary with title as key and aggregated details as value
    """
    print(f"Starting to crawl {len(articles)} articles...")

    # Crawl all articles
    crawled_data = await crawl_articles(articles, max_concurrent)

    # Create summary dictionary
    summary_dict = create_summary_dict(crawled_data)

    print(f"\nSuccessfully crawled {len(summary_dict)} articles")

    # Print statistics
    successful = sum(1 for data in crawled_data if not data['error'])
    with_content = sum(1 for data in crawled_data if data.get('content_length', 0) > 100)
    with_code = sum(1 for data in crawled_data if len(data.get('code_snippets', [])) > 0)

    print(f"Statistics:")
    print(f"  - Successful crawls: {successful}/{len(articles)}")
    print(f"  - Articles with content: {with_content}")
    print(f"  - Articles with code snippets: {with_code}")

    return summary_dict


if __name__ == "__main__":
    # Example usage with sample articles
    sample_articles = [
        {
            'title': 'Example Article About AI',
            'url': 'https://blog.langchain.com/'
        }
    ]

    result = asyncio.run(process_filtered_articles(sample_articles, max_concurrent=2))

    # Print results
    print("\n" + "="*80)
    print("CRAWLED DATA SUMMARY")
    print("="*80)

    for title, details in result.items():
        print(f"\nTitle: {title}")
        print(f"URL: {details['url']}")
        print(f"Content Length: {details['content_length']} characters")
        print(f"Author: {details['author']}")
        print(f"Published: {details['published_date']}")
        print(f"Reference Links: {details['reference_links_count']}")
        print(f"Has Code: {details['has_code']}")
        print(f"Content Preview: {details['content_preview'][:200]}...")

        if details['references']:
            print(f"\nTop References:")
            for ref in details['references'][:3]:
                print(f"  - {ref['text']}: {ref['url']}")

