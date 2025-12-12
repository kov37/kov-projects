import time
from typing import Dict, List
from urllib.parse import urljoin, urlparse
from .tool_registry import Tool, RiskLevel, ToolRegistry

# Optional imports - gracefully handle missing dependencies
try:
    from ddgs import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False
    print("Warning: ddgs not available. Web search tools will be disabled.")

try:
    import trafilatura
    import requests
    from bs4 import BeautifulSoup
    WEB_TOOLS_AVAILABLE = True
except ImportError:
    WEB_TOOLS_AVAILABLE = False
    print("Warning: Web scraping tools not available.")


class WebCache:
    """Simple in-memory cache for web content."""
    def __init__(self, ttl=300, max_size=50):
        self.cache = {}
        self.ttl = ttl
        self.max_size = max_size
        self.access_times = {}
    
    def get(self, key):
        if key in self.cache:
            timestamp, value = self.cache[key]
            if time.time() - timestamp < self.ttl:
                self.access_times[key] = time.time()
                return value
            else:
                del self.cache[key]
        return None
    
    def set(self, key, value):
        if len(self.cache) >= self.max_size:
            oldest = min(self.access_times.items(), key=lambda x: x[1])[0]
            del self.cache[oldest]
            del self.access_times[oldest]
        self.cache[key] = (time.time(), value)
        self.access_times[key] = time.time()


# Global cache instance
_web_cache = WebCache()


def web_search(query: str, max_results: int = 5, **kwargs) -> str:
    """Search the web using DuckDuckGo."""
    # Ignore extra kwargs that LLM might pass
    try:
        # Ensure max_results is an integer
        max_results = int(max_results) if max_results else 5
        
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        
        if not results:
            return "No results found."
        
        output = []
        for i, result in enumerate(results, 1):
            output.append(f"{i}. {result['title']}")
            output.append(f"   URL: {result['href']}")
            output.append(f"   {result['body']}")
            output.append("")
        
        return "\n".join(output)
    except Exception as e:
        return f"Error searching: {str(e)}"


def fetch_webpage(url: str, **kwargs) -> str:
    """Fetch and extract clean content from a webpage."""
    # Ignore extra kwargs that LLM might pass
    
    # Check cache first
    cached = _web_cache.get(url)
    if cached:
        return f"[Cached]\n\n{cached}"
    
    try:
        # Validate URL
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return "Error: Invalid URL"
        
        # Fetch with timeout
        response = requests.get(url, timeout=10, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; JARVIS/1.0)'
        })
        response.raise_for_status()
        
        # Check size
        if len(response.content) > 1024 * 1024:  # 1MB
            return "Error: Content too large (>1MB)"
        
        # Extract content
        content = trafilatura.extract(response.text, include_comments=False)
        
        if not content:
            return "Error: Could not extract content from page"
        
        # Get metadata
        metadata = trafilatura.extract_metadata(response.text)
        
        # Build output
        output = []
        if metadata and metadata.title:
            output.append(f"Title: {metadata.title}")
        output.append(f"URL: {url}")
        if metadata and metadata.author:
            output.append(f"Author: {metadata.author}")
        if metadata and metadata.date:
            output.append(f"Date: {metadata.date}")
        output.append("")
        output.append(content[:5000])  # Limit to 5000 chars
        
        result = "\n".join(output)
        
        # Cache result
        _web_cache.set(url, result)
        
        return result
    except requests.Timeout:
        return "Error: Request timed out"
    except requests.RequestException as e:
        return f"Error fetching page: {str(e)}"
    except Exception as e:
        return f"Error: {str(e)}"


def extract_links(url: str, **kwargs) -> str:
    """Extract all links from a webpage."""
    # Ignore extra kwargs that LLM might pass
    try:
        response = requests.get(url, timeout=10, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; JARVIS/1.0)'
        })
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        links = []
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text(strip=True)
            
            # Make absolute URL
            absolute_url = urljoin(url, href)
            
            # Filter out non-http links
            if absolute_url.startswith(('http://', 'https://')):
                links.append(f"{text or '(no text)'}: {absolute_url}")
        
        if not links:
            return "No links found on page"
        
        return "\n".join(links[:50])  # Limit to 50 links
    except Exception as e:
        return f"Error extracting links: {str(e)}"


def register_web_tools(registry: ToolRegistry):
    """Register web search and navigation tools."""
    
    registry.register(Tool(
        name="web_search",
        description="Search the web using DuckDuckGo. Returns titles, URLs, and snippets of top results.",
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        },
        risk_level=RiskLevel.MODERATE,
        handler=web_search
    ))
    
    registry.register(Tool(
        name="fetch_webpage",
        description="Fetch and extract clean text content from a webpage URL. Returns title, metadata, and main content.",
        parameters={
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch"
                }
            },
            "required": ["url"]
        },
        risk_level=RiskLevel.SAFE,
        handler=fetch_webpage
    ))
    
    registry.register(Tool(
        name="extract_links",
        description="Extract all links from a webpage. Returns list of links with anchor text.",
        parameters={
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to extract links from"
                }
            },
            "required": ["url"]
        },
        risk_level=RiskLevel.SAFE,
        handler=extract_links
    ))
