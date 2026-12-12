# MissionRadar Free  --  Client Groq API (LLM Judge Gratuit)
# Llama-3.1-70B / Mixtral-8x7B - 14,400 req/jour gratuites

import os
import json
import logging
from typing import Dict, Any, Optional
from groq import Groq

logger = logging.getLogger(__name__)


class GroqClient:
    """Client Groq avec gestion erreurs, retry, formats JSON"""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY requis (gratuit sur console.groq.com)")

        self.client = Groq(api_key=self.api_key)
        self.model = model or "llama-3.1-70b-versatile"  # ou "mixtral-8x7b-32768"
        self.max_tokens = 2048
        self.temperature = 0.1

    def judge_matching(
        self,
        prompt: str,
        schema: Dict = None,
        max_retries: int = 2
    ) -> Dict[str, Any]:
        """Appel LLM Judge pour evaluation matching"""

        messages = [
            {"role": "system", "content": "Tu es un expert recrutement freelance Data/BI/Oracle. Evalue l'adequation profil/mission. Reponds UNIQUEMENT en JSON valide."},
            {"role": "user", "content": prompt}
        ]

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    response_format={"type": "json_object"} if schema else None
                )

                content = response.choices[0].message.content.strip()

                # Parse JSON
                try:
                    result = json.loads(content)
                    return result
                except json.JSONDecodeError as e:
                    # Tentative extraction
                    result = self._extract_json(content)
                    if result:
                        return result
                    raise ValueError(f"JSON invalide: {e}")

            except Exception as e:
                last_error = e
                logger.warning(f"Groq attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    continue

        raise RuntimeError(f"Groq judge failed after {max_retries + 1} attempts: {last_error}")

    def _extract_json(self, text: str) -> Optional[Dict]:
        """Extraction JSON depuis texte"""
        start = text.find('{')
        end = text.rfind('}')
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                pass
        return None


# Instance singleton
_groq_client = None

def get_groq_client() -> GroqClient:
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqClient()
    return _groq_client