import json
from pathlib import Path
import httpx
from .base import AIProvider
from app.schemas.analysis import AnalysisOutput


class LLMProvider(AIProvider):
    def __init__(self, api_key, base_url, model):
        if not api_key or not model:
            raise ValueError("AI_API_KEY and AI_MODEL are required")
        self.api_key, self.base_url, self.model_name = api_key, base_url.rstrip("/"), model

    async def analyze_comment(self, context):
        prompt = Path(__file__).with_name("prompt.txt").read_text(encoding="utf-8")
        async with httpx.AsyncClient(timeout=60) as client:
            result = await client.post(
                self.base_url + "/chat/completions",
                headers={"Authorization": "Bearer " + self.api_key},
                json={
                    "model": self.model_name,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {
                            "role": "system",
                            "content": prompt
                            + "\nJSON schema:\n"
                            + json.dumps(AnalysisOutput.model_json_schema()),
                        },
                        {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
                    ],
                },
            )
            result.raise_for_status()
            return result.json()["choices"][0]["message"]["content"]
