"""Mô hình KNN tư vấn mẫu thiệp.

Ưu tiên scikit-learn để huấn luyện KNeighborsClassifier trên dữ liệu JSON.
Nếu môi trường chưa có scikit-learn, hệ thống tự chuyển sang KNN có trọng số
được cài đặt bằng Python thuần để chat vẫn hoạt động.
"""
from __future__ import annotations

import math
import threading
from collections import defaultdict
from typing import Any

from .data_store import load_template_profiles, load_training_rows

try:
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.neighbors import KNeighborsClassifier
except ImportError:  # pragma: no cover - chỉ dùng trên môi trường thiếu sklearn.
    DictVectorizer = None
    KNeighborsClassifier = None

FEATURES = ('style', 'color', 'photos', 'motif', 'typography', 'priority', 'effects')
WEIGHTS = {
    'style': 3.0,
    'color': 3.0,
    'photos': 2.0,
    'motif': 3.5,
    'typography': 2.5,
    'priority': 4.0,
    'effects': 2.0,
}
IGNORE_VALUES = {'', None, 'flexible', 'unknown'}

_MODEL_LOCK = threading.RLock()
_MODEL_CACHE: dict[str, Any] = {}


def _clean_answers(answers: dict[str, Any]) -> dict[str, str]:
    clean: dict[str, str] = {}
    for key in FEATURES:
        value = answers.get(key)
        if value not in IGNORE_VALUES:
            clean[key] = str(value)
    return clean


def _weighted_distance(answers: dict[str, str], sample: dict[str, Any]) -> float:
    used = 0.0
    penalty = 0.0
    for key in FEATURES:
        value = answers.get(key)
        if value in IGNORE_VALUES:
            continue
        weight = WEIGHTS[key]
        used += weight
        if value != sample.get(key):
            penalty += weight
    return penalty / used if used else 1.0


def _profile_similarity(answers: dict[str, str], profile: dict[str, Any]) -> float:
    used = 0.0
    matched = 0.0
    for key in FEATURES:
        value = answers.get(key)
        if value in IGNORE_VALUES:
            continue
        weight = WEIGHTS[key]
        used += weight
        if value == profile.get(key):
            matched += weight
    return matched / used if used else 0.2


def _explain(answers: dict[str, str], profile: dict[str, Any]) -> tuple[list[str], list[str]]:
    matched: list[str] = []
    mismatched: list[str] = []
    for key in FEATURES:
        value = answers.get(key)
        if value in IGNORE_VALUES:
            continue
        if value == profile.get(key):
            matched.append(key)
        else:
            mismatched.append(key)
    return matched, mismatched


def _normalize_percentages(scores: dict[str, float]) -> dict[str, int]:
    positive = {key: max(0.0, float(value)) for key, value in scores.items()}
    total = sum(positive.values())
    if total <= 0:
        count = max(1, len(positive))
        return {key: round(100 / count) for key in positive}
    raw = {key: value / total * 100 for key, value in positive.items()}
    rounded = {key: int(math.floor(value)) for key, value in raw.items()}
    remainder = 100 - sum(rounded.values())
    order = sorted(raw, key=lambda key: raw[key] - rounded[key], reverse=True)
    for key in order[:remainder]:
        rounded[key] += 1
    return rounded


def _build_sklearn_model(rows: list[dict[str, Any]]) -> tuple[Any, Any] | None:
    if DictVectorizer is None or KNeighborsClassifier is None or not rows:
        return None
    x_rows = [{key: str(row.get(key, 'unknown')) for key in FEATURES} for row in rows]
    labels = [str(row['label']) for row in rows]
    vectorizer = DictVectorizer(sparse=False)
    matrix = vectorizer.fit_transform(x_rows)
    neighbors = min(11, max(3, int(math.sqrt(len(rows))) | 1), len(rows))
    model = KNeighborsClassifier(n_neighbors=neighbors, weights='distance', metric='euclidean')
    model.fit(matrix, labels)
    return vectorizer, model


def _get_model(rows: list[dict[str, Any]]) -> tuple[Any, Any] | None:
    signature = (len(rows), tuple((row.get('label'),) + tuple(row.get(key) for key in FEATURES) for row in rows))
    with _MODEL_LOCK:
        if _MODEL_CACHE.get('signature') == signature:
            return _MODEL_CACHE.get('model')
        model = _build_sklearn_model(rows)
        _MODEL_CACHE.clear()
        _MODEL_CACHE['signature'] = signature
        _MODEL_CACHE['model'] = model
        return model


def _sklearn_scores(answers: dict[str, str], rows: list[dict[str, Any]]) -> dict[str, float] | None:
    built = _get_model(rows)
    if built is None:
        return None
    vectorizer, model = built
    query = {key: answers.get(key, 'unknown') for key in FEATURES}
    matrix = vectorizer.transform([query])
    probabilities = model.predict_proba(matrix)[0]
    return {str(label): float(probability) for label, probability in zip(model.classes_, probabilities)}


def _fallback_scores(answers: dict[str, str], rows: list[dict[str, Any]], k: int = 11) -> dict[str, float]:
    distances = sorted((_weighted_distance(answers, row), str(row['label'])) for row in rows)
    nearest = distances[:max(1, min(k, len(distances)))]
    votes: dict[str, float] = defaultdict(float)
    for distance, label in nearest:
        votes[label] += 1.0 / (0.05 + distance)
    return dict(votes)


def rank_templates(answers: dict[str, Any], limit: int = 5) -> dict[str, Any]:
    clean = _clean_answers(answers if isinstance(answers, dict) else {})
    rows = load_training_rows(include_approved_feedback=True)
    profiles = load_template_profiles()
    if not profiles:
        raise RuntimeError('Chưa có dữ liệu hồ sơ mẫu')
    if not rows:
        raise RuntimeError('Chưa có dữ liệu huấn luyện KNN')

    scores = _sklearn_scores(clean, rows)
    model_name = 'KNN scikit-learn'
    if scores is None:
        scores = _fallback_scores(clean, rows)
        model_name = 'KNN Python fallback'

    # Trộn xác suất KNN với mức khớp hồ sơ để kết quả ổn định và dễ giải thích.
    blended: dict[str, float] = {}
    for code, meta in profiles.items():
        profile = meta.get('profile') if isinstance(meta.get('profile'), dict) else {}
        knn_score = float(scores.get(code, 0.0))
        profile_score = _profile_similarity(clean, profile)
        blended[code] = knn_score * 0.72 + profile_score * 0.28 + 0.001

    percentages = _normalize_percentages(blended)
    ranked: list[dict[str, Any]] = []
    for code in sorted(blended, key=lambda item: (-blended[item], item)):
        meta = profiles[code]
        profile = meta.get('profile') if isinstance(meta.get('profile'), dict) else {}
        matched, mismatched = _explain(clean, profile)
        ranked.append({
            'code': code,
            'name': meta.get('name', code),
            'confidence': percentages.get(code, 0),
            'matched_features': matched,
            'mismatched_features': mismatched,
            'model': model_name,
            'price': meta.get('price'),
            'summary': meta.get('summary', ''),
            'best': meta.get('best', ''),
        })
    return {
        'model': model_name,
        'feature_count': len(clean),
        'training_samples': len(rows),
        'ranked': ranked[:max(1, min(limit, len(ranked)))],
    }


def compare_templates(code_a: str, code_b: str, answers: dict[str, Any] | None = None) -> dict[str, Any]:
    profiles = load_template_profiles()
    if code_a not in profiles or code_b not in profiles:
        raise ValueError('Mã mẫu cần so sánh không hợp lệ')
    clean = _clean_answers(answers or {})
    result: dict[str, Any] = {'codes': [code_a, code_b], 'differences': []}
    profile_a = profiles[code_a].get('profile', {})
    profile_b = profiles[code_b].get('profile', {})
    for key in FEATURES:
        value_a = profile_a.get(key)
        value_b = profile_b.get(key)
        if value_a != value_b:
            result['differences'].append({'feature': key, code_a: value_a, code_b: value_b})
    if clean:
        result['fit'] = {
            code_a: round(_profile_similarity(clean, profile_a) * 100),
            code_b: round(_profile_similarity(clean, profile_b) * 100),
        }
    return result
