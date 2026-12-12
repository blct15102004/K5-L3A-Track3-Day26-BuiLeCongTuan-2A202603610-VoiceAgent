"""Google Translate TTS service miễn phí, độ trễ thấp (~0.45s) cho Pipecat."""

from __future__ import annotations

import re
from collections.abc import AsyncGenerator

import httpx
from loguru import logger
from pipecat.frames.frames import (
    ErrorFrame,
    Frame,
    TTSAudioRawFrame,
    TTSStartedFrame,
    TTSStoppedFrame,
)
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService

from .edge_tts import EDGE_SAMPLE_RATE, PCM_CHUNK_BYTES, decode_mp3_to_pcm

GTTS_URL = "https://translate.google.com/translate_tts"
MAX_CHUNK_CHARS = 180


def split_tts_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Chia văn bản dài thành các đoạn ≤ ``max_chars`` theo dấu câu hoặc khoảng trắng."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    parts: list[str] = []
    for sentence in re.split(r"(?<=[.!?…,;:])\s+", cleaned):
        if len(sentence) <= max_chars:
            parts.append(sentence)
            continue
        words = sentence.split(" ")
        buf = ""
        for word in words:
            if not buf:
                buf = word
            elif len(buf) + 1 + len(word) <= max_chars:
                buf += " " + word
            else:
                parts.append(buf)
                buf = word
        if buf:
            parts.append(buf)
    return parts


class GoogleTranslateTTSService(TTSService):
    """Tổng hợp giọng nói tiếng Việt nhanh qua Google Translate TTS (không cần API key)."""

    def __init__(
        self,
        *,
        language: str = "vi",
        speed: float = 1.0,
        sample_rate: int = EDGE_SAMPLE_RATE,
        **kwargs,
    ):
        super().__init__(
            sample_rate=sample_rate,
            settings=TTSSettings(voice=language, model="gtts", language=language),
            **kwargs,
        )
        self._language = language or "vi"
        self._ttsspeed = max(0.24, min(1.0, speed))
        self._client = httpx.AsyncClient(
            timeout=10.0,
            headers={"User-Agent": "Mozilla/5.0"},
        )

    async def _fetch_mp3(self, text: str) -> bytes:
        resp = await self._client.get(
            GTTS_URL,
            params={
                "ie": "UTF-8",
                "q": text,
                "tl": self._language,
                "client": "tw-ob",
                "ttsspeed": str(self._ttsspeed),
            },
        )
        resp.raise_for_status()
        return resp.content

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        chunks = split_tts_text(text)
        if not chunks:
            return
        await self.start_ttfb_metrics()
        yield TTSStartedFrame(context_id=context_id)
        try:
            rate = self.sample_rate or EDGE_SAMPLE_RATE
            first = True
            for part in chunks:
                mp3_bytes = await self._fetch_mp3(part)
                pcm = decode_mp3_to_pcm(mp3_bytes, target_rate=rate)
                if first:
                    await self.stop_ttfb_metrics()
                    first = False
                for idx in range(0, len(pcm), PCM_CHUNK_BYTES):
                    yield TTSAudioRawFrame(
                        audio=pcm[idx : idx + PCM_CHUNK_BYTES],
                        sample_rate=rate,
                        num_channels=1,
                        context_id=context_id,
                    )
        except Exception as exc:
            logger.exception("GoogleTranslateTTS error: {}", exc)
            yield ErrorFrame(error=f"GoogleTranslateTTS error: {exc}")
        finally:
            yield TTSStoppedFrame(context_id=context_id)
