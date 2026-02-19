"""
authority_codes.py
──────────────────
Pre-generated registration codes for Workers and Department Officers.
Works identically to VALID_ADMIN_CODES (used for admin/governance).

Format:  CODE_STRING  →  { 'role': ..., 'department': ... }

Generate new codes with:  python gen_authority_code.py
Or call POST /api/admin/generate-authority-code  (admin-only endpoint)
"""

from flask import Blueprint, request, jsonify

authority_bp = Blueprint('authority', __name__)

# ── Department Worker codes ────────────────────────────────────────────────────
# Prefix: JSWRK-<DEPT>-<YEAR>-<SERIAL>
VALID_AUTHORITY_CODES = {
    # ── ROAD DEPARTMENT ────────────────────────────────────────────────────────
    'JSWRK-ROAD-2026-W001': {'role': 'Worker',       'department': 'Road'},
    'JSWRK-ROAD-2026-W002': {'role': 'Worker',       'department': 'Road'},
    'JSWRK-ROAD-2026-W003': {'role': 'Worker',       'department': 'Road'},
    'JSWRK-ROAD-2026-W004': {'role': 'Worker',       'department': 'Road'},
    'JSWRK-ROAD-2026-W005': {'role': 'Worker',       'department': 'Road'},
    'JSOFF-ROAD-2026-O001': {'role': 'dept_officer', 'department': 'Road'},

    # ── WATER DEPARTMENT ───────────────────────────────────────────────────────
    'JSWRK-WATR-2026-W001': {'role': 'Worker',       'department': 'Water'},
    'JSWRK-WATR-2026-W002': {'role': 'Worker',       'department': 'Water'},
    'JSWRK-WATR-2026-W003': {'role': 'Worker',       'department': 'Water'},
    'JSWRK-WATR-2026-W004': {'role': 'Worker',       'department': 'Water'},
    'JSWRK-WATR-2026-W005': {'role': 'Worker',       'department': 'Water'},
    'JSOFF-WATR-2026-O001': {'role': 'dept_officer', 'department': 'Water'},

    # ── ELECTRICITY DEPARTMENT ─────────────────────────────────────────────────
    'JSWRK-ELEC-2026-W001': {'role': 'Worker',       'department': 'Electricity'},
    'JSWRK-ELEC-2026-W002': {'role': 'Worker',       'department': 'Electricity'},
    'JSWRK-ELEC-2026-W003': {'role': 'Worker',       'department': 'Electricity'},
    'JSWRK-ELEC-2026-W004': {'role': 'Worker',       'department': 'Electricity'},
    'JSWRK-ELEC-2026-W005': {'role': 'Worker',       'department': 'Electricity'},
    'JSOFF-ELEC-2026-O001': {'role': 'dept_officer', 'department': 'Electricity'},

    # ── SANITATION DEPARTMENT ──────────────────────────────────────────────────
    'JSWRK-SANI-2026-W001': {'role': 'Worker',       'department': 'Sanitation'},
    'JSWRK-SANI-2026-W002': {'role': 'Worker',       'department': 'Sanitation'},
    'JSWRK-SANI-2026-W003': {'role': 'Worker',       'department': 'Sanitation'},
    'JSWRK-SANI-2026-W004': {'role': 'Worker',       'department': 'Sanitation'},
    'JSWRK-SANI-2026-W005': {'role': 'Worker',       'department': 'Sanitation'},
    'JSOFF-SANI-2026-O001': {'role': 'dept_officer', 'department': 'Sanitation'},
}

# Track which codes have been used (keyed by code → user_id)
# In production this would be persisted to DB; for now it's in-memory + DB flag
_used_codes = set()   # populated on startup would require DB lookup


def verify_authority_code(code: str, requested_role: str = None) -> dict:
    """
    Returns:
      { 'valid': True,  'role': ..., 'department': ..., 'already_used': bool }
      { 'valid': False, 'error': ... }
    """
    key = code.strip().upper()
    if key not in VALID_AUTHORITY_CODES:
        return {'valid': False, 'error': 'Invalid authority code. Contact your department administrator.'}

    info = VALID_AUTHORITY_CODES[key]

    if requested_role and info['role'] != requested_role:
        expected = 'Worker' if info['role'] == 'Worker' else 'Department Officer'
        return {
            'valid': False,
            'error': f'This code is for a {expected} in {info["department"]} department, not {requested_role}.'
        }

    return {
        'valid': True,
        'role': info['role'],
        'department': info['department'],
        'already_used': key in _used_codes,
    }


def mark_code_used(code: str, user_id: str):
    _used_codes.add(code.strip().upper())


# ── Public API endpoints ────────────────────────────────────────────────────────

@authority_bp.route('/verify-authority-code', methods=['POST'])
def api_verify_authority_code():
    """Workers / DeptOfficers call this to validate their code before registration."""
    data = request.json or {}
    code = data.get('code', '').strip().upper()
    role = data.get('role')   # optional: 'Worker' or 'dept_officer'

    result = verify_authority_code(code, role)
    status = 200 if result['valid'] else 400
    return jsonify(result), status


@authority_bp.route('/generate-authority-code', methods=['POST'])
def api_generate_authority_code():
    """
    Admin-only: Generate a new authority code and add it to VALID_AUTHORITY_CODES.
    Requires a valid admin token (basic check via X-Admin-Key header).
    """
    import secrets, string
    data = request.json or {}

    # Simple admin key gate — not JWT for this endpoint to keep it lightweight
    admin_key = request.headers.get('X-Admin-Key', '')
    from routes.admin_routes import VALID_ADMIN_CODES
    if admin_key not in VALID_ADMIN_CODES:
        return jsonify({'error': 'Unauthorized. Provide a valid admin access code in X-Admin-Key header.'}), 403

    role       = data.get('role', 'Worker')         # 'Worker' or 'dept_officer'
    department = data.get('department', 'Road')      # Road, Water, Electricity, Sanitation
    count      = min(int(data.get('count', 1)), 20)  # max 20 at a time

    dept_prefix = {
        'Road': 'ROAD', 'Water': 'WATR',
        'Electricity': 'ELEC', 'Sanitation': 'SANI'
    }.get(department, department[:4].upper())

    role_prefix = 'JSWRK' if role == 'Worker' else 'JSOFF'
    suffix      = 'W' if role == 'Worker' else 'O'

    new_codes = []
    for _ in range(count):
        rand = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
        code = f'{role_prefix}-{dept_prefix}-2026-{suffix}{rand}'
        VALID_AUTHORITY_CODES[code] = {'role': role, 'department': department}
        new_codes.append(code)

    return jsonify({
        'message': f'{count} code(s) generated for {role} / {department}',
        'codes': new_codes,
        'role': role,
        'department': department
    }), 201
