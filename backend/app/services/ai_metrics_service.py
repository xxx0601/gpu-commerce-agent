"""平台 AI 自动化成效统计（拦截改址、自动退款等）。"""

import json
from pathlib import Path

_METRICS_FILE = Path(__file__).resolve().parent.parent / "data" / "ai_metrics.json"


def _default_metrics() -> dict[str, int]:
    return {
        "auto_intercept_count": 0,
        "auto_refund_count": 0,
    }


def _load() -> dict[str, int]:
    if not _METRICS_FILE.exists():
        return _default_metrics()
    try:
        data = json.loads(_METRICS_FILE.read_text(encoding="utf-8"))
        base = _default_metrics()
        for key in base:
            base[key] = int(data.get(key, 0))
        return base
    except (json.JSONDecodeError, TypeError, ValueError):
        return _default_metrics()


def _save(data: dict[str, int]) -> None:
    _METRICS_FILE.parent.mkdir(parents=True, exist_ok=True)
    _METRICS_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_metrics() -> dict[str, int]:
    return _load()


def increment_auto_intercept() -> int:
    data = _load()
    data["auto_intercept_count"] = int(data.get("auto_intercept_count", 0)) + 1
    _save(data)
    return data["auto_intercept_count"]


def increment_auto_refund() -> int:
    data = _load()
    data["auto_refund_count"] = int(data.get("auto_refund_count", 0)) + 1
    _save(data)
    return data["auto_refund_count"]
