"""Phân tích chất lượng ảnh bằng OpenCV.

Không dùng khuôn mặt. Chất lượng dựa trên độ phân giải, độ nét, ánh sáng,
độ tương phản, nhiễu, vùng cháy sáng/tối và tỷ lệ ảnh. Hỗ trợ phân tích một
ảnh hoặc nhiều ảnh để tìm ảnh trùng/gần trùng.
"""
from __future__ import annotations

import io
from typing import Any

try:
    import cv2
    import numpy as np
except ImportError:  # Cho phép web vẫn chạy bằng Pillow khi thiếu OpenCV.
    cv2 = None
    np = None

try:
    from PIL import Image
except ImportError:
    Image = None

TARGET_RATIOS = {
    'portrait_12x17': 12 / 17,
    'cover_18x13': 18 / 13,
    'square': 1.0,
    'story_9x16': 9 / 16,
}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _orientation(width: int, height: int) -> str:
    ratio = width / max(height, 1)
    if ratio > 1.12:
        return 'landscape'
    if ratio < 0.89:
        return 'portrait'
    return 'square'


def _color_family_from_hsv(hsv: Any, brightness: float) -> tuple[str, list[int]]:
    if np is None:
        return 'neutral', [0, 0, 0]
    pixels = hsv.reshape(-1, 3)
    # Bỏ vùng gần trắng/đen để màu chủ đạo phản ánh nội dung tốt hơn.
    mask = (pixels[:, 1] > 28) & (pixels[:, 2] > 35) & (pixels[:, 2] < 245)
    useful = pixels[mask]
    if useful.size == 0:
        useful = pixels
    h, s, v = [float(value) for value in useful.mean(axis=0)]
    if brightness < 65:
        family = 'dark'
    elif s < 35 and v > 205:
        family = 'cream'
    elif h < 8 or h > 170:
        family = 'wine' if v < 155 else 'pink'
    elif 8 <= h < 25:
        family = 'gold'
    elif 25 <= h < 85:
        family = 'sage'
    elif 85 <= h < 135:
        family = 'blue'
    elif 135 <= h <= 170:
        family = 'pink'
    else:
        family = 'neutral'
    return family, [round(h), round(s), round(v)]


def _dhash(gray: Any, hash_size: int = 8) -> str | None:
    if cv2 is None or np is None:
        return None
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = ''.join('1' if item else '0' for item in diff.flatten())
    return f'{int(bits, 2):0{hash_size * hash_size // 4}x}'


def _hamming_hex(first: str | None, second: str | None) -> int:
    if not first or not second:
        return 999
    return (int(first, 16) ^ int(second, 16)).bit_count()


def _crop_advice(width: int, height: int) -> list[dict[str, Any]]:
    ratio = width / max(height, 1)
    advice: list[dict[str, Any]] = []
    for name, target in TARGET_RATIOS.items():
        difference = abs(ratio - target) / target
        crop_percent = round(_clamp(difference * 55, 0, 45), 1)
        if difference <= 0.04:
            status = 'fit'
            text = 'Gần đúng tỷ lệ, chỉ cần canh nhẹ.'
        elif difference <= 0.18:
            status = 'crop-light'
            text = f'Cần cắt nhẹ khoảng {crop_percent}% để vừa khung.'
        else:
            status = 'crop-heavy'
            text = f'Cần cắt nhiều khoảng {crop_percent}%; nên kiểm tra chủ thể trước khi dùng.'
        advice.append({'target': name, 'status': status, 'crop_percent': crop_percent, 'text': text})
    return advice


def _quality_label(score: float) -> str:
    if score >= 82:
        return 'good'
    if score >= 62:
        return 'fair'
    return 'poor'


def _suggested_templates(color_family: str) -> list[str]:
    return {
        'pink': ['mau01', 'mau05'],
        'sage': ['mau05', 'mau02'],
        'wine': ['mau04', 'mau03'],
        'cream': ['mau02', 'mau03'],
        'gold': ['mau03', 'mau04'],
        'dark': ['mau04'],
        'blue': ['mau01', 'mau05'],
        'neutral': ['mau03', 'mau05'],
    }.get(color_family, ['mau03'])


def _slot_advice(orientation: str) -> str:
    if orientation == 'landscape':
        return 'Ảnh ngang phù hợp ảnh bìa lớn, banner hoặc khung album ngang.'
    if orientation == 'portrait':
        return 'Ảnh dọc phù hợp khung chân dung, ảnh cô dâu/chú rể hoặc timeline.'
    return 'Ảnh vuông phù hợp khung tròn, avatar hai nhà hoặc ảnh điểm nhấn.'


def _fallback_pillow(data: bytes) -> dict[str, Any]:
    if Image is None:
        raise RuntimeError('Thiếu OpenCV và Pillow')
    image = Image.open(io.BytesIO(data)).convert('RGB')
    width, height = image.size
    return {
        'model': 'Pillow fallback',
        'width': width,
        'height': height,
        'orientation': _orientation(width, height),
        'brightness': None,
        'sharpness': None,
        'contrast': None,
        'noise': None,
        'quality_score': None,
        'quality': 'unknown',
        'warnings': ['OpenCV chưa sẵn sàng nên chưa đo đủ chất lượng ảnh.'],
        'crop_advice': _crop_advice(width, height),
    }


def analyze_image_bytes(data: bytes) -> dict[str, Any]:
    if not data:
        raise ValueError('Ảnh trống')
    if cv2 is None or np is None:
        return _fallback_pillow(data)

    array = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError('Không đọc được định dạng ảnh')
    height, width = image.shape[:2]
    max_side = max(width, height)
    if max_side > 2400:
        scale = 2400 / max_side
        analysis_image = cv2.resize(image, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)
    else:
        analysis_image = image

    gray = cv2.cvtColor(analysis_image, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(analysis_image, cv2.COLOR_BGR2HSV)
    brightness = float(gray.mean())
    contrast = float(gray.std())
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    blurred = cv2.medianBlur(gray, 3)
    noise = float(np.mean(np.abs(gray.astype(np.float32) - blurred.astype(np.float32))))
    saturation = float(hsv[:, :, 1].mean())
    dark_clip = float(np.mean(gray <= 8) * 100)
    light_clip = float(np.mean(gray >= 247) * 100)
    p05, p95 = [float(value) for value in np.percentile(gray, [5, 95])]
    dynamic_range = p95 - p05
    orientation = _orientation(width, height)
    color_family, dominant_hsv = _color_family_from_hsv(hsv, brightness)

    short_side = min(width, height)
    resolution_score = _clamp((short_side - 450) / 8.0, 0, 100)
    sharpness_score = _clamp((sharpness - 20) / 1.4, 0, 100)
    brightness_score = _clamp(100 - abs(brightness - 128) * 1.15, 0, 100)
    contrast_score = _clamp((contrast - 18) * 2.3, 0, 100)
    noise_score = _clamp(100 - max(0.0, noise - 3.0) * 10.0, 0, 100)
    clipping_score = _clamp(100 - (dark_clip + light_clip) * 5.5, 0, 100)
    dynamic_score = _clamp((dynamic_range - 50) * 1.25, 0, 100)

    score = (
        resolution_score * 0.22 +
        sharpness_score * 0.23 +
        brightness_score * 0.17 +
        contrast_score * 0.12 +
        noise_score * 0.10 +
        clipping_score * 0.09 +
        dynamic_score * 0.07
    )
    score = round(_clamp(score), 1)

    warnings: list[str] = []
    strengths: list[str] = []
    if short_side < 700:
        warnings.append('Độ phân giải thấp; khi phóng lớn ảnh có thể bị vỡ.')
    elif short_side < 1000:
        warnings.append('Độ phân giải vừa; nên hạn chế phóng ảnh toàn màn hình.')
    else:
        strengths.append('Độ phân giải đủ tốt cho thiệp online.')

    if sharpness < 35:
        warnings.append('Ảnh khá mờ hoặc rung; nên chọn ảnh rõ hơn.')
    elif sharpness < 60:
        warnings.append('Ảnh hơi mềm; cần kiểm tra khi phóng lớn.')
    else:
        strengths.append('Độ nét tốt.')

    if brightness < 45:
        warnings.append('Ảnh quá tối; nên tăng sáng trước khi dùng.')
    elif brightness > 225:
        warnings.append('Ảnh quá sáng; vùng váy hoặc nền trắng có thể mất chi tiết.')
    else:
        strengths.append('Độ sáng nằm trong vùng an toàn.')

    if contrast < 25:
        warnings.append('Độ tương phản thấp; ảnh có thể trông nhạt trên nền thiệp.')
    elif contrast > 75:
        warnings.append('Độ tương phản cao; nên kiểm tra vùng tối và vùng trắng.')
    else:
        strengths.append('Độ tương phản cân bằng.')

    if noise > 12:
        warnings.append('Ảnh có dấu hiệu nhiễu/hạt; nên giảm nhiễu nhẹ.')
    if dark_clip > 8:
        warnings.append('Nhiều vùng đen mất chi tiết.')
    if light_clip > 8:
        warnings.append('Nhiều vùng sáng bị cháy.')

    quality = _quality_label(score)
    return {
        'model': 'OpenCV Image Quality v2',
        'width': width,
        'height': height,
        'orientation': orientation,
        'brightness': round(brightness, 1),
        'sharpness': round(sharpness, 1),
        'contrast': round(contrast, 1),
        'noise': round(noise, 1),
        'saturation': round(saturation, 1),
        'dynamic_range': round(dynamic_range, 1),
        'dark_clip_percent': round(dark_clip, 1),
        'light_clip_percent': round(light_clip, 1),
        'color_family': color_family,
        'dominant_hsv': dominant_hsv,
        'quality_score': score,
        'quality': quality,
        'warnings': warnings,
        'strengths': strengths,
        'slot_advice': _slot_advice(orientation),
        'crop_advice': _crop_advice(width, height),
        'suggested_templates': _suggested_templates(color_family),
        'perceptual_hash': _dhash(gray),
        'quality_basis': ['resolution', 'sharpness', 'brightness', 'contrast', 'noise', 'clipping'],
    }


def analyze_image_batch(files: list[dict[str, Any]]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for item in files[:10]:
        name = str(item.get('filename') or item.get('name') or 'Ảnh')
        data = item.get('data')
        if not isinstance(data, (bytes, bytearray)):
            results.append({'name': name, 'ok': False, 'error': 'Dữ liệu ảnh không hợp lệ'})
            continue
        try:
            results.append({'name': name, 'ok': True, 'analysis': analyze_image_bytes(bytes(data))})
        except Exception as exc:
            results.append({'name': name, 'ok': False, 'error': str(exc)})

    duplicates: list[dict[str, Any]] = []
    for left_index in range(len(results)):
        left = results[left_index]
        if not left.get('ok'):
            continue
        left_hash = left['analysis'].get('perceptual_hash')
        for right_index in range(left_index + 1, len(results)):
            right = results[right_index]
            if not right.get('ok'):
                continue
            distance = _hamming_hex(left_hash, right['analysis'].get('perceptual_hash'))
            if distance <= 6:
                duplicates.append({
                    'first': left['name'],
                    'second': right['name'],
                    'distance': distance,
                    'type': 'duplicate' if distance <= 2 else 'near-duplicate',
                })
    return {'items': results, 'duplicates': duplicates, 'model': 'OpenCV Image Quality v2'}
