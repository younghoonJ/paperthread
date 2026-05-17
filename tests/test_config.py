"""Tests for configuration loading."""

from pathlib import Path

import pytest

from research_butler.config import load_settings


class TestLoadSettings:
    """Tests for the load_settings function."""

    def test_load_default_config(self) -> None:
        """load_settings returns a valid Settings object from default config."""
        settings = load_settings()

        assert settings.output_language == "korean"
        assert settings.chunking.target_size == 800
        assert settings.chunking.hard_max == 1000
        assert settings.chunking.overlap == 120
        assert settings.llm.provider == "claude_cli"
        assert settings.quality.groundedness_threshold == 0.80

    def test_load_nonexistent_config_raises(self, tmp_path: Path) -> None:
        """load_settings raises FileNotFoundError for missing config."""
        with pytest.raises(FileNotFoundError):
            load_settings(tmp_path / "nonexistent.yaml")

    def test_paths_are_absolute(self) -> None:
        """All configured paths are resolved to absolute paths."""
        settings = load_settings()

        assert settings.paths.raw.is_absolute()
        assert settings.paths.parsed.is_absolute()
        assert settings.paths.db.is_absolute()
        assert settings.paths.vault.is_absolute()
