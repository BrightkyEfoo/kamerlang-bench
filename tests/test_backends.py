"""Backends : clé absente = message clair, pas de crash ; claude-cli binaire absent."""

import pytest

from kamerlang.backends import BackendIndisponible, obtenir_backend


def test_anthropic_cle_absente(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    backend = obtenir_backend("anthropic", "claude-sonnet-5")
    ok, message = backend.disponible()
    assert ok is False
    assert "ANTHROPIC_API_KEY" in message
    with pytest.raises(BackendIndisponible, match="ANTHROPIC_API_KEY"):
        backend.generer("bonjour")


def test_openai_cle_absente(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    backend = obtenir_backend("openai", "gpt-4o")
    ok, message = backend.disponible()
    assert ok is False
    assert "OPENAI_API_KEY" in message
    with pytest.raises(BackendIndisponible, match="OPENAI_API_KEY"):
        backend.generer("bonjour")


def test_claude_cli_binaire_absent(monkeypatch):
    # Force l'absence du binaire dans le PATH.
    monkeypatch.setattr("kamerlang.backends.claude_cli.shutil.which", lambda _: None)
    backend = obtenir_backend("claude-cli", "claude-max")
    ok, message = backend.disponible()
    assert ok is False
    assert "claude" in message.lower()
    with pytest.raises(BackendIndisponible):
        backend.generer("bonjour")


def test_manual_oriente_vers_export():
    backend = obtenir_backend("manual", "modele-manuel")
    ok, message = backend.disponible()
    assert ok is False
    assert "export" in message.lower()


def test_alias_claude_cli_underscore():
    # Le nom peut arriver avec un underscore (claude_cli).
    backend = obtenir_backend("claude_cli", "m")
    assert backend.__class__.__name__ == "ClaudeCliBackend"


def test_backend_inconnu():
    with pytest.raises(ValueError, match="Backend inconnu"):
        obtenir_backend("gemini", "m")
