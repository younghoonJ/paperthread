"""Configuration loading and access for Research Butler."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"


@dataclass
class PathsConfig:
    """File system paths configuration."""

    inbox: Path
    raw: Path
    parsed: Path
    chunks: Path
    db: Path
    vector: Path
    vault: Path
    trash: Path
    trash_audit: Path
    annotations: Path


@dataclass
class ChunkingConfig:
    """Chunking strategy configuration."""

    algorithm: str
    target_size: int
    hard_max: int
    overlap: int


@dataclass
class VectorConfig:
    """Vector store configuration."""

    collection_name: str
    embedding_function: str


@dataclass
class LLMConfig:
    """LLM provider configuration."""

    provider: str
    command: str
    timeout: int


@dataclass
class QualityConfig:
    """Quality evaluation thresholds."""

    groundedness_threshold: float
    section_coverage_threshold: float
    publish_threshold: float
    low_confidence_threshold: float
    similarity_threshold: float
    keyword_overlap_threshold: float


@dataclass
class Settings:
    """Application settings."""

    paths: PathsConfig
    chunking: ChunkingConfig
    vector: VectorConfig
    llm: LLMConfig
    quality: QualityConfig
    output_language: str
    trash_grace_period_days: int
    history_max_versions: int
    history_max_days: int

    _instance: "Settings | None" = field(default=None, init=False, repr=False)


def load_settings(config_path: Path | None = None) -> Settings:
    """Load settings from YAML configuration file.

    Parameters:
        config_path: Path to settings.yaml. Uses default if None.

    Returns:
        Populated Settings instance.

    Raises:
        FileNotFoundError: If config file does not exist.
        yaml.YAMLError: If config file is malformed.
    """
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    paths_raw = raw["paths"]
    paths = PathsConfig(
        inbox=PROJECT_ROOT / paths_raw["inbox"],
        raw=PROJECT_ROOT / paths_raw["raw"],
        parsed=PROJECT_ROOT / paths_raw["parsed"],
        chunks=PROJECT_ROOT / paths_raw["chunks"],
        db=PROJECT_ROOT / paths_raw["db"],
        vector=PROJECT_ROOT / paths_raw["vector"],
        vault=PROJECT_ROOT / paths_raw["vault"],
        trash=PROJECT_ROOT / paths_raw["trash"],
        trash_audit=PROJECT_ROOT / paths_raw["trash_audit"],
        annotations=PROJECT_ROOT / paths_raw["annotations"],
    )

    chunking = ChunkingConfig(**raw["chunking"])
    vector = VectorConfig(**raw["vector"])
    llm = LLMConfig(**raw["llm"])

    quality_raw = raw["quality"]
    quality = QualityConfig(
        groundedness_threshold=quality_raw["groundedness_threshold"],
        section_coverage_threshold=quality_raw["section_coverage_threshold"],
        publish_threshold=quality_raw["publish_threshold"],
        low_confidence_threshold=quality_raw["low_confidence_threshold"],
        similarity_threshold=quality_raw["similarity_threshold"],
        keyword_overlap_threshold=quality_raw["keyword_overlap_threshold"],
    )

    return Settings(
        paths=paths,
        chunking=chunking,
        vector=vector,
        llm=llm,
        quality=quality,
        output_language=raw["output"]["language"],
        trash_grace_period_days=raw["trash"]["grace_period_days"],
        history_max_versions=raw["history"]["max_versions"],
        history_max_days=raw["history"]["max_days"],
    )
