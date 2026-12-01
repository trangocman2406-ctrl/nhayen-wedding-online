"""API cục bộ cho OpenCV, KNN, phản hồi và tính giá."""
from __future__ import annotations

from ai.data_store import dataset_status
from ai.feedback_manager import feedback_status, record_feedback
from ai.image_analyzer import analyze_image_batch, analyze_image_bytes
from ai.price_engine import calculate_wedding_price
from ai.recommendation_engine import compare_template_pair, recommend_templates
from ai.knn_model import FEATURES
from routes import uploads


def _read_multipart(handler):
    content_type = handler.headers.get('Content-Type') or ''
    body = uploads.read_request_body(handler)
    if body is None:
        return None, None
    return uploads.parse_multipart(body, content_type)


def analyze_image_api(handler):
    """Giữ tương thích endpoint cũ: phân tích ảnh đầu tiên."""
    _, files = _read_multipart(handler)
    if files is None:
        return handler.send_json({'ok': False, 'error': 'Ảnh quá lớn hoặc request không hợp lệ'}, 413)
    image_file = next((item for item in files if item.get('data')), None)
    if not image_file:
        return handler.send_json({'ok': False, 'error': 'Chưa nhận được ảnh'}, 400)
    try:
        result = analyze_image_bytes(image_file['data'])
        return handler.send_json({'ok': True, 'analysis': result})
    except Exception as exc:
        return handler.send_json({'ok': False, 'error': str(exc)}, 400)


def analyze_images_api(handler):
    """Phân tích tối đa 10 ảnh và phát hiện ảnh trùng/gần trùng."""
    _, files = _read_multipart(handler)
    if files is None:
        return handler.send_json({'ok': False, 'error': 'Ảnh quá lớn hoặc request không hợp lệ'}, 413)
    image_files = [item for item in files if item.get('data')][:10]
    if not image_files:
        return handler.send_json({'ok': False, 'error': 'Chưa nhận được ảnh'}, 400)
    result = analyze_image_batch(image_files)
    return handler.send_json({'ok': True, **result})


def recommend_template_api(handler, data):
    answers = data.get('answers') if isinstance(data, dict) else None
    if not isinstance(answers, dict):
        return handler.send_json({'ok': False, 'error': 'Dữ liệu tư vấn không hợp lệ'}, 400)
    try:
        result = recommend_templates(answers, limit=5)
        return handler.send_json({'ok': True, **result})
    except Exception as exc:
        return handler.send_json({'ok': False, 'error': str(exc)}, 400)


def compare_templates_api(handler, data):
    if not isinstance(data, dict):
        return handler.send_json({'ok': False, 'error': 'Dữ liệu so sánh không hợp lệ'}, 400)
    code_a = str(data.get('code_a') or '')
    code_b = str(data.get('code_b') or '')
    answers = data.get('answers') if isinstance(data.get('answers'), dict) else {}
    try:
        comparison = compare_template_pair(code_a, code_b, answers)
        return handler.send_json({'ok': True, 'comparison': comparison})
    except Exception as exc:
        return handler.send_json({'ok': False, 'error': str(exc)}, 400)


def calculate_price_api(handler, data):
    try:
        result = calculate_wedding_price(data if isinstance(data, dict) else {})
        status = 200 if result.get('ok') else 400
        return handler.send_json(result, status)
    except Exception as exc:
        return handler.send_json({'ok': False, 'error': str(exc)}, 400)


def feedback_api(handler, data):
    try:
        row = record_feedback(data if isinstance(data, dict) else {})
        return handler.send_json({
            'ok': True,
            'feedback_id': row['id'],
            'status': row['status'],
            'message': 'Đã ghi nhận phản hồi để cải thiện dữ liệu tư vấn.',
        })
    except Exception as exc:
        return handler.send_json({'ok': False, 'error': str(exc)}, 400)


def status_api(handler):
    status = dataset_status()
    feedback = feedback_status()
    try:
        import sklearn
        sklearn_version = getattr(sklearn, '__version__', '')
        model = 'KNN scikit-learn'
    except ImportError:
        sklearn_version = None
        model = 'KNN Python fallback'
    try:
        import cv2
        opencv_version = getattr(cv2, '__version__', '')
        opencv_ready = True
    except ImportError:
        opencv_version = None
        opencv_ready = False
    return handler.send_json({
        'ok': True,
        'model': model,
        'training_samples': status['training_samples'],
        'base_training_samples': status['base_training_samples'],
        'features': len(FEATURES),
        'templates': status['templates'],
        'feedback': feedback,
        'dataset_files': status['files'],
        'sklearn_version': sklearn_version,
        'opencv_ready': opencv_ready,
        'opencv_version': opencv_version,
        'external_api': False,
    })
