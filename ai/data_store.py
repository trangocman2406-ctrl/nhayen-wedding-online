"""Đọc/ghi dữ liệu cho các mô hình AI Nhà Yến.

Tệp JSON được giữ tách khỏi code để có thể bổ sung dữ liệu mà không phải sửa
thuật toán. Việc ghi sử dụng file tạm + replace nhằm giảm nguy cơ hỏng dữ liệu
khi server dừng giữa lúc lưu.
"""
from __future__ import annotations

import json
import os
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
TEMPLATE_FILE = DATA_DIR / 'template_profiles.json'
TRAINING_FILE = DATA_DIR / 'knn_training.json'
FEEDBACK_FILE = DATA_DIR / 'approved_feedback.json'

_LOCK = threading.RLock()
_CACHE: dict[str, tuple[float, Any]] = {}


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    _ensure_data_dir()
    try:
        mtime = path.stat().st_mtime
    except FileNotFoundError:
        return deepcopy(default)

    key = str(path)
    with _LOCK:
        cached = _CACHE.get(key)
        if cached and cached[0] == mtime:
            return deepcopy(cached[1])
        try:
            with path.open('r', encoding='utf-8') as stream:
                value = json.load(stream)
        except (OSError, json.JSONDecodeError):
            return deepcopy(default)
        _CACHE[key] = (mtime, value)
        return deepcopy(value)


def _atomic_write_json(path: Path, value: Any) -> None:
    _ensure_data_dir()
    temp = path.with_suffix(path.suffix + '.tmp')
    payload = json.dumps(value, ensure_ascii=False, indent=2)
    with _LOCK:
        with temp.open('w', encoding='utf-8', newline='\n') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
        _CACHE.pop(str(path), None)


def load_template_profiles() -> dict[str, dict[str, Any]]:
    value = _read_json(TEMPLATE_FILE, {})
    if not isinstance(value, dict):
        return {}
    return {str(code): row for code, row in value.items() if isinstance(row, dict)}


def load_training_rows(include_approved_feedback: bool = True) -> list[dict[str, Any]]:
    rows = _read_json(TRAINING_FILE, [])
    if not isinstance(rows, list):
        rows = []
    clean = [dict(row) for row in rows if isinstance(row, dict) and row.get('label')]
    if include_approved_feedback:
        for feedback in load_feedback_rows(status='approved'):
            answers = feedback.get('answers')
            selected = feedback.get('selected_template')
            if isinstance(answers, dict) and selected:
                clean.append({'label': selected, **answers, 'source': 'approved_feedback'})
    return clean


def load_feedback_rows(status: str | None = None) -> list[dict[str, Any]]:
    rows = _read_json(FEEDBACK_FILE, [])
    if not isinstance(rows, list):
        return []
    clean = [dict(row) for row in rows if isinstance(row, dict)]
    if status is None:
        return clean
    return [row for row in clean if row.get('status') == status]


def append_feedback(row: dict[str, Any], max_rows: int = 2000) -> dict[str, Any]:
    with _LOCK:
        rows = load_feedback_rows()
        rows.append(dict(row))
        if len(rows) > max_rows:
            rows = rows[-max_rows:]
        _atomic_write_json(FEEDBACK_FILE, rows)
    return row


def update_feedback_status(feedback_id: str, status: str) -> bool:
    if status not in {'pending', 'approved', 'rejected'}:
        raise ValueError('Trạng thái phản hồi không hợp lệ')
    changed = False
    with _LOCK:
        rows = load_feedback_rows()
        for row in rows:
            if row.get('id') == feedback_id:
                row['status'] = status
                changed = True
                break
        if changed:
            _atomic_write_json(FEEDBACK_FILE, rows)
    return changed


def dataset_status() -> dict[str, Any]:
    templates = load_template_profiles()
    base_rows = load_training_rows(include_approved_feedback=False)
    feedback = load_feedback_rows()
    approved = sum(1 for row in feedback if row.get('status') == 'approved')
    pending = sum(1 for row in feedback if row.get('status') == 'pending')
    return {
        'templates': len(templates),
        'training_samples': len(base_rows) + approved,
        'base_training_samples': len(base_rows),
        'approved_feedback_samples': approved,
        'pending_feedback': pending,
        'files': {
            'templates': str(TEMPLATE_FILE.relative_to(BASE_DIR)),
            'training': str(TRAINING_FILE.relative_to(BASE_DIR)),
            'feedback': str(FEEDBACK_FILE.relative_to(BASE_DIR)),
        },
    }


def replace_training_rows(rows: Iterable[dict[str, Any]]) -> None:
    clean = [dict(row) for row in rows if isinstance(row, dict) and row.get('label')]
    _atomic_write_json(TRAINING_FILE, clean)
