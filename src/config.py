# MissionRadar Free — Configuration Loader
# Charge sources.yaml, profile.json, ollama_models.yaml

from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
import json
from pydantic import BaseModel, Field
from functools import lru_cache

CONFIG_DIR = Path(__file__).parent.parent.parent / "config"

class SourceConfig(BaseModel):
    name: str
    type: str  # api, rss, gmail
    enabled: bool = True
    module: str
    description: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)

class IngestionConfig(BaseModel):
    max_workers: int = 10
    timeout_seconds: int = 30
    dedup_window_days: int = 30
    min_relevance_score: float = 0.1

class TargetKeywordsConfig(BaseModel):
    include: List[str] = Field(default_factory=list)
    exclude: List[str] = Field(default_factory=list)

class OllamaModelConfig(BaseModel):
    name: str
    purpose: str
    size_gb: float
    params: Dict[str, Any] = Field(default_factory=dict)
    fallback: List[str] = Field(default_factory=list)

class OllamaConfig(BaseModel):
    host: str = "http://localhost:11434"
    timeout_seconds: int = 120
    keep_alive: str = "10m"
    num_parallel: int = 2
    models: List[OllamaModelConfig] = Field(default_factory=list)
    pull_order: List[str] = Field(default_factory=list)

@lru_cache(maxsize=1)
def load_sources() -> Dict[str, Any]:
    """Charge config/sources.yaml"""
    path = CONFIG_DIR / "sources.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Sources config not found: {path}")
    return yaml.safe_load(path.read_text())

@lru_cache(maxsize=1)
def load_profile() -> Dict[str, Any]:
    """Charge config/profile.json (ou example si absent)"""
    path = CONFIG_DIR / "profile.json"
    if not path.exists():
        # Fallback sur l'example
        path = CONFIG_DIR / "profile.json.example"
    if not path.exists():
        raise FileNotFoundError(f"Profile config not found: {path}")
    return json.loads(path.read_text())

@lru_cache(maxsize=1)
def load_ollama_config() -> OllamaConfig:
    """Charge config/ollama_models.yaml"""
    path = CONFIG_DIR / "ollama_models.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Ollama config not found: {path}")
    data = yaml.safe_load(path.read_text())
    return OllamaConfig(**data)

def get_enabled_sources() -> List[SourceConfig]:
    """Retourne la liste des sources activées"""
    data = load_sources()
    sources = []
    for s in data.get("sources", []):
        if s.get("enabled", True):
            sources.append(SourceConfig(**s))
    return sources

def get_source_by_name(name: str) -> Optional[SourceConfig]:
    """Récupère une source par son nom"""
    for s in get_enabled_sources():
        if s.name == name:
            return s
    return None

def get_target_keywords() -> TargetKeywordsConfig:
    data = load_sources()
    return TargetKeywordsConfig(
        include=data.get("target_keywords", {}).get("include", []),
        exclude=data.get("target_keywords", {}).get("exclude", [])
    )

def get_ingestion_config() -> IngestionConfig:
    data = load_sources()
    return IngestionConfig(**data.get("ingestion", {}))

def get_profile() -> Dict[str, Any]:
    return load_profile()

def get_ollama_config() -> OllamaConfig:
    return load_ollama_config()

# Accès direct aux sections profil courantes
def get_cv_skills() -> List[str]:
    return get_profile().get("cv", {}).get("skills", [])

def get_expertise_level() -> Dict[str, str]:
    return get_profile().get("cv", {}).get("expertise_level", {})

def get_tjm_prefs() -> Dict[str, Any]:
    return get_profile().get("preferences", {}).get("tjm", {})

def get_location_prefs() -> Dict[str, Any]:
    return get_profile().get("preferences", {}).get("location", {})

def get_contract_prefs() -> Dict[str, Any]:
    return get_profile().get("preferences", {}).get("contract_types", {})

def get_formation_jury_prefs() -> Dict[str, Any]:
    return get_profile().get("preferences", {}).get("formation_jury", {})

def get_vigilances() -> List[str]:
    return get_profile().get("vigilances", [])

def get_matching_config() -> Dict[str, Any]:
    return get_profile().get("matching", {})

def get_notification_config() -> Dict[str, Any]:
    return get_profile().get("notifications", {})