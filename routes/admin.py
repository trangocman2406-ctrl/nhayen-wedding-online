import html
from urllib.parse import quote
import models
from routes import auth

WORK_LABELS = {
    'unassigned': 'Chưa giao', 'assigned': 'Đã giao', 'in_progress': 'Đang thiết kế',
    'submitted': 'Chờ duyệt', 'approved': 'Đã duyệt', 'changes_requested': 'Yêu cầu sửa',
}


def esc(value):
    return html.escape(str(value or ''), quote=True)


def money(value):
    return f"{int(value or 0):,}".replace(',', '.') + 'đ'


def dashboard(handler, message='', error=''):
    admin = auth.require_role(handler, {'admin'})
    if not admin:
        return
    topups = models.list_topup_requests()
    customers = models.list_customers()
    pending_count = sum(1 for item in topups if item.get('status') == 'pending')
    total_balance = sum(int(user.get('balance') or 0) for user in customers)
    designers = models.list_designers()
    performance = models.list_designer_performance()
    all_orders = models.list_orders()
    employees_by_id = {item['id']: item for item in designers}


    topup_rows = []
    for item in topups:
        proof = f"<a href='{esc(item.get('proof_path'))}' target='_blank'>Mở biên lai</a>" if item.get('proof_path') else 'Không có'
        if item.get('status') == 'pending':
            actions = (
                f"<form class='admin-review-form' method='post' action='/admin/topups/{esc(item['id'])}/review'>"
                "<input name='verified_bank_ref' placeholder='Mã giao dịch thực tế từ sao kê khi duyệt'>"
                "<input name='admin_note' placeholder='Ghi chú duyệt'>"
                "<button class='ny-btn ny-small' name='action' value='approve'>Duyệt & cộng tiền</button>"
                "<button class='ny-btn ny-small ny-danger' name='action' value='reject'>Từ chối</button>"
                "</form>"
            )
        else:
            label = 'Đã duyệt' if item.get('status') == 'approved' else 'Đã từ chối'
            actions = f"<span class='status-badge status-{esc(item.get('status'))}'>{label}</span>"
        topup_rows.append(
            '<tr>'
            f"<td>{esc(item.get('created_at'))}</td>"
            f"<td><b>{esc(item.get('full_name') or item.get('username'))}</b><br><small>{esc(item.get('phone'))}</small></td>"
            f"<td><b>{money(item.get('amount'))}</b></td><td>{esc(item.get('sender_name')) or '—'}</td>"
            f"<td>{esc(item.get('transfer_code')) or '—'}<br><small>Nội dung: {esc(item.get('payment_ref')) or '—'}</small><br><small>Đã đối chiếu: {esc(item.get('verified_bank_ref')) or 'Chưa có'}</small></td><td>{proof}</td><td>{actions}</td>"
            '</tr>'
        )

    customer_rows = []
    for user in customers:
        customer_rows.append(
            '<tr>'
            f"<td><b>{esc(user.get('full_name') or user.get('username'))}</b><br><small>@{esc(user.get('username'))}</small></td>"
            f"<td>{esc(user.get('phone'))}<br><small>{esc(user.get('email'))}</small></td>"
            f"<td class='address-cell'>{esc(user.get('address'))}</td><td><b>{money(user.get('balance'))}</b></td>"
            f"<td>{esc(user.get('order_count'))}</td><td>{esc(user.get('pending_topups'))}</td>"
            f"<td><form class='balance-form' method='post' action='/admin/users/{esc(user['id'])}/balance'>"
            "<input type='number' name='amount' step='1000' placeholder='+ hoặc - số tiền' required>"
            "<input name='note' placeholder='Lý do điều chỉnh'>"
            "<button class='ny-btn ny-small'>Cập nhật</button></form></td>"
            '</tr>'
        )

    staff_rows = []
    for d in performance:
        codes = [o for o in all_orders if o.get('assigned_designer_id') == d['id']]
        detail = ', '.join(f"{esc(o['order_code'])} ({esc(o.get('template_code'))}, {esc(WORK_LABELS.get(o.get('work_status'), 'Chưa giao'))})" for o in codes) or 'Chưa có đơn'
        history = models.list_work_history_for_designer(d['id'])
        timeline = ''.join(f"<div><small>{esc(h['created_at'])}</small> · <b>{esc(h['order_code'])}</b> · {esc(h['action'])} {esc(h.get('note'))}</div>" for h in history) or 'Chưa có lịch sử'
        detail += f'<details><summary>Lịch sử công việc ({len(history)} mốc)</summary>{timeline}</details>'
        next_action = 'unlock' if d['status'] != 'active' else 'lock'
        next_label = 'Mở khóa' if next_action == 'unlock' else 'Khóa'
        staff_rows.append(
            '<tr>'
            f"<td><b>{esc(d.get('full_name') or d['username'])}</b><br><small>@{esc(d['username'])} · {esc(d['status'])}</small></td>"
            f"<td>{int(d.get('assigned_count') or 0)}</td><td>{int(d.get('working_count') or 0)}</td>"
            f"<td>{int(d.get('submitted_count') or 0)}</td><td>{int(d.get('approved_count') or 0)}</td>"
            f"<td class='address-cell'>{detail}</td>"
            f"<td><form method='post' action='/admin/staff/{esc(d['id'])}/status' class='admin-review-form'>"
            f"<button class='ny-btn ny-small ny-ghost' name='action' value='{next_action}'>{next_label}</button></form>"
            f"<form method='post' action='/admin/staff/{esc(d['id'])}/reset-password' class='admin-review-form'>"
            "<input type='password' name='password' minlength='8' placeholder='Mật khẩu mới (8+)' required autocomplete='new-password'>"
            "<button class='ny-btn ny-small' type='submit'>Đặt lại mật khẩu</button></form></td></tr>"
        )

    work_rows = []
    for o in all_orders:
        current = o.get('assigned_designer_id') or ''
        options = "<option value=''>— Chưa giao —</option>" + ''.join(
            f"<option value='{esc(d['id'])}'{' selected' if current==d['id'] else ''}>{esc(d.get('full_name') or d['username'])} (@{esc(d['username'])})</option>"
            for d in designers if d.get('status') == 'active' or d['id'] == current
        )
        assignment = (
            f"<form class='admin-review-form' method='post' action='/admin/orders/{esc(o['id'])}/assign'>"
            f"<select name='designer_id'>{options}</select><button class='ny-btn ny-small'>Giao đơn</button></form>"
        )
        review = (f"<form class='admin-review-form' method='post' action='/admin/orders/{esc(o['id'])}/review-design'>"
                  "<input name='note' placeholder='Ghi chú nếu yêu cầu sửa'>"
                  "<button class='ny-btn ny-small' name='action' value='approve'>Duyệt thiết kế</button>"
                  "<button class='ny-btn ny-small ny-ghost' name='action' value='request_changes'>Yêu cầu sửa</button></form>"
                  if o.get('work_status') == 'submitted' else '')
        who = employees_by_id.get(current) or {}
        work_rows.append('<tr>'
            f"<td><a href='/designer/orders/{esc(o['id'])}'>{esc(o['order_code'])}</a><br><small>{esc(o.get('bride_name'))} &amp; {esc(o.get('groom_name'))}</small></td>"
            f"<td>{esc(o.get('template_code'))}</td><td>{esc(who.get('full_name') or who.get('username') or 'Chưa giao')}</td>"
            f"<td>{esc(WORK_LABELS.get(o.get('work_status'), 'Chưa giao'))}<br><small>{esc(o.get('work_admin_note'))}</small></td>"
            f"<td>{assignment}</td><td>{review}</td></tr>")

    return handler.render('admin_dashboard.html', {
        'admin_name': esc(admin.get('full_name') or admin.get('username')),
        'staff_rows': ''.join(staff_rows) or '<tr><td colspan="7">Chưa có nhân viên thiết kế.</td></tr>',
        'work_rows': ''.join(work_rows) or '<tr><td colspan="6">Chưa có đơn để giao.</td></tr>',
        'staff_count': str(len(designers)),
        'work_pending_count': str(sum(1 for x in all_orders if x.get('work_status')=='submitted')), 
        'pending_count': str(pending_count),
        'customer_count': str(len(customers)),
        'total_balance': money(total_balance),
        'topup_rows': ''.join(topup_rows) or '<tr><td colspan="7">Chưa có yêu cầu nạp tiền.</td></tr>',
        'customer_rows': ''.join(customer_rows) or '<tr><td colspan="7">Chưa có tài khoản khách.</td></tr>',
        'message': esc(message),
        'error': esc(error),
    })


def review_topup(handler, request_id, data):
    admin = auth.require_role(handler, {'admin'})
    if not admin:
        return
    try:
        models.review_topup(request_id, admin['id'], data.get('action'), data.get('admin_note'), data.get('verified_bank_ref'))
        message = 'Đã xử lý yêu cầu nạp tiền và cập nhật số dư khách.'
        return handler.redirect('/admin?message=' + quote(message))
    except ValueError as exc:
        return handler.redirect('/admin?error=' + quote(str(exc)))


def adjust_balance(handler, user_id, data):
    admin = auth.require_role(handler, {'admin'})
    if not admin:
        return
    try:
        models.admin_adjust_balance(user_id, data.get('amount'), admin['id'], data.get('note'))
        return handler.redirect('/admin?message=' + quote('Đã cập nhật số dư tài khoản.'))
    except ValueError as exc:
        return handler.redirect('/admin?error=' + quote(str(exc)))


# Tất cả endpoint nhân viên/giao việc phải kiểm tra role Admin ở phía máy chủ.
def create_staff(handler, data):
    if not auth.require_role(handler, {'admin'}):
        return
    try:
        models.create_designer_account(data.get('username'), data.get('full_name'), data.get('password'))
        handler.redirect('/admin?message=' + quote('Đã tạo tài khoản Designer.'))
    except ValueError as exc:
        handler.redirect('/admin?error=' + quote(str(exc)))


def staff_status(handler, staff_id, data):
    if not auth.require_role(handler, {'admin'}):
        return
    try:
        models.update_designer_status(staff_id, data.get('action'))
        handler.redirect('/admin?message=' + quote('Đã cập nhật tài khoản nhân viên.'))
    except ValueError as exc:
        handler.redirect('/admin?error=' + quote(str(exc)))


def staff_password(handler, staff_id, data):
    if not auth.require_role(handler, {'admin'}):
        return
    try:
        models.reset_designer_password(staff_id, data.get('password'))
        handler.redirect('/admin?message=' + quote('Đã đổi mật khẩu và đăng xuất phiên cũ của nhân viên.'))
    except ValueError as exc:
        handler.redirect('/admin?error=' + quote(str(exc)))


def assign_order(handler, order_id, data):
    user = auth.require_role(handler, {'admin'})
    if not user:
        return
    try:
        models.assign_designer_to_order(order_id, data.get('designer_id') or None, user['id'])
        handler.redirect('/admin?message=' + quote('Đã cập nhật phân công đơn hàng.'))
    except ValueError as exc:
        handler.redirect('/admin?error=' + quote(str(exc)))


def review_work(handler, order_id, data):
    user = auth.require_role(handler, {'admin'})
    if not user:
        return
    try:
        models.review_design(order_id, user['id'], data.get('action'), data.get('note'))
        handler.redirect('/admin?message=' + quote('Đã xử lý duyệt thiết kế.'))
    except ValueError as exc:
        handler.redirect('/admin?error=' + quote(str(exc)))


def change_admin_password(handler, data):
    user = auth.require_role(handler, {'admin'})
    if not user:
        return
    if (data.get('new_password') or '') != (data.get('confirm_password') or ''):
        return handler.redirect('/admin?error=' + quote('Mật khẩu xác nhận không khớp.'))
    if len(data.get('new_password') or '') < 10:
        return handler.redirect('/admin?error=' + quote('Mật khẩu Admin mới cần ít nhất 10 ký tự.'))
    try:
        models.change_password(user['id'], data.get('old_password'), data.get('new_password'))
        return auth.logout(handler)
    except ValueError as exc:
        return handler.redirect('/admin?error=' + quote(str(exc)))
