import json
from typing import Any, Dict

from config import OPENAI_MODEL_DOMAIN
from core.openai_wrapper import chat_completion


def analyze_domain(user_id: int, text: str) -> Dict[str, Any]:
    system_prompt = (
        "You are a universal domain detector for a study engine. "
        "Given some source text, you MUST answer with a single JSON object.\n\n"
        "Schema:\n"
        "{\n"
        '  \"domain\": \"math / physics / chemistry / biology / medicine / law / economics / history / psychology / literature / language-learning / programming / data science / engineering / philosophy / exam-general / other\",\n'
        '  \"subdomain\": \"more specific topic, e.g. calculus, WWII, Python loops, contracts law\",\n'
        '  \"confidence\": 0-1,\n'
        '  \"difficulty_estimate\": \"easy\" | \"medium\" | \"hard\",\n'
        '  \"summary\": \"1-2 sentence summary of the text\",\n'
        '  \"keywords\": [\"keyword1\", \"keyword2\", ...]\n'
        "}\n\n"
        "Rules:\n"
        "- ALWAYS return valid JSON (no comments, no trailing commas).\n"
        "- Keep summary short.\n"
        "- Choose the best domain and subdomain you can.\n"
    )

    user_prompt = f"Here is the source text:\n\n{text[:8000]}"

    try:
        resp = chat_completion(
            user_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=OPENAI_MODEL_DOMAIN,
            temperature=0,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content
        data = json.loads(content)
        data.setdefault("domain", "other")
        data.setdefault("subdomain", "general")
        data.setdefault("confidence", 0.5)
        data.setdefault("difficulty_estimate", "medium")
        data.setdefault("summary", "")
        data.setdefault("keywords", [])
        return data
    
    
    except Exception as e:
        print("🔥 DOMAIN DETECTION ERROR:", str(e))
        return {
            "domain": "other",
            "subdomain": "general",
            "confidence": 0.0,
            "difficulty_estimate": "medium",
            "summary": "",
            "keywords": [],
            "error": str(e),
        }
