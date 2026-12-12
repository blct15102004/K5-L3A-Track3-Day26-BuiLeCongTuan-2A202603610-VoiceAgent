"""Unit tests cho đo latency tự động (LatencyObserver + CLI voice-agent latency)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pipecat.frames.frames import BotStartedSpeakingFrame, TextFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main
from voice_agent.latency import LatencyObserver, extract_latencies, summarize_latencies
from voice_agent.transcript import TranscriptLogger, read_transcript


def _push(frame, timestamp: int = 0) -> FramePushed:
    dummy = SimpleNamespace(name="dummy")
    return FramePushed(
        source=dummy,  # type: ignore[arg-type]
        destination=dummy,  # type: ignore[arg-type]
        frame=frame,
        direction=FrameDirection.DOWNSTREAM,
        timestamp=timestamp,
        first_push=True,
    )


@pytest.mark.asyncio
async def test_latency_observer_records_turn_and_ignores_duplicates(tmp_path):
    ticks = iter([10.0, 10.85, 20.0, 21.25])
    logger = TranscriptLogger("lat01", log_dir=tmp_path)
    observer = LatencyObserver(logger, clock=lambda: next(ticks))

    # Greeting trước khi user nói -> bỏ qua
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))
    assert not logger.path.exists()

    # Lượt 1: UserStopped -> BotStarted (0.85s), đẩy trùng frame vẫn chỉ ghi 1 lần
    user_frame = UserStoppedSpeakingFrame()
    bot_frame = BotStartedSpeakingFrame()
    await observer.on_push_frame(_push(user_frame))
    await observer.on_push_frame(_push(user_frame))
    await observer.on_push_frame(_push(TextFrame("ignored")))
    await observer.on_push_frame(_push(bot_frame))
    await observer.on_push_frame(_push(bot_frame))

    # Lượt 2: 1.25s
    await observer.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))

    records = read_transcript(logger.path)
    assert [r["latency_s"] for r in records] == [0.85, 1.25]
    assert all(r["role"] == "latency" for r in records)


def test_summarize_and_cli_latency(tmp_path, capsys):
    logger = TranscriptLogger("lat02", log_dir=tmp_path)
    for val in [0.5, 0.7, 0.9, 1.1, 1.5]:
        logger.write_event("latency", latency_s=val)

    values = extract_latencies([logger.path])
    assert values == [0.5, 0.7, 0.9, 1.1, 1.5]

    stats = summarize_latencies(values)
    assert stats["count"] == 5
    assert stats["mean"] == 0.94
    assert stats["p90"] == 1.34

    rc = main(["latency", str(tmp_path / "transcript-*.jsonl")])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Trung bình: 0.940s" in out
    assert "p90: 1.340s" in out


def test_cli_latency_missing_data(tmp_path, capsys):
    empty_file = tmp_path / "transcript-empty.jsonl"
    empty_file.write_text("", encoding="utf-8")
    rc = main(["latency", str(empty_file)])
    assert rc == 1
    assert "Chưa có dữ liệu latency" in capsys.readouterr().out
