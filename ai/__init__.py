"""Các mô-đun AI cục bộ của Nhà Yến.

Mọi mô hình chạy trên server của website, không dùng API key bên ngoài.
"""

from .image_analyzer import analyze_image_batch, analyze_image_bytes
from .recommendation_engine import compare_template_pair, recommend_templates
from .price_engine import calculate_wedding_price

__all__ = [
    'analyze_image_batch',
    'analyze_image_bytes',
    'compare_template_pair',
    'recommend_templates',
    'calculate_wedding_price',
]
