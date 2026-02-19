from flask import Blueprint, request, jsonify
from database.mongo import get_db
from database.schemas import create_user, create_worker, create_dept_officer
import jwt
import datetime
import re
from config import Config

auth_bp = Blueprint('auth', __name__)

# ── Helpers ────────────────────────────────────────────────────────────────────

USERNAME_RE = re.compile(r'^[a-z0-9_]{3,20}$')

def _username_taken(db, username: str) -> bool:
    """Return True if username already exists in any collection."""
    lo = username.lower()
    return bool(
        db.users.find_one({'username': lo}) or
        db.workers.find_one({'username': lo}) or
        db.dept_officers.find_one({'username': lo}) or
        db.admins.find_one({'username': lo})
    )

def _email_taken(db, email: str) -> bool:
    return bool(
        db.users.find_one({'email': email}) or
        db.workers.find_one({'email': email}) or
        db.dept_officers.find_one({'email': email}) or
        db.admins.find_one({'email': email})
    )

def _find_user_by_identifier(db, identifier: str):
    """
    Look up a user by email OR username across all collections.
    Returns (user_dict, role_string) or (None, None).
    """
    id_lo = identifier.lower()

    # ── Citizens
    u = db.users.find_one({'email': identifier}) or db.users.find_one({'username': id_lo})
    if u:
        return u, 'citizen'

    # ── Workers
    u = db.workers.find_one({'email': identifier}) or db.workers.find_one({'username': id_lo})
    if u:
        return u, 'worker'

    # ── Dept Officers (no username; email only)
    u = db.dept_officers.find_one({'email': identifier})
    if u:
        return u, 'dept_officer'

    # ── Admins / Governance (email only)
    u = db.admins.find_one({'email': identifier})
    if u:
        return u, u.get('role', 'admin')

    return None, None


def _validate_password(password: str):
    """Returns an error string or None if valid."""
    if len(password) < 8:
        return 'Password must be at least 8 characters long.'
    if not re.search(r'[A-Z]', password):
        return 'Password must contain at least one uppercase letter.'
    if not re.search(r'[a-z]', password):
        return 'Password must contain at least one lowercase letter.'
    if not re.search(r'[0-9]', password):
        return 'Password must contain at least one digit.'
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]', password):
        return 'Password must contain at least one special character (!@#$%^&*).'
    return None


# ── REGISTER ───────────────────────────────────────────────────────────────────

@auth_bp.route('/register', methods=['POST'])
def register():
    db = get_db()
    data = request.json or {}

    email    = (data.get('email') or '').strip().lower()
    password = data.get('password', '')
    role     = data.get('role', 'Citizen')
    name     = (data.get('name') or '').strip()

    # ── Basic field checks ────────────────────────────────────────────────────
    if not email or not password:
        return jsonify({'error': 'Email and password are required.'}), 400
    if not name:
        return jsonify({'error': 'Full name is required.'}), 400

    pw_error = _validate_password(password)
    if pw_error:
        return jsonify({'error': pw_error}), 400

    print(f"[AUTH REGISTER] {email} → {role}")

    # ── Email uniqueness ──────────────────────────────────────────────────────
    if _email_taken(db, email):
        return jsonify({'error': 'An account with this email already exists.'}), 400

    # ── Route by role ─────────────────────────────────────────────────────────

    # ════════════════════════════════════════════════════
    #  CITIZEN  – adds username
    # ════════════════════════════════════════════════════
    if role == 'Citizen':
        username = (data.get('username') or '').strip().lower()
        if not username:
            return jsonify({'error': 'Username is required for citizen registration.'}), 400
        if not USERNAME_RE.match(username):
            return jsonify({'error': 'Username must be 3–20 chars, lowercase letters/numbers/underscore only.'}), 400
        if _username_taken(db, username):
            return jsonify({'error': f'Username @{username} is already taken. Please choose another.'}), 400

        new_user = create_user(name=name, email=email, password_hash=password, role='Citizen', username=username)
        result   = db.users.insert_one(new_user)
        user_id  = str(result.inserted_id)
        collection = 'users'

    # ════════════════════════════════════════════════════
    #  WORKER  – free registration, just pick department
    # ════════════════════════════════════════════════════
    elif role == 'Worker':
        username = (data.get('username') or '').strip().lower()
        if not username:
            return jsonify({'error': 'Username is required for worker registration.'}), 400
        if not USERNAME_RE.match(username):
            return jsonify({'error': 'Username must be 3–20 chars, lowercase letters/numbers/underscore only.'}), 400
        if _username_taken(db, username):
            return jsonify({'error': f'Username @{username} is already taken. Please choose another.'}), 400

        dept = (data.get('department') or '').strip()
        if not dept:
            return jsonify({'error': 'Department is required for worker registration.'}), 400

        new_worker = create_worker(
            name=name, email=email, department_id=dept,
            password_hash=password, role='Worker', username=username
        )
        result  = db.workers.insert_one(new_worker)
        user_id = str(result.inserted_id)
        collection = 'workers'

    # ════════════════════════════════════════════════════
    #  DEPT OFFICER  – authority code required (like admin)
    # ════════════════════════════════════════════════════
    elif role == 'dept_officer':
        authority_code = (data.get('authority_code') or '').strip().upper()
        if not authority_code:
            return jsonify({'error': 'An Authority Code is required for Department Officer registration.'}), 400

        from routes.authority_codes import verify_authority_code, mark_code_used
        code_check = verify_authority_code(authority_code, 'dept_officer')
        if not code_check['valid']:
            return jsonify({'error': code_check['error']}), 403
        if code_check.get('already_used'):
            return jsonify({'error': 'This authority code has already been used. Contact JanSetu administration.'}), 403

        dept = code_check['department']

        # One officer per department
        existing_officer = db.dept_officers.find_one({
            'department_id': {'$in': [dept, f'{dept} Department']}
        })
        if existing_officer:
            return jsonify({
                'error': f'A Department Officer already exists for the {dept} department. '
                         f'Each department can only have one officer.'
            }), 400

        new_officer = create_dept_officer(
            name=name, email=email, department_id=dept,
            password_hash=password, role='dept_officer'
        )
        new_officer['authority_code_used'] = authority_code
        result   = db.dept_officers.insert_one(new_officer)
        user_id  = str(result.inserted_id)
        mark_code_used(authority_code, user_id)
        collection = 'dept_officers'

    # ════════════════════════════════════════════════════
    #  ADMIN / GOVERNANCE  – existing access code flow
    # ════════════════════════════════════════════════════
    elif role in ['admin', 'governance']:
        access_code = (data.get('access_code') or '').strip().upper()
        from routes.admin_routes import VALID_ADMIN_CODES
        if not access_code or access_code not in VALID_ADMIN_CODES:
            return jsonify({'error': 'Invalid or missing access code. Only developer-generated codes are accepted.'}), 403
        if VALID_ADMIN_CODES[access_code] != role:
            return jsonify({'error': f'This access code is for {VALID_ADMIN_CODES[access_code]} role, not {role}.'}), 403

        new_admin = {
            'name': name,
            'email': email,
            'password_hash': password,
            'role': role,
            'department': data.get('department', 'Administration'),
            'district': data.get('district', ''),
            'access_code_used': access_code,
            'created_at': datetime.datetime.utcnow()
        }
        result     = db.admins.insert_one(new_admin)
        user_id    = str(result.inserted_id)
        collection = 'admins'

    else:
        return jsonify({'error': f'Unknown role: {role}'}), 400

    # ── Map any guest complaints to the new account ───────────────────────────
    try:
        mapped = db.complaints.update_many(
            {'email': email, 'user_id': 'Anonymous'},
            {'$set': {'user_id': user_id}}
        )
        if mapped.modified_count > 0:
            print(f"[AUTH REGISTER] Mapped {mapped.modified_count} guest complaint(s) → {user_id}")
    except Exception as e:
        print(f"[AUTH REGISTER] Guest mapping error: {e}")

    print(f"[AUTH REGISTER] ✅ {user_id} in {collection}")
    return jsonify({
        'message': f'{role} registered successfully',
        'user_id': user_id,
        'role': role,
        'collection': collection
    }), 201


# ── LOGIN ──────────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['POST'])
def login():
    print("--- [AUTH LOGIN] ---")
    try:
        db  = get_db()
        data = request.json or {}

        # Accept 'identifier' (username OR email) + 'email' fallback
        identifier = (data.get('identifier') or data.get('email') or '').strip()
        password   = data.get('password', '')
        context    = data.get('context', 'public')  # 'public' | 'admin_portal'

        if not identifier or not password:
            return jsonify({'error': 'Identifier (email or username) and password are required.'}), 400

        print(f"[AUTH LOGIN] identifier={identifier}  context={context}")

        user, role = _find_user_by_identifier(db, identifier)

        # ── Fallback hardcoded demo accounts ─────────────────────────────────
        if not user and identifier in ('admin@jansetu.ai', 'admin') and password == 'admin123':
            user = {'_id': 'admin_001', 'name': 'System Admin', 'email': 'admin@jansetu.ai',
                    'password_hash': 'admin123', 'role': 'admin'}
            role = 'admin'
        if not user and identifier in ('gov@jansetu.ai', 'gov') and password == 'gov123':
            user = {'_id': 'gov_001', 'name': 'Governance Head', 'email': 'gov@jansetu.ai',
                    'password_hash': 'gov123', 'role': 'governance'}
            role = 'governance'

        if not user:
            print(f"[AUTH LOGIN] Not found: {identifier}")
            return jsonify({'error': 'No account found with that email or username.'}), 401

        # ── Password check ────────────────────────────────────────────────────
        stored = user.get('password_hash') or user.get('password', '')
        if stored != password:
            print(f"[AUTH LOGIN] Password mismatch for {identifier}")
            return jsonify({'error': 'Incorrect password.'}), 401

        # ── Portal guard ──────────────────────────────────────────────────────
        if context == 'public' and role in ['admin', 'governance']:
            return jsonify({'error': 'Administration roles must login via the administration portal.'}), 403
        if context == 'admin_portal' and role not in ['admin', 'governance']:
            return jsonify({'error': 'Only administration roles can login from this portal.'}), 403

        user_id = str(user['_id'])

        token = jwt.encode({
            'user_id': user_id,
            'role': role,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }, Config.SECRET_KEY, algorithm='HS256')

        # Map lingering guest complaints
        try:
            mapped = db.complaints.update_many(
                {'email': user.get('email', ''), 'user_id': 'Anonymous'},
                {'$set': {'user_id': user_id}}
            )
            if mapped.modified_count > 0:
                print(f"[AUTH LOGIN] Mapped {mapped.modified_count} guest complaint(s) → {user_id}")
        except Exception as e:
            print(f"[AUTH LOGIN] Guest mapping error: {e}")

        print(f"[AUTH LOGIN] ✅ {identifier} ({role})")
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id':         user_id,
                'name':       user.get('name', ''),
                'username':   user.get('username', ''),
                'email':      user.get('email', ''),
                'role':       role,
                'department': user.get('department_id') or user.get('department'),
                'district':   user.get('district', ''),
            }
        }), 200

    except Exception as e:
        print(f"[AUTH LOGIN] CRITICAL: {e}")
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Server Error: {str(e)}'}), 500
