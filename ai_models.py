"""Lớp tương thích cho code cũ.

Phần triển khai mới nằm trong thư mục ``ai/`` và dữ liệu nằm trong ``data/``.
"""
from ai.data_store import dataset_status, load_template_profiles, load_training_rows
from ai.image_analyzer import analyze_image_batch, analyze_image_bytes
from ai.knn_model import FEATURES
from ai.recommendation_engine import compare_template_pair, recommend_templates

TEMPLATE_META = load_template_profiles()
TRAINING_DATA = load_training_rows(include_approved_feedback=True)

__all__ = [
    'FEATURES', 'TEMPLATE_META', 'TRAINING_DATA',
    'analyze_image_batch', 'analyze_image_bytes',
    'compare_template_pair', 'dataset_status', 'recommend_templates',
]
