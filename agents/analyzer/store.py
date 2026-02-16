"""
Storage module for persisting crawled article data to SQLite database.
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Optional


class ArticleStore:
    """Manages storage and retrieval of article data in SQLite database."""

    def __init__(self, db_path: str = "search_data.db"):
        """
        Initialize the ArticleStore.

        Args:
            db_path: Path to the SQLite database file (default: search_data.db at project root)
        """
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize the database and create tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create articles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    content TEXT,
                    content_length INTEGER,
                    author TEXT,
                    published_date TEXT,
                    description TEXT,
                    has_code BOOLEAN,
                    reference_links_count INTEGER,
                    error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create article_references table for storing article links
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS article_references (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id INTEGER NOT NULL,
                    link_text TEXT,
                    link_url TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
                )
            """)

            # Create code_snippets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS code_snippets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id INTEGER NOT NULL,
                    snippet TEXT NOT NULL,
                    snippet_order INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
                )
            """)

            # Create indexes for better query performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_created_at ON articles(created_at)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_article_references_article_id ON article_references(article_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_code_snippets_article_id ON code_snippets(article_id)
            """)

            conn.commit()
            print(f"✓ Database initialized at: {self.db_path}")

    def insert_article(self, article_data: Dict) -> int:
        """
        Insert a single article into the database.

        Args:
            article_data: Dictionary containing article information from blog_crawler

        Returns:
            int: The ID of the inserted article
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Check if article already exists
            cursor.execute("SELECT id FROM articles WHERE url = ?", (article_data['url'],))
            existing = cursor.fetchone()

            if existing:
                # Update existing article
                article_id = existing[0]
                cursor.execute("""
                    UPDATE articles 
                    SET title = ?, content = ?, content_length = ?, author = ?,
                        published_date = ?, description = ?, has_code = ?,
                        reference_links_count = ?, error = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    article_data['title'],
                    article_data.get('content', ''),
                    article_data.get('content_length', 0),
                    article_data.get('metadata', {}).get('author'),
                    article_data.get('metadata', {}).get('published_date'),
                    article_data.get('metadata', {}).get('description'),
                    len(article_data.get('code_snippets', [])) > 0,
                    len(article_data.get('links', [])),
                    article_data.get('error'),
                    datetime.now().isoformat(),
                    article_id
                ))

                # Delete old references and code snippets
                cursor.execute("DELETE FROM article_references WHERE article_id = ?", (article_id,))
                cursor.execute("DELETE FROM code_snippets WHERE article_id = ?", (article_id,))
            else:
                # Insert new article
                cursor.execute("""
                    INSERT INTO articles (
                        title, url, content, content_length, author, published_date,
                        description, has_code, reference_links_count, error
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    article_data['title'],
                    article_data['url'],
                    article_data.get('content', ''),
                    article_data.get('content_length', 0),
                    article_data.get('metadata', {}).get('author'),
                    article_data.get('metadata', {}).get('published_date'),
                    article_data.get('metadata', {}).get('description'),
                    len(article_data.get('code_snippets', [])) > 0,
                    len(article_data.get('links', [])),
                    article_data.get('error')
                ))
                article_id = cursor.lastrowid

            # Insert references
            for link in article_data.get('links', []):
                cursor.execute("""
                    INSERT INTO article_references (article_id, link_text, link_url)
                    VALUES (?, ?, ?)
                """, (article_id, link.get('text', ''), link.get('url', '')))

            # Insert code snippets
            for idx, snippet in enumerate(article_data.get('code_snippets', [])):
                cursor.execute("""
                    INSERT INTO code_snippets (article_id, snippet, snippet_order)
                    VALUES (?, ?, ?)
                """, (article_id, snippet, idx))

            conn.commit()
            return article_id

    def insert_articles_batch(self, articles_data: List[Dict], clear_existing: bool = True) -> int:
        """
        Insert multiple articles into the database.

        Args:
            articles_data: List of article dictionaries from blog_crawler
            clear_existing: If True, clears all existing data before inserting (default: True)

        Returns:
            int: Number of articles inserted/updated
        """
        # Clear all existing data first
        if clear_existing:
            print("🗑️  Clearing existing data from database...")
            self.clear_all_data(silent=True)
            print("✓ Existing data cleared")

        count = 0
        for article_data in articles_data:
            try:
                self.insert_article(article_data)
                count += 1
            except Exception as e:
                print(f"Error inserting article '{article_data.get('title', 'Unknown')}': {e}")

        print(f"✓ Inserted {count} new articles in database")
        return count

    def get_article_by_url(self, url: str) -> Optional[Dict]:
        """
        Retrieve an article by its URL.

        Args:
            url: The URL of the article

        Returns:
            Dictionary with article data or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM articles WHERE url = ?", (url,))
            row = cursor.fetchone()

            if not row:
                return None

            article = dict(row)

            # Get references
            cursor.execute("""
                SELECT link_text, link_url FROM article_references 
                WHERE article_id = ?
            """, (article['id'],))
            article['references'] = [
                {'text': r['link_text'], 'url': r['link_url']}
                for r in cursor.fetchall()
            ]

            # Get code snippets
            cursor.execute("""
                SELECT snippet FROM code_snippets 
                WHERE article_id = ? 
                ORDER BY snippet_order
            """, (article['id'],))
            article['code_snippets'] = [r['snippet'] for r in cursor.fetchall()]

            return article

    def get_all_articles(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Retrieve all articles from the database.

        Args:
            limit: Maximum number of articles to retrieve
            offset: Number of articles to skip

        Returns:
            List of article dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM articles 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            """, (limit, offset))

            articles = []
            for row in cursor.fetchall():
                article = dict(row)

                # Get references
                cursor.execute("""
                    SELECT link_text, link_url FROM article_references 
                    WHERE article_id = ?
                """, (article['id'],))
                article['references'] = [
                    {'text': r['link_text'], 'url': r['link_url']}
                    for r in cursor.fetchall()
                ]

                # Get code snippets
                cursor.execute("""
                    SELECT snippet FROM code_snippets 
                    WHERE article_id = ? 
                    ORDER BY snippet_order
                """, (article['id'],))
                article['code_snippets'] = [r['snippet'] for r in cursor.fetchall()]

                articles.append(article)

            return articles

    def search_articles(self, query: str) -> List[Dict]:
        """
        Search articles by title or content.

        Args:
            query: Search query string

        Returns:
            List of matching article dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM articles 
                WHERE title LIKE ? OR content LIKE ?
                ORDER BY created_at DESC
            """, (f'%{query}%', f'%{query}%'))

            articles = []
            for row in cursor.fetchall():
                article = dict(row)
                articles.append(article)

            return articles

    def get_statistics(self) -> Dict:
        """
        Get database statistics.

        Returns:
            Dictionary with statistics
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM articles")
            total_articles = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM articles WHERE has_code = 1")
            articles_with_code = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM article_references")
            total_references = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM code_snippets")
            total_snippets = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM articles WHERE error IS NOT NULL")
            articles_with_errors = cursor.fetchone()[0]

            cursor.execute("SELECT AVG(content_length) FROM articles WHERE content_length > 0")
            avg_content_length = cursor.fetchone()[0] or 0

            return {
                'total_articles': total_articles,
                'articles_with_code': articles_with_code,
                'total_references': total_references,
                'total_code_snippets': total_snippets,
                'articles_with_errors': articles_with_errors,
                'average_content_length': int(avg_content_length)
            }

    def delete_article(self, url: str) -> bool:
        """
        Delete an article by URL.

        Args:
            url: The URL of the article to delete

        Returns:
            True if deleted, False if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM articles WHERE url = ?", (url,))
            conn.commit()
            return cursor.rowcount > 0

    def clear_all_data(self, silent: bool = False):
        """Clear all data from the database (use with caution).

        Args:
            silent: If True, suppresses the confirmation message
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM code_snippets WHERE 1=1")
            cursor.execute("DELETE FROM article_references WHERE 1=1")
            cursor.execute("DELETE FROM articles WHERE 1=1")
            conn.commit()
            if not silent:
                print("✓ All data cleared from database")


def store_crawled_data(crawled_data: List[Dict], db_path: str = "search_data.db") -> int:
    """
    Convenience function to store crawled data from blog_crawler.

    Args:
        crawled_data: List of article dictionaries from blog_crawler
        db_path: Path to the database file

    Returns:
        Number of articles stored
    """
    store = ArticleStore(db_path)
    return store.insert_articles_batch(crawled_data)


if __name__ == "__main__":
    # Example usage and testing
    print("Testing ArticleStore...")

    # Initialize store
    store = ArticleStore("search_data.db")

    # Example article data
    sample_article = {
        'title': 'Test Article About AI',
        'url': 'https://example.com/test-article',
        'content': 'This is a test article about artificial intelligence and machine learning.',
        'content_length': 100,
        'metadata': {
            'author': 'John Doe',
            'published_date': '2026-02-15',
            'description': 'A test article'
        },
        'links': [
            {'text': 'Reference 1', 'url': 'https://example.com/ref1'},
            {'text': 'Reference 2', 'url': 'https://example.com/ref2'}
        ],
        'code_snippets': ['print("Hello World")', 'def test(): pass'],
        'error': None
    }

    # Insert article
    article_id = store.insert_article(sample_article)
    print(f"✓ Inserted article with ID: {article_id}")

    # Retrieve article
    retrieved = store.get_article_by_url('https://example.com/test-article')
    print(f"✓ Retrieved article: {retrieved['title']}")

    # Get statistics
    stats = store.get_statistics()
    print(f"\n📊 Database Statistics:")
    for key, value in stats.items():
        print(f"   - {key}: {value}")


