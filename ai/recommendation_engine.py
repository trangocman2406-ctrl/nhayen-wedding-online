"""Tầng giải thích và điều phối kết quả tư vấn mẫu."""
from __future__ import annotations

import uuid
from typing import Any

from .data_store import load_template_profiles
from .knn_model import FEATURES, compare_templates, rank_templates

FEATURE_LABELS = {
    'style': 'phong cách',
    'color': 'màu sắc',
    'photos': 'số lượng ảnh',
    'motif': 'họa tiết',
    'typography': 'kiểu chữ',
    'priority': 'phần cần làm nổi bật',
    'effects': 'mức hiệu ứng',
}

VALUE_LABELS = {
    'romantic': 'lãng mạn', 'modern': 'hiện đại', 'luxury': 'sang trọng',
    'elegant': 'thanh lịch', 'soft': 'nhẹ nhàng', 'bold': 'nổi bật',
    'pink': 'hồng–kem', 'wine': 'đỏ rượu', 'cream': 'trắng/kem', 'sage': 'xanh sage',
    'few-photos': 'ít ảnh', 'medium-photos': 'số ảnh vừa', 'many-photos': 'nhiều ảnh',
    'hearts': 'trái tim/bao thư', 'calendar': 'lịch cưới', 'floral': 'hoa lá',
    'story': 'love story', 'minimal-motif': 'tối giản', 'formal-motif': 'họa tiết trang trọng',
    'script-font': 'chữ viết tay', 'serif-font': 'chữ serif',
    'modern-font': 'chữ hiện đại', 'mixed-font': 'phối nhiều kiểu chữ',
    'envelope': 'màn mở bao thư', 'family': 'thông tin hai nhà',
    'clean': 'thông tin gọn', 'light-effects': 'hiệu ứng nhẹ',
    'medium-effects': 'hiệu ứng vừa', 'strong-effects': 'hiệu ứng nổi bật',
}


def _reason_lines(item: dict[str, Any], answers: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    for key in item.get('matched_features', []):
        label = FEATURE_LABELS.get(key, key)
        value = VALUE_LABELS.get(str(answers.get(key)), str(answers.get(key, '')))
        reasons.append(f'Hợp {label}: {value}')
    if not reasons and item.get('best'):
        reasons.append(str(item['best']))
    return reasons[:4]


def _cautions(item: dict[str, Any], answers: dict[str, Any]) -> list[str]:
    cautions: list[str] = []
    for key in item.get('mismatched_features', [])[:2]:
        requested = VALUE_LABELS.get(str(answers.get(key)), str(answers.get(key, '')))
        if requested:
            cautions.append(f'{FEATURE_LABELS.get(key, key).capitalize()} của mẫu chưa khớp hoàn toàn với lựa chọn {requested}.')
    return cautions


def recommend_templates(answers: dict[str, Any], limit: int = 5) -> dict[str, Any]:
    result = rank_templates(answers, limit=limit)
    recommendation_id = uuid.uuid4().hex
    ranked = []
    for index, item in enumerate(result['ranked'], start=1):
        enriched = dict(item)
        enriched['rank'] = index
        enriched['reasons'] = _reason_lines(item, answers)
        enriched['cautions'] = _cautions(item, answers)
        ranked.append(enriched)
    result['ranked'] = ranked
    result['recommendation_id'] = recommendation_id
    result['top_codes'] = [item['code'] for item in ranked[:3]]
    result['summary'] = build_recommendation_summary(ranked)
    return result


def build_recommendation_summary(ranked: list[dict[str, Any]]) -> str:
    if not ranked:
        return 'Chưa có kết quả tư vấn.'
    first = ranked[0]
    if len(ranked) == 1:
        return f"{first['name']} phù hợp nhất với mức {first['confidence']}%."
    second = ranked[1]
    return (
        f"{first['name']} phù hợp nhất ({first['confidence']}%), "
        f"tiếp theo là {second['name']} ({second['confidence']}%)."
    )


def compare_template_pair(code_a: str, code_b: str, answers: dict[str, Any] | None = None) -> dict[str, Any]:
    profiles = load_template_profiles()
    raw = compare_templates(code_a, code_b, answers)
    raw['templates'] = {
        code_a: {
            'name': profiles[code_a].get('name', code_a),
            'summary': profiles[code_a].get('summary', ''),
            'price': profiles[code_a].get('price'),
        },
        code_b: {
            'name': profiles[code_b].get('name', code_b),
            'summary': profiles[code_b].get('summary', ''),
            'price': profiles[code_b].get('price'),
        },
    }
    return raw
