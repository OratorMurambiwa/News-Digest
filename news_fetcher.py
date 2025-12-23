import feedparser
import requests
from datetime import datetime
from typing import List, Dict
import time

class NewsFetcher:
    def __init__(self):
        self.feeds = {
            'World': [
                'http://feeds.bbci.co.uk/news/world/rss.xml',
                'http://rss.cnn.com/rss/edition_world.rss',
                'https://www.reuters.com/rssfeed/worldNews',
                'https://www.aljazeera.com/xml/rss/all.xml',
            ],
            'Business': [
                'http://feeds.bbci.co.uk/news/business/rss.xml',
                'http://rss.cnn.com/rss/money_latest.rss',
                'https://www.reuters.com/rssfeed/businessNews',
                'https://feeds.bloomberg.com/markets/news.rss',
            ],
            'Tech': [
                'http://feeds.bbci.co.uk/news/technology/rss.xml',
                'http://rss.cnn.com/rss/edition_technology.rss',
                'https://techcrunch.com/feed/',
                'https://www.theverge.com/rss/index.xml',
            ],
            'Science': [
                'http://feeds.bbci.co.uk/news/science_and_environment/rss.xml',
                'https://www.sciencedaily.com/rss/top.xml',
                'https://www.newscientist.com/feed/home',
            ]
        }
    
    def fetch_feed(self, url: str, timeout: int = 10) -> List[Dict]:
        """Fetch and parse a single RSS feed"""
        articles = []
        try:
            response = requests.get(url, timeout=timeout, headers={'User-Agent': 'NewsDigestAgent/1.0'})
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries[:15]:  # Limit to 15 per feed
                try:
                    pub_date = entry.get('published_parsed') or entry.get('updated_parsed')
                    if pub_date:
                        pub_date = datetime(*pub_date[:6])
                    else:
                        pub_date = datetime.now()
                    
                    article = {
                        'title': entry.get('title', 'No Title'),
                        'link': entry.get('link', ''),
                        'description': entry.get('summary', entry.get('description', '')),
                        'published': pub_date,
                        'source': feed.feed.get('title', url.split('/')[2])
                    }
                    articles.append(article)
                except Exception as e:
                    continue
                    
        except Exception as e:
            print(f"Error fetching {url}: {str(e)}")
        
        return articles
    
    def fetch_all_news(self) -> Dict[str, List[Dict]]:
        """Fetch news from all categories"""
        all_news = {}
        
        for category, urls in self.feeds.items():
            category_articles = []
            for url in urls:
                articles = self.fetch_feed(url)
                category_articles.extend(articles)
                time.sleep(0.5)  # Be polite to servers
            
            all_news[category] = category_articles
        
        return all_news