"""Đo latency tự động theo từng lượt (UserStoppedSpeaking -> BotStartedSpeaking)."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .transcript import TranscriptLogger, read_transcript


class LatencyObserver(BaseObserver):
    """Ghi thời điểm UserStoppedSpeakingFrame và BotStartedSpeakingFrame, tính latency mỗi lượt."""

    def __init__(
        self,
        transcript: TranscriptLogger,
        clock: Callable[[], float] = time.perf_counter,
    ):
        super().__init__()
        self._transcript = transcript
        self._clock = clock
        self._user_stopped_at: float | None = None
        self._seen_frame_ids: deque[int] = deque(maxlen=256)

    async def on_push_frame(self, data: FramePushed) -> None:
        frame = data.frame
        if frame.id in self._seen_frame_ids:
            return
        if isinstance(frame, UserStoppedSpeakingFrame):
            self._seen_frame_ids.append(frame.id)
            self._user_stopped_at = self._clock()
        elif isinstance(frame, BotStartedSpeakingFrame):
            self._seen_frame_ids.append(frame.id)
            if self._user_stopped_at is None:
                return
            latency_s = round(max(0.0, self._clock() - self._user_stopped_at), 3)
            self._user_stopped_at = None
            self._transcript.write_event("latency", latency_s=latency_s)
            logger.info("Turn latency: {:.3f}s", latency_s)


def extract_latencies(paths: list[Path]) -> list[float]:
    """Đọc các giá trị latency_s từ danh sách file transcript JSONL."""
    latencies: list[float] = []
    for path in paths:
        if not path.exists():
            continue
        for record in read_transcript(path):
            if record.get("role") == "latency" and isinstance(record.get("latency_s"), int | float):
                latencies.append(float(record["latency_s"]))
    return latencies


def percentile(sorted_values: list[float], p: float) -> float:
    """Tính phân vị p (0..100) theo nội suy tuyến tính trên danh sách đã sắp xếp."""
    if not sorted_values:
        raise ValueError("sorted_values must not be empty")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (p / 100.0) * (len(sorted_values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo])


def summarize_latencies(values: list[float]) -> dict[str, float | int]:
    """Trả về count, mean, p90, min, max (giây)."""
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    mean = sum(ordered) / len(ordered)
    return {
        "count": len(ordered),
        "mean": round(mean, 3),
        "p90": round(percentile(ordered, 90.0), 3),
        "min": round(ordered[0], 3),
        "max": round(ordered[-1], 3),
    }
