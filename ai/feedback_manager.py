"""Lưu phản hồi về kết quả tư vấn để có thể duyệt làm dữ liệu mới."""
from __future__ import annotations

import datetime as dt
import uuid
from typing import Any

from .data_store import append_feedback, dataset_status, load_template_profiles


def record_feedback(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError('Dữ liệu phản hồi không hợp lệ')
    rating = str(payload.get('rating') or '').strip().lower()
    if rating not in {'positive', 'negative'}:
        raise ValueError('Phản hồi phải là positive hoặc negative')
    answers = payload.get('answers') if isinstance(payload.get('answers'), dict) else {}
    recommended = payload.get('recommended_templates')
    if not isinstance(recommended, list):
        recommended = []
    profiles = load_template_profiles()
    selected = str(payload.get('selected_template') or '').strip()
    if selected and selected not in profiles:
        raise ValueError('Mẫu được chọn không hợp lệ')

    row = {
        'id': uuid.uuid4().hex,
        'created_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'recommendation_id': str(payload.get('recommendation_id') or ''),
        'rating': rating,
        'answers': answers,
        'recommended_templates': [str(code) for code in recommended if str(code) in profiles][:5],
        'selected_template': selected or None,
        'note': str(payload.get('note') or '')[:500],
        # Chỉ phản hồi positive có mẫu chốt mới đủ điều kiện để admin duyệt.
        'status': 'pending' if rating == 'positive' and selected else 'rejected',
    }
    append_feedback(row)
    return row


def feedback_status() -> dict[str, Any]:
    status = dataset_status()
    return {
        'pending': status['pending_feedback'],
        'approved': status['approved_feedback_samples'],
    }
