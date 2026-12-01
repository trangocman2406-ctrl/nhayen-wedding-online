"""Công cụ tính giá thiệp in theo các lựa chọn khách hàng."""
from __future__ import annotations

from typing import Any


def _to_int(value: Any, default: int = 0, minimum: int = 0, maximum: int = 100000) -> int:
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        number = default
    return max(minimum, min(maximum, number))


def _to_money(value: Any) -> int:
    return _to_int(value, 0, 0, 100_000_000)


def _base_unit_price(quantity: int, product: str) -> int:
    if product == 'fold3':
        if quantity < 150:
            return 10000
        if quantity < 400:
            return 4500
        if quantity < 800:
            return 4000
        if quantity < 1300:
            return 3700
        return 3500
    if quantity < 150:
        return 8000
    if quantity < 400:
        return 3900
    if quantity < 800:
        return 3400
    if quantity < 1300:
        return 2900
    return 2700


def calculate_wedding_price(options: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(options, dict):
        raise ValueError('Dữ liệu tính giá không hợp lệ')
    quantity = _to_int(options.get('quantity'), 0, 0, 100000)
    if quantity and quantity < 50:
        return {
            'ok': False,
            'error': 'Số lượng in tối thiểu là 50 bộ.',
            'minimum_quantity': 50,
        }
    product = str(options.get('product') or 'basic')
    unit = _base_unit_price(quantity or 50, product)
    lines: list[dict[str, Any]] = []

    def add_line(label: str, amount: int, kind: str = 'fixed') -> None:
        if amount:
            lines.append({'label': label, 'amount': int(amount), 'kind': kind})

    if quantity:
        add_line(f'{quantity} bộ × {unit:,}đ', quantity * unit, 'quantity')
    two_sided = bool(options.get('two_sided'))
    map_print = bool(options.get('map_print'))
    paper_230 = bool(options.get('paper_230'))
    emboss = bool(options.get('emboss'))
    foil = bool(options.get('foil'))
    mold_count = _to_int(options.get('mold_count'), 1 if (emboss or foil) else 0, 0, 10)

    if quantity and two_sided:
        add_line('In ruột hai mặt', quantity * 1000, 'quantity')
    if quantity and map_print:
        map_unit = _to_int(options.get('map_unit_price'), 500, 0, 1000)
        add_line('In bản đồ', quantity * map_unit, 'quantity')
    if quantity and paper_230:
        add_line('Nâng giấy 230gsm', quantity * 1000, 'quantity')
    if quantity and emboss:
        add_line('Dập nổi', quantity * 1000, 'quantity')
    if quantity and foil:
        add_line('Ép kim', quantity * 1000, 'quantity')
    if mold_count:
        mold_price = _to_int(options.get('mold_price'), 200000, 0, 2_000_000)
        add_line(f'{mold_count} khuôn', mold_count * mold_price)

    add_line('Phí thiết kế riêng', _to_money(options.get('design_fee')))
    add_line('Phí giao hàng dự kiến', _to_money(options.get('shipping_fee')))
    total = sum(row['amount'] for row in lines)
    return {
        'ok': True,
        'quantity': quantity,
        'unit_price': unit if quantity else 0,
        'currency': 'VND',
        'lines': lines,
        'total': total,
        'note': 'Giá cuối cùng do Nhà Yến xác nhận theo mẫu, giấy và gia công thực tế.',
    }
