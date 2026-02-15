import json
from langchain_community.document_loaders import AsyncChromiumLoader
from bs4 import BeautifulSoup
from typing import List, Dict, Optional

from core.openai_client import AzureOpenAIClientFactory
from core.settings import Settings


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


def filter_articles_with_llm(articles: List[Dict[str, str]], settings: Optional[Settings] = None) -> List[Dict[str, str]]:
    """
    Filter articles using LLM to determine relevance based on user interests.

    User interests:
    - AI and Machine Learning
    - Software Architecture
    - Software Development
    - AI disruptions in industry

    Args:
        articles: List of articles with 'title' and 'url' keys
        settings: Optional Settings object for Azure OpenAI configuration

    Returns:
        Filtered list of relevant articles
    """
    if not articles:
        return []

    # Create the LLM client
    client_factory = AzureOpenAIClientFactory.create(settings)
    client = client_factory.get_client()

    # Get deployment name from client factory settings
    deployment_name = client_factory.settings.azure_openai_deployment_name

    # Prepare the prompt with all article titles
    article_list = "\n".join([f"{i+1}. {article['title']}" for i, article in enumerate(articles)])

    system_prompt = """You are an intelligent content filter for a technologist interested in:
- AI and Machine Learning
- Software Architecture and Design Patterns
- Software Development (tools, frameworks, best practices)
- AI disruptions and transformations in various industries
- Tech innovations and breakthroughs

Your task is to analyze article titles and determine which ones are relevant to these interests.
Return ONLY a JSON array of numbers representing the relevant article indices (1-based).

Example output format: [1, 3, 5, 7]

Be selective but not overly restrictive. Include articles that:
- Discuss AI applications, models, or research
- Cover software engineering topics, architecture, or development practices
- Highlight how AI is disrupting industries
- Present new tools, frameworks, or technologies for developers
- Discuss programming languages, databases, or infrastructure

Exclude articles about:
- General business news unrelated to tech
- Politics (unless directly related to tech policy)
- Entertainment, sports, or lifestyle
- Pure hardware reviews (unless related to AI/ML development)
"""

    user_prompt = f"""Analyze these article titles and return the indices of articles relevant to the user's interests:

{article_list}

Return ONLY a JSON array of numbers, nothing else."""

    try:
        # Call the LLM
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[  # type: ignore
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )

        # Parse the response
        response_text = response.choices[0].message.content.strip()
        print(f"\nLLM Filter Response: {response_text}")

        # Extract JSON array from response
        # Handle cases where LLM might add extra text
        if '[' in response_text and ']' in response_text:
            start_idx = response_text.index('[')
            end_idx = response_text.rindex(']') + 1
            json_text = response_text[start_idx:end_idx]
            relevant_indices = json.loads(json_text)
        else:
            relevant_indices = json.loads(response_text)

        # Filter articles based on LLM response
        filtered_articles = []
        for idx in relevant_indices:
            if 1 <= idx <= len(articles):
                article = articles[idx - 1]
                article['relevance_score'] = 'relevant'
                filtered_articles.append(article)

        print(f"Filtered {len(filtered_articles)} relevant articles out of {len(articles)}")
        return filtered_articles

    except Exception as e:
        print(f"Error filtering articles with LLM: {e}")
        print("Returning all articles without filtering")
        return articles



async def search_hacker_news(query: str = "", max_pages: int = 1, use_llm_filter: bool = True, settings: Optional[Settings] = None) -> List[Dict[str, str]]:
    """
    Search Hacker News articles with pagination support and intelligent filtering.

    Args:
        query: Filter articles by keyword (case-insensitive)
        max_pages: Maximum number of pages to fetch (default: 1)
        use_llm_filter: Whether to use LLM for intelligent filtering (default: True)
        settings: Optional Settings object for Azure OpenAI configuration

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

    # Apply LLM filtering if enabled
    if use_llm_filter and all_articles:
        print(f"\nApplying LLM filtering to {len(all_articles)} articles...")
        all_articles = filter_articles_with_llm(all_articles, settings)

    return all_articles
