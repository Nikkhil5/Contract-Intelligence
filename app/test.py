import requests
import requests
import os

from dotenv import load_dotenv
load_dotenv() 
PPLX_API_KEY = os.getenv("PPLX_API_KEY")
HEADERS = {
    "Authorization": f"Bearer {PPLX_API_KEY}",
    "Content-Type": "application/json"
}

print("PPLX_API_KEY:", PPLX_API_KEY)
headers = {"Authorization": f"Bearer {PPLX_API_KEY}"}
data = {
    "model": "sonar-pro",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 100,
    "temperature": 0.7
}
r = requests.post("https://api.perplexity.ai/chat/completions", headers=headers, json=data, timeout=10)
print(r.json())
