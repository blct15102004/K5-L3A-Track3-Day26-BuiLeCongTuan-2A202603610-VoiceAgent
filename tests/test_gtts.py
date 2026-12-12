"""Unit tests cho GoogleTranslateTTSService và TTS_PROVIDER=gtts."""

from __future__ import annotations

from voice_agent.config import load_config
from voice_agent.gtts_service import GoogleTranslateTTSService, split_tts_text
from voice_agent.services import build_tts


def test_split_tts_text():
    text = "Câu một ngắn gọn. " + "Từ " * 80 + "hết."
    chunks = split_tts_text(text, max_chars=120)
    assert len(chunks) >= 2
    assert all(len(c) <= 120 for c in chunks)


def test_config_and_build_gtts():
    cfg = load_config(
        {
            "GEMINI_API_KEY": "AIza-test",
            "DEEPGRAM_API_KEY": "dg-test",
            "LLM_PROVIDER": "google",
            "STT_PROVIDER": "deepgram",
            "TTS_PROVIDER": "gtts",
        }
    )
    cfg.validate()
    assert cfg.summary()["tts"].startswith("gtts:gtts")
    svc = build_tts(cfg)
    assert isinstance(svc, GoogleTranslateTTSService)
