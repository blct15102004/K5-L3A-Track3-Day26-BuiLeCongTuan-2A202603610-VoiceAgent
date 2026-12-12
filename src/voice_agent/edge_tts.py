"""Edge TTS service miễn phí cho Pipecat (không cần API key)."""

from __future__ import annotations

import io
from collections.abc import AsyncGenerator

import av
import edge_tts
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

DEFAULT_EDGE_VOICE = "vi-VN-HoaiMyNeural"
EDGE_SAMPLE_RATE = 24000
PCM_CHUNK_BYTES = 4800  # 100ms ở 24kHz, 16-bit mono


def speed_to_rate(speed: float) -> str:
    """Chuyển hệ số tốc độ (0.25..1.5) sang chuỗi rate của edge-tts (vd: '+10%')."""
    pct = round((speed - 1.0) * 100)
    return f"{pct:+d}%"


def decode_mp3_to_pcm(mp3_bytes: bytes, target_rate: int = EDGE_SAMPLE_RATE) -> bytes:
    """Giải mã MP3 trong bộ nhớ sang PCM 16-bit mono ở ``target_rate`` Hz (không padding)."""
    if not mp3_bytes:
        return b""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=target_rate)
    pcm_parts: list[bytes] = []
    with av.open(io.BytesIO(mp3_bytes), format="mp3") as container:
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                pcm_parts.append(resampled.to_ndarray().tobytes())
        for resampled in resampler.resample(None):
            pcm_parts.append(resampled.to_ndarray().tobytes())
    return b"".join(pcm_parts)


class EdgeTTSService(TTSService):
    """Tổng hợp giọng nói qua Microsoft Edge TTS, không cần API key."""

    def __init__(
        self,
        *,
        voice: str = DEFAULT_EDGE_VOICE,
        speed: float = 1.0,
        sample_rate: int = EDGE_SAMPLE_RATE,
        **kwargs,
    ):
        super().__init__(
            sample_rate=sample_rate,
            settings=TTSSettings(voice=voice, model="edge-tts", language=None),
            **kwargs,
        )
        self._voice = voice or DEFAULT_EDGE_VOICE
        self._rate = speed_to_rate(speed)

    async def _synthesize_mp3(self, text: str) -> bytes:
        for attempt in range(2):
            communicate = edge_tts.Communicate(text, voice=self._voice, rate=self._rate)
            mp3_buf = bytearray()
            try:
                async for chunk in communicate.stream():
                    if chunk.get("type") == "audio":
                        mp3_buf.extend(chunk["data"])
                if mp3_buf:
                    return bytes(mp3_buf)
            except Exception:
                if attempt == 1:
                    raise
        return bytes(mp3_buf)

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        if not text.strip():
            return
        await self.start_ttfb_metrics()
        yield TTSStartedFrame(context_id=context_id)
        try:
            mp3_bytes = await self._synthesize_mp3(text)
            rate = self.sample_rate or EDGE_SAMPLE_RATE
            pcm = decode_mp3_to_pcm(mp3_bytes, target_rate=rate)
            await self.stop_ttfb_metrics()
            for idx in range(0, len(pcm), PCM_CHUNK_BYTES):
                yield TTSAudioRawFrame(
                    audio=pcm[idx : idx + PCM_CHUNK_BYTES],
                    sample_rate=rate,
                    num_channels=1,
                    context_id=context_id,
                )
        except Exception as exc:
            logger.exception("EdgeTTS error: {}", exc)
            yield ErrorFrame(error=f"EdgeTTS error: {exc}")
        finally:
            yield TTSStoppedFrame(context_id=context_id)
