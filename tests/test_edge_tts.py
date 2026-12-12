"""Unit tests cho EdgeTTSService và cấu hình TTS_PROVIDER=edge."""

from __future__ import annotations

import io

import av
import numpy as np

from voice_agent.config import load_config
from voice_agent.edge_tts import EdgeTTSService, decode_mp3_to_pcm, speed_to_rate
from voice_agent.services import build_tts


def test_speed_to_rate():
    assert speed_to_rate(1.0) == "+0%"
    assert speed_to_rate(1.15) == "+15%"
    assert speed_to_rate(0.85) == "-15%"


def test_decode_mp3_to_pcm_roundtrip():
    buf = io.BytesIO()
    with av.open(buf, mode="w", format="mp3") as container:
        stream = container.add_stream("mp3", rate=24000)
        samples = (np.sin(2 * np.pi * 440 * np.arange(2400) / 24000) * 10000).astype(np.int16)
        frame = av.AudioFrame.from_ndarray(samples.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = 24000
        for packet in stream.encode(frame):
            container.mux(packet)
        for packet in stream.encode(None):
            container.mux(packet)

    pcm = decode_mp3_to_pcm(buf.getvalue(), target_rate=24000)
    assert len(pcm) > 0
    assert len(pcm) % 2 == 0
    # Không bị chèn padding 64B mỗi frame 576 mẫu (1152B) -> tổng mẫu phải khớp ~2400..3600 mẫu
    decoded_samples = np.frombuffer(pcm, dtype=np.int16)
    assert 2400 <= len(decoded_samples) <= 4000


def test_config_and_build_edge_tts():
    cfg = load_config(
        {
            "OPENAI_API_KEY": "sk-test",
            "DEEPGRAM_API_KEY": "dg-test",
            "STT_PROVIDER": "deepgram",
            "TTS_PROVIDER": "edge",
        }
    )
    cfg.validate()
    summary = cfg.summary()
    assert summary["tts"].startswith("edge:edge-tts")
    svc = build_tts(cfg)
    assert isinstance(svc, EdgeTTSService)
