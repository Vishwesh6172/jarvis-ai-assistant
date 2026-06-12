"""
Internet Connector - Web scraping and real-time information access
"""

import asyncio
import aiohttp
import requests
from bs4 import BeautifulSoup
import feedparser
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import random
import time

from ..utils.security import SecurityManager


class InternetConnector:
    """
    Handles all internet connectivity and information gathering
    
    Features:
    - Real-time news fetching
    - Web scraping with rotating user agents
    - Academic research capabilities
    - Weather information
    - Social media monitoring
    - Search engine integration
    - RSS feed monitoring
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("InternetConnector")
        self.session = None
        self.driver = None
        self.security = SecurityManager(config)
        
        # User agents for rotation
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        ]
        
        # News sources
        self.news_sources = [
            "https://newsapi.org/v2/top-headlines",
            "https://feeds.bbci.co.uk/news/rss.xml",
            "https://rss.cnn.com/rss/edition.rss",
            "https://feeds.reuters.com/reuters/topNews",
            "https://techcrunch.com/feed/"
        ]
        
        # Academic search engines
        self.academic_sources = [
            "https://scholar.google.com/scholar",
            "https://www.semanticscholar.org/api/v1/paper/search",
            "https://api.crossref.org/works"
        ]
        
        self.monitoring_active = False
        self.cached_data = {}
        
    async def start_monitoring(self):
        """Start background monitoring of news and information sources"""
        self.monitoring_active = True
        await self._initialize_session()
        
        # Start background tasks
        asyncio.create_task(self._monitor_news())
        asyncio.create_task(self._clear_cache_periodically())
        
        self.logger.info("Internet monitoring started")
    
    async def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        if self.session:
            await self.session.close()
        if self.driver:
            self.driver.quit()
        
        self.logger.info("Internet monitoring stopped")
    
    async def _initialize_session(self):
        """Initialize HTTP session with proper headers"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': random.choice(self.user_agents)}
        )
    
    def _get_selenium_driver(self):
        """Initialize Selenium WebDriver for dynamic content scraping"""
        if not self.driver:
            options = Options()
            options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument(f"--user-agent={random.choice(self.user_agents)}")
            
            try:
                self.driver = webdriver.Chrome(options=options)
                self.logger.info("Selenium WebDriver initialized")
            except Exception as e:
                self.logger.warning(f"Could not initialize Selenium: {e}")
                self.driver = None
        
        return self.driver
    
    async def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search the internet for information about a query
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            
        Returns:
            List of search results with title, url, snippet, etc.
        """
        try:
            # Use multiple search engines
            results = []
            
            # Google search (using requests to avoid API limits)
            google_results = await self._search_google(query, max_results // 2)
            results.extend(google_results)
            
            # DuckDuckGo search
            ddg_results = await self._search_duckduckgo(query, max_results // 2)
            results.extend(ddg_results)
            
            # Remove duplicates and return
            unique_results = self._deduplicate_results(results)
            
            return unique_results[:max_results]
            
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            return []
    
    async def _search_google(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Search Google (web scraping approach)"""
        try:
            search_url = f"https://www.google.com/search?q={query}"
            
            if not self.session:
                await self._initialize_session()
            
            async with self.session.get(search_url) as response:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                results = []
                for result in soup.find_all('div', class_='g')[:max_results]:
                    title_elem = result.find('h3')
                    link_elem = result.find('a')
                    snippet_elem = result.find('span', class_='st')
                    
                    if title_elem and link_elem:
                        results.append({
                            'title': title_elem.get_text(),
                            'url': link_elem.get('href'),
                            'snippet': snippet_elem.get_text() if snippet_elem else '',
                            'source': 'Google'
                        })
                
                return results
                
        except Exception as e:
            self.logger.error(f"Google search failed: {e}")
            return []
    
    async def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Search DuckDuckGo"""
        try:
            # DuckDuckGo API approach
            ddg_url = f"https://api.duckduckgo.com/?q={query}&format=json&no_html=1&skip_disambig=1"
            
            async with self.session.get(ddg_url) as response:
                data = await response.json()
                results = []
                
                # Process results
                for result in data.get('Results', [])[:max_results]:
                    results.append({
                        'title': result.get('Text', ''),
                        'url': result.get('FirstURL', ''),
                        'snippet': result.get('Text', ''),
                        'source': 'DuckDuckGo'
                    })
                
                return results
                
        except Exception as e:
            self.logger.error(f"DuckDuckGo search failed: {e}")
            return []
    
    async def get_latest_news(self, category: str = "general") -> List[Dict[str, Any]]:
        """
        Get latest news from various sources
        
        Args:
            category: News category (general, technology, science, etc.)
            
        Returns:
            List of news articles
        """
        cache_key = f"news_{category}"
        
        # Check cache first (refresh every 15 minutes)
        if (cache_key in self.cached_data and 
            datetime.now() - self.cached_data[cache_key]['timestamp'] < timedelta(minutes=15)):
            return self.cached_data[cache_key]['data']
        
        try:
            news_articles = []
            
            # Fetch from RSS feeds
            for source_url in self.news_sources:
                try:
                    feed = feedparser.parse(source_url)
                    
                    for entry in feed.entries[:5]:  # Top 5 from each source
                        article = {
                            'title': entry.get('title', ''),
                            'url': entry.get('link', ''),
                            'summary': entry.get('summary', ''),
                            'published': entry.get('published', ''),
                            'source': feed.feed.get('title', 'Unknown'),
                            'timestamp': datetime.now().isoformat()
                        }
                        news_articles.append(article)
                        
                except Exception as e:
                    self.logger.warning(f"Failed to fetch from {source_url}: {e}")
            
            # Sort by recency
            news_articles.sort(key=lambda x: x.get('published', ''), reverse=True)
            
            # Cache the results
            self.cached_data[cache_key] = {
                'data': news_articles[:20],  # Keep top 20 articles
                'timestamp': datetime.now()
            }
            
            return news_articles[:20]
            
        except Exception as e:
            self.logger.error(f"Failed to get latest news: {e}")
            return []
    
    async def get_weather(self, location: str = None) -> Dict[str, Any]:
        """Get weather information"""
        # This would integrate with weather APIs
        # For demonstration, returning mock data
        
        return {
            'location': location or 'Current Location',
            'temperature': '22°C',
            'condition': 'Partly Cloudy',
            'humidity': '65%',
            'wind_speed': '10 km/h',
            'forecast': [
                {'day': 'Today', 'high': '24°C', 'low': '18°C', 'condition': 'Sunny'},
                {'day': 'Tomorrow', 'high': '26°C', 'low': '20°C', 'condition': 'Cloudy'}
            ]
        }
    
    async def search_academic(self, query: str) -> List[Dict[str, Any]]:
        """
        Search academic sources for research information
        
        Args:
            query: Research query
            
        Returns:
            List of academic articles and papers
        """
        try:
            # This would integrate with academic APIs like Google Scholar, arXiv, etc.
            # For now, returning structured mock data
            
            return [
                {
                    'title': f'Academic Research on: {query}',
                    'authors': ['Dr. Smith', 'Dr. Johnson'],
                    'year': '2023',
                    'journal': 'Journal of Advanced Studies',
                    'abstract': f'Comprehensive study on {query} with detailed analysis...',
                    'url': 'https://example-academic-source.com',
                    'citations': 45,
                    'source': 'Google Scholar'
                }
            ]
            
        except Exception as e:
            self.logger.error(f"Academic search failed: {e}")
            return []
    
    async def scrape_website(self, url: str, extract_text: bool = True) -> Dict[str, Any]:
        """
        Scrape content from a website
        
        Args:
            url: Website URL to scrape
            extract_text: Whether to extract readable text
            
        Returns:
            Scraped content and metadata
        """
        try:
            # Use requests for static content
            headers = {'User-Agent': random.choice(self.user_agents)}
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            result = {
                'url': url,
                'title': soup.title.string if soup.title else 'No title',
                'status_code': response.status_code,
                'timestamp': datetime.now().isoformat()
            }
            
            if extract_text:
                # Remove script and style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                
                # Extract text content
                text = soup.get_text()
                # Clean up text
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                text = ' '.join(chunk for chunk in chunks if chunk)
                
                result['content'] = text[:5000]  # Limit content size
            
            return result
            
        except Exception as e:
            self.logger.error(f"Website scraping failed for {url}: {e}")
            return {'url': url, 'error': str(e), 'timestamp': datetime.now().isoformat()}
    
    async def monitor_social_media(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """
        Monitor social media for mentions of keywords
        (This would integrate with Twitter API, Reddit API, etc.)
        """
        try:
            # Mock implementation - would integrate with actual social media APIs
            return [
                {
                    'platform': 'Twitter',
                    'content': f'Recent tweet about {keywords[0]}',
                    'author': '@example_user',
                    'timestamp': datetime.now().isoformat(),
                    'engagement': {'likes': 15, 'retweets': 3}
                }
            ]
        except Exception as e:
            self.logger.error(f"Social media monitoring failed: {e}")
            return []
    
    async def _monitor_news(self):
        """Background task to continuously monitor news sources"""
        while self.monitoring_active:
            try:
                await self.get_latest_news()  # This will cache the results
                await asyncio.sleep(300)  # Check every 5 minutes
            except Exception as e:
                self.logger.error(f"News monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def _clear_cache_periodically(self):
        """Clear old cached data periodically"""
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                expired_keys = []
                
                for key, data in self.cached_data.items():
                    if current_time - data['timestamp'] > timedelta(hours=1):
                        expired_keys.append(key)
                
                for key in expired_keys:
                    del self.cached_data[key]
                
                await asyncio.sleep(3600)  # Clean every hour
                
            except Exception as e:
                self.logger.error(f"Cache cleaning error: {e}")
                await asyncio.sleep(3600)
    
    def _deduplicate_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate results based on URL"""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            url = result.get('url', '')
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
        
        return unique_results
    
    def is_ready(self) -> bool:
        """Check if the internet connector is ready"""
        return self.session is not None and not self.session.closed