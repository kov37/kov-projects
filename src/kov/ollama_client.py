import requests
import json
from typing import Iterator, Dict, Any, List, Optional


class OllamaClient:
    def __init__(self, host: str, model: str, temperature: float = 0.7):
        self.host = host.rstrip('/')
        self.model = model
        self.temperature = temperature
        
    def chat(self, messages: List[Dict[str, str]], tools: Optional[List[Dict]] = None, 
             stream: bool = True) -> Iterator[Dict[str, Any]]:
        """Send chat request to Ollama with optional tool definitions."""
        url = f"{self.host}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "options": {"temperature": self.temperature}
        }
        
        if tools:
            payload["tools"] = tools
            
        response = requests.post(url, json=payload, stream=stream)
        response.raise_for_status()
        
        if stream:
            for line in response.iter_lines():
                if line:
                    yield json.loads(line)
        else:
            yield response.json()
    
    def test_connection(self) -> bool:
        """Test if Ollama is accessible."""
        try:
            response = requests.get(f"{self.host}/api/tags")
            return response.status_code == 200
        except:
            return False
