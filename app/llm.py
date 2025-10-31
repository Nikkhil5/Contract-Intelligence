import requests
import os
import json
import re
from typing import Any, Dict, List
from dotenv import load_dotenv

load_dotenv()
PPLX_API_KEY = os.getenv("PPLX_API_KEY")
HEADERS = {
    "Authorization": f"Bearer {PPLX_API_KEY}",
    "Content-Type": "application/json"
}

DEFAULT_FIELDS = {
    "parties": [],
    "effective_date": "",
    "term": "",
    "governing_law": "",
    "payment_terms": "",
    "termination": "",
    "auto_renewal": "",
    "confidentiality": "",
    "indemnity": "",
    "liability_cap": "",
    "signatories": []
}

def _load_prompt(filename: str) -> str:
    base_dir = os.path.dirname(__file__)
    prompt_path = os.path.join(base_dir, "prompts", filename)
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()

def _call_llm(prompt: str) -> str:
    url = "https://api.perplexity.ai/chat/completions"
    data = {
        "model": "sonar-pro",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 800,
        "temperature": 0.2
    }
    try:
        response = requests.post(url, headers=HEADERS, json=data, timeout=30)
        response.raise_for_status()
        content = response.json().get("choices", [{}])[0].get("message", {}).get("content", "")
        return content if content else "LLM returned empty response."
    except Exception as e:
        return f"LLM API error: {str(e)}"

def _extract_json_block(text: str) -> str:
    # Remove codefences/backticks, find main JSON object
    text = text.strip()
    text = re.sub(r"^``````$", "", text, flags=re.IGNORECASE | re.DOTALL)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        block = text[start:end+1].strip()
        return block
    return text

def _parse_json_loose(text: str):
    block = _extract_json_block(text)
    try:
        return json.loads(block), None
    except Exception as e:
        # Try trailing comma fix, best effort
        try:
            block2 = re.sub(",\s*}", "}", block)
            return json.loads(block2), None
        except Exception:
            return None, f"JSON parse failed: {e} | Raw: {block[:300]}..."

def extract_fields_with_llm(contract_text: str) -> Dict[str, Any]:
    prompt = _load_prompt("extract_fields.txt").replace("{contract}", contract_text)
    result = _call_llm(prompt)
    parsed, err = _parse_json_loose(result)
    if err or not parsed:
        print("LLM returned non-JSON:", result)
        return DEFAULT_FIELDS
    # ensure all keys present
    for k in DEFAULT_FIELDS:
        if k not in parsed:
            parsed[k] = DEFAULT_FIELDS[k]
    # signatories patch
    if isinstance(parsed.get("signatories", []), list):
        parsed["signatories"] = [
            s if isinstance(s, dict) else {"name": s, "role": ""}
            for s in parsed["signatories"]
        ]
    return parsed

def audit_risks_with_llm(contract_text: str) -> List[Dict[str, Any]]:
    prompt = _load_prompt("audit.txt").replace("{contract}", contract_text)
    result = _call_llm(prompt)
    parsed, err = _parse_json_loose(result)
    if err or not parsed:
        print("LLM returned non-JSON:", result)
        return []
    findings = parsed.get("findings", [])
    if not isinstance(findings, list):
        return []
    # Patch if findings elements are not dicts
    return [f for f in findings if isinstance(f, dict)]

def answer_question_with_llm(context: str, question: str) -> (str, List[Dict[str, Any]]):
    prompt = _load_prompt("ask.txt").replace("{context}", context).replace("{question}", question)
    result = _call_llm(prompt)
    answer = result if result else "No answer produced."
    # Citations are built in main.py based on retrieval; return empty here
    return answer, []
