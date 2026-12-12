"""Unit tests cho cấu hình và factory GoogleLLMService."""

from __future__ import annotations

from pipecat.services.google.llm import GoogleLLMService

from voice_agent.config import load_config
from voice_agent.services import build_llm


def test_config_and_build_google_llm():
    cfg = load_config(
        {
            "GEMINI_API_KEY": "AIza-test-key",
            "DEEPGRAM_API_KEY": "dg-test",
            "LLM_PROVIDER": "google",
            "STT_PROVIDER": "deepgram",
            "TTS_PROVIDER": "edge",
        }
    )
    cfg.validate()
    assert cfg.model_for("llm") == "gemini-3.5-flash-lite"
    svc = build_llm(cfg, "Bạn là trợ lý.")
    assert isinstance(svc, GoogleLLMService)


def test_google_llm_falls_back_to_openai_api_key_if_gemini_unset():
    cfg = load_config(
        {
            "OPENAI_API_KEY": "AIza-fallback-key",
            "DEEPGRAM_API_KEY": "dg-test",
            "LLM_PROVIDER": "google",
            "STT_PROVIDER": "deepgram",
            "TTS_PROVIDER": "edge",
        }
    )
    cfg.validate()
    assert cfg.api_key("google") == "AIza-fallback-key"
