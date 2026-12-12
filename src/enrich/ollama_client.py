# MissionRadar Free  --  Client Ollama Local
# Gestion connexion, pull modeles, generation JSON structure

import ollama
import json
import logging
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

from config import get_ollama_config

logger = logging.getLogger(__name__)

class OllamaClient:
    """Client wrapper pour Ollama avec gestion erreurs, retry, formats"""

    def __init__(self, host: Optional[str] = None):
        config = get_ollama_config()
        self.host = host or config.host
        self.client = ollama.Client(host=self.host)
        self.timeout = config.timeout_seconds
        self._available_models = None

    def list_models(self) -> List[str]:
        """Liste les modeles installes localement"""
        try:
            resp = self.client.list()
            return [m['name'] for m in resp.get('models', [])]
        except Exception as e:
            logger.error(f"Ollama list models failed: {e}")
            return []

    def pull_model(self, model_name: str) -> bool:
        """Pull un modele (streaming avec progression)"""
        try:
            logger.info(f"Pulling model {model_name}...")
            for progress in self.client.pull(model_name, stream=True):
                status = progress.get('status', '')
                if 'completed' in progress:
                    logger.info(f"  {status}: {progress.get('completed', 0)}/{progress.get('total', 0)}")
            logger.info(f"[OK] Model {model_name} pulled")
            self._available_models = None  # Invalidate cache
            return True
        except Exception as e:
            logger.error(f"[ERROR] Pull failed for {model_name}: {e}")
            return False

    def ensure_model(self, model_name: str, fallbacks: List[str] = None) -> str:
        """Assure qu'un modele est dispo, essaie fallbacks sinon"""
        available = self.list_models()

        if model_name in available:
            return model_name

        logger.info(f"Model {model_name} not found, pulling...")
        if self.pull_model(model_name):
            return model_name

        # Essayer fallbacks
        if fallbacks:
            for fb in fallbacks:
                if fb in available:
                    logger.info(f"Using fallback: {fb}")
                    return fb
                if self.pull_model(fb):
                    return fb

        raise RuntimeError(f"No model available: {model_name} + fallbacks {fallbacks}")

    def generate_json(
        self,
        model: str,
        prompt: str,
        schema: Optional[Dict] = None,
        options: Optional[Dict] = None,
        max_retries: int = 2
    ) -> Dict[str, Any]:
        """Genere JSON structure avec validation"""

        model = self.ensure_model(model)

        opts = {
            "temperature": 0.1,
            "num_predict": 2048,
            "format": "json",
            **(options or {})
        }

        # Ajouter instruction schema si fourni
        full_prompt = prompt
        if schema:
            full_prompt += f"\n\nReponds UNIQUEMENT en JSON valide selon ce schema:\n{json.dumps(schema, ensure_ascii=False)}"

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                resp = self.client.generate(
                    model=model,
                    prompt=full_prompt,
                    options=opts
                )

                content = resp.get('response', '').strip()
                if not content:
                    raise ValueError("Empty response")

                # Parse JSON
                try:
                    result = json.loads(content)
                    return result
                except json.JSONDecodeError as e:
                    # Tentative extraction JSON depuis texte
                    result = self._extract_json(content)
                    if result:
                        return result
                    raise ValueError(f"Invalid JSON: {e}")

            except Exception as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    continue

        raise RuntimeError(f"Ollama generate_json failed after {max_retries + 1} attempts: {last_error}")

    def generate_text(
        self,
        model: str,
        prompt: str,
        options: Optional[Dict] = None
    ) -> str:
        """Genere texte libre"""
        model = self.ensure_model(model)

        opts = {
            "temperature": 0.1,
            "num_predict": 1024,
            **(options or {})
        }

        resp = self.client.generate(model=model, prompt=prompt, options=opts)
        return resp.get('response', '').strip()

    def embed(self, model: str, text: str) -> List[float]:
        """Genere embedding pour un texte"""
        model = self.ensure_model(model)
        resp = self.client.embeddings(model=model, prompt=text)
        return resp.get('embedding', [])

    def embed_batch(self, model: str, texts: List[str]) -> List[List[float]]:
        """Embeddings batch (sequentiel pour l'instant)"""
        return [self.embed(model, t) for t in texts]

    def _extract_json(self, text: str) -> Optional[Dict]:
        """Tente d'extraire JSON depuis texte libre"""
        # Chercher premier { et dernier }
        start = text.find('{')
        end = text.rfind('}')
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                pass
        return None


# Instance singleton
_client = None

def get_ollama_client() -> OllamaClient:
    global _client
    if _client is None:
        _client = OllamaClient()
    return _client


# Helpers pour prompts structures
def build_extraction_prompt(
    task: str,
    fields: List[str],
    context: str,
    examples: List[Dict] = None
) -> str:
    """Construit un prompt d'extraction standardise"""

    fields_desc = "\n".join([f"- {f}: {fields[f] if isinstance(fields, dict) else 'extraire depuis le contexte'}" for f in fields])

    prompt = f"""Tu es un expert extraction de donnees pour offres d'emploi freelance tech.

TACHE: {task}

CHAMPS A EXTRAIRE:
{fields_desc}

CONTEXTE (offre d'emploi):
{context[:4000]}

REGLES:
- Reponds UNIQUEMENT en JSON valide
- Si info absente: null ou [] selon type
- Normalise les valeurs (ex: competences en PascalCase)
- Pas de commentaire, pas de markdown"""

    if examples:
        prompt += f"\n\nEXEMPLES:\n{json.dumps(examples, ensure_ascii=False, indent=2)}"

    return prompt