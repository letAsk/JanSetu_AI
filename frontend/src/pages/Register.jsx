import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { registerUser, loginUser, verifyAuthorityCode } from '../services/api';
import { motion, AnimatePresence } from 'framer-motion';

// ── Constants ──────────────────────────────────────────────────────────────────
const USERNAME_RE = /^[a-z0-9_]{3,20}$/;

const DEPARTMENTS = [
    { value: 'Water', label: '💧 Water Supply' },
    { value: 'Road', label: '🛣️ Roads & Transport' },
    { value: 'Electricity', label: '⚡ Electricity' },
    { value: 'Sanitation', label: '🧹 Sanitation' },
];

const getDashboardPath = (role) => {
    switch ((role || '').toLowerCase()) {
        case 'citizen': return '/user-dashboard';
        case 'worker': return '/worker-dashboard';
        case 'dept_officer': return '/dept-officer-dashboard';
        case 'admin': return '/admin-dashboard';
        case 'governance': return '/governance-dashboard';
        default: return '/';
    }
};

// ── Small UI helpers ───────────────────────────────────────────────────────────
const PwCheck = ({ label, ok }) => (
    <div style={{
        display: 'flex', gap: 6, alignItems: 'center', fontSize: 12,
        color: ok ? '#22c55e' : 'var(--text-secondary)'
    }}>
        <span style={{ fontSize: 10 }}>{ok ? '✅' : '⬜'}</span>
        {label}
    </div>
);

const Field = ({ label, hint, required, children, hintColor }) => (
    <div style={{ marginBottom: 20 }}>
        <label style={{
            display: 'block', fontSize: 13, fontWeight: 600,
            color: 'var(--text-secondary)', marginBottom: 8
        }}>
            {label} {required && <span style={{ color: '#f44336' }}>*</span>}
        </label>
        {children}
        {hint && (
            <p style={{ fontSize: 11, color: hintColor || 'var(--text-secondary)', margin: '4px 0 0' }}>
                {hint}
            </p>
        )}
    </div>
);

// ── Main component ─────────────────────────────────────────────────────────────
const Register = () => {
    const navigate = useNavigate();

    // Common fields
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [role, setRole] = useState('Citizen');
    const [showPassword, setShowPassword] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');

    // Citizen & Worker
    const [username, setUsername] = useState('');

    // Worker only
    const [department, setDepartment] = useState('');

    // Dept Officer only – authority code
    const [authorityCode, setAuthorityCode] = useState('');
    const [codeStatus, setCodeStatus] = useState(null); // null | 'checking' | object
    const [departmentLocked, setDepartmentLocked] = useState('');

    // Reset role-specific fields when switching role
    useEffect(() => {
        setUsername('');
        setDepartment('');
        setAuthorityCode('');
        setCodeStatus(null);
        setDepartmentLocked('');
        setError('');
    }, [role]);

    // ── Password strength ─────────────────────────────────────────────────────
    const pwChecks = [
        { label: 'Min 8 chars', test: p => p.length >= 8 },
        { label: 'Uppercase letter', test: p => /[A-Z]/.test(p) },
        { label: 'Lowercase letter', test: p => /[a-z]/.test(p) },
        { label: 'A digit (0–9)', test: p => /[0-9]/.test(p) },
        { label: 'Special char (!@#$%…)', test: p => /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(p) },
    ];
    const pwValid = pwChecks.every(c => c.test(password));

    // ── Derived flags ──────────────────────────────────────────────────────────
    const isWorker = role === 'Worker';
    const isCitizen = role === 'Citizen';
    const isOfficer = role === 'dept_officer';

    const showUsername = isCitizen || isWorker;
    const showDeptDrop = isWorker;   // Workers pick department from dropdown
    const showAuthCode = isOfficer;  // Only dept_officer needs authority code

    const usernameValid = USERNAME_RE.test(username);

    // ── Authority code verification (on blur) ─────────────────────────────────
    const handleCodeBlur = async () => {
        if (!authorityCode.trim()) return;
        setCodeStatus('checking');
        try {
            const res = await verifyAuthorityCode(authorityCode.trim(), 'dept_officer');
            setCodeStatus(res);
            setDepartmentLocked(res.valid ? res.department : '');
        } catch (err) {
            const msg = err.response?.data?.error || 'Code verification failed.';
            setCodeStatus({ valid: false, error: msg });
            setDepartmentLocked('');
        }
    };

    // ── Submit ────────────────────────────────────────────────────────────────
    const handleRegister = async (e) => {
        e.preventDefault();
        setError('');

        if (!pwValid) { setError('Password does not meet all requirements.'); return; }
        if (showUsername && !usernameValid) {
            setError('Username must be 3–20 chars, lowercase letters/numbers/underscores only.'); return;
        }
        if (showDeptDrop && !department) {
            setError('Please select your department.'); return;
        }
        if (showAuthCode && !codeStatus?.valid) {
            setError('Please enter and verify a valid Authority Code first.'); return;
        }

        setIsLoading(true);
        try {
            const payload = { name, email, password, role };
            if (showUsername) payload.username = username;
            if (showDeptDrop) payload.department = department;
            if (showAuthCode) payload.authority_code = authorityCode.trim().toUpperCase();

            await registerUser(payload);
            const loginRes = await loginUser(email, password);
            navigate(getDashboardPath(loginRes.user?.role || role));
        } catch (err) {
            setError(err.response?.data?.error || 'Registration failed. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    // ── Submit disabled guard ─────────────────────────────────────────────────
    const disabled = isLoading || !pwValid ||
        (showUsername && !usernameValid) ||
        (showDeptDrop && !department) ||
        (showAuthCode && !codeStatus?.valid);

    // ── Render ────────────────────────────────────────────────────────────────
    return (
        <div className="page-bg" style={{
            minHeight: '100vh', display: 'flex', alignItems: 'flex-start',
            justifyContent: 'center', padding: '40px 20px',
            position: 'relative', overflow: 'hidden'
        }}>
            <div className="blob" style={{ width: 400, height: 400, background: 'var(--bg-secondary)', top: '-10%', right: '-5%' }} />
            <div className="blob" style={{ width: 300, height: 300, background: 'rgba(43,107,255,0.06)', bottom: '10%', left: '-5%' }} />

            <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
                style={{ width: '100%', maxWidth: 480, position: 'relative', zIndex: 1, paddingTop: 20 }}>

                {/* ── Header ── */}
                <div style={{ textAlign: 'center', marginBottom: 28 }}>
                    <Link to="/" style={{ textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 10, marginBottom: 20 }}>
                        <div style={{
                            width: 40, height: 40, borderRadius: '50%', background: 'var(--accent)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            color: 'white', fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: 16
                        }}>JS</div>
                        <span style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 22, color: 'var(--text-primary)' }}>
                            JanSetu<span style={{ color: 'var(--accent)' }}>AI</span>
                        </span>
                    </Link>
                    <h2 style={{ fontSize: 26, marginBottom: 6 }}>Create Account</h2>
                    <p style={{ fontSize: 14, color: 'var(--text-secondary)', margin: 0 }}>
                        Join JanSetu to make your community better
                    </p>
                </div>

                <div className="card-js" style={{ padding: '28px 32px' }}>

                    {/* ── Error banner ── */}
                    <AnimatePresence>
                        {error && (
                            <motion.div key="err"
                                initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}
                                style={{
                                    padding: '12px 16px', borderRadius: 12, marginBottom: 20,
                                    background: '#fef2f2', border: '1px solid #fecaca',
                                    color: 'var(--color-danger)', fontSize: 14, fontWeight: 500
                                }}>
                                ⚠️ {error}
                            </motion.div>
                        )}
                    </AnimatePresence>

                    <form onSubmit={handleRegister}>

                        {/* ── Role selector ── */}
                        <Field label="I am registering as">
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 10 }}>
                                {[
                                    { key: 'Citizen', icon: '👤', label: 'Citizen', sub: 'Report issues' },
                                    { key: 'Worker', icon: '👷', label: 'Field Worker', sub: 'Choose dept.' },
                                    { key: 'dept_officer', icon: '🏛️', label: 'Dept Officer', sub: 'Auth code req.' },
                                ].map(r => (
                                    <button key={r.key} type="button" onClick={() => setRole(r.key)}
                                        style={{
                                            padding: '10px 8px', borderRadius: 14, cursor: 'pointer',
                                            border: role === r.key ? '2px solid var(--accent)' : '2px solid var(--border-light)',
                                            background: role === r.key ? 'var(--bg-secondary)' : 'var(--surface)',
                                            color: role === r.key ? 'var(--accent)' : 'var(--text-secondary)',
                                            fontWeight: 600, fontSize: 12, fontFamily: 'var(--font-body)',
                                            transition: 'all 0.2s', textAlign: 'center'
                                        }}>
                                        <div style={{ fontSize: 20, marginBottom: 4 }}>{r.icon}</div>
                                        <div>{r.label}</div>
                                        <div style={{ fontSize: 10, opacity: 0.65, marginTop: 2 }}>{r.sub}</div>
                                    </button>
                                ))}
                            </div>
                        </Field>

                        {/* ── Dept Officer: Authority Code ── */}
                        <AnimatePresence>
                            {showAuthCode && (
                                <motion.div key="auth-code"
                                    initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>

                                    <div style={{
                                        padding: '14px 16px', borderRadius: 14, marginBottom: 20,
                                        background: 'linear-gradient(135deg,#f0f7ff,#e8f4fd)',
                                        border: '1px solid rgba(43,107,255,0.2)'
                                    }}>
                                        <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--accent)', marginBottom: 4 }}>
                                            🔑 Authority Code Required
                                        </div>
                                        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                                            Enter the code issued by JanSetu administration. It identifies your department automatically.
                                        </div>
                                    </div>

                                    <Field label="Authority Code" required
                                        hint={
                                            codeStatus === 'checking' ? '🔄 Verifying...' :
                                                codeStatus?.valid ? `✅ Valid — Department: ${codeStatus.department}` :
                                                    codeStatus?.error ? `❌ ${codeStatus.error}` :
                                                        'Format: JSOFF-ROAD-2026-O001'
                                        }
                                        hintColor={
                                            codeStatus?.valid ? '#22c55e' :
                                                codeStatus?.error ? '#f44336' : undefined
                                        }>
                                        <input type="text" className="input-js"
                                            placeholder="JSOFF-DEPT-2026-O001"
                                            value={authorityCode}
                                            onChange={e => {
                                                setAuthorityCode(e.target.value.toUpperCase());
                                                setCodeStatus(null);
                                                setDepartmentLocked('');
                                            }}
                                            onBlur={handleCodeBlur}
                                            style={{
                                                fontFamily: 'monospace', letterSpacing: '0.05em',
                                                borderColor: codeStatus?.valid ? '#22c55e' : codeStatus?.error ? '#f44336' : undefined
                                            }}
                                        />
                                    </Field>

                                    {codeStatus?.valid && departmentLocked && (
                                        <div style={{
                                            padding: '10px 14px', borderRadius: 10, marginBottom: 20,
                                            background: '#e6f4ea', border: '1px solid #86efac',
                                            fontSize: 13, fontWeight: 600, color: '#166534'
                                        }}>
                                            ✅ Department auto-set: <strong>{departmentLocked}</strong>
                                        </div>
                                    )}
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* ── Full Name ── */}
                        <Field label="Full Name" required>
                            <input type="text" className="input-js" placeholder="Ravi Kumar Singh"
                                value={name} onChange={e => setName(e.target.value)} required />
                        </Field>

                        {/* ── Username (Citizen & Worker) ── */}
                        <AnimatePresence>
                            {showUsername && (
                                <motion.div key="username"
                                    initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
                                    <Field label="Username" required
                                        hint={
                                            username.length === 0
                                                ? 'Unique handle — 3–20 chars, a–z, 0–9, underscore.'
                                                : usernameValid ? '✅ Valid username' : '❌ 3–20 chars, a–z / 0–9 / _ only'
                                        }
                                        hintColor={
                                            username.length === 0 ? undefined :
                                                usernameValid ? '#22c55e' : '#f44336'
                                        }>
                                        <div style={{ position: 'relative' }}>
                                            <span style={{
                                                position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
                                                fontSize: 14, fontWeight: 700, color: 'var(--text-secondary)'
                                            }}>@</span>
                                            <input type="text" className="input-js"
                                                placeholder="your_username"
                                                value={username}
                                                onChange={e => setUsername(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ''))}
                                                required
                                                style={{
                                                    paddingLeft: 30,
                                                    borderColor: username.length > 0
                                                        ? (usernameValid ? '#22c55e' : '#f44336')
                                                        : undefined
                                                }}
                                            />
                                        </div>
                                    </Field>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* ── Department dropdown (Worker only) ── */}
                        <AnimatePresence>
                            {showDeptDrop && (
                                <motion.div key="dept"
                                    initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
                                    <Field label="Department" required
                                        hint={!department ? 'Select the department you will work in.' : undefined}>
                                        <select className="input-js" value={department}
                                            onChange={e => setDepartment(e.target.value)}
                                            required
                                            style={{ borderColor: !department ? '#f44336' : '#22c55e' }}>
                                            <option value="">— Select Department —</option>
                                            {DEPARTMENTS.map(d => (
                                                <option key={d.value} value={d.value}>{d.label}</option>
                                            ))}
                                        </select>
                                    </Field>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* ── Email ── */}
                        <Field label="Email Address" required>
                            <input type="email" className="input-js" placeholder="you@example.com"
                                value={email} onChange={e => setEmail(e.target.value)}
                                required autoComplete="email" />
                        </Field>

                        {/* ── Password ── */}
                        <Field label="Password" required>
                            <div style={{ position: 'relative' }}>
                                <input type={showPassword ? 'text' : 'password'}
                                    className="input-js"
                                    placeholder="Secure password"
                                    value={password}
                                    onChange={e => setPassword(e.target.value)}
                                    required
                                    style={{ paddingRight: 44 }}
                                />
                                <button type="button" onClick={() => setShowPassword(p => !p)}
                                    style={{
                                        position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)',
                                        background: 'none', border: 'none', cursor: 'pointer', fontSize: 16, opacity: 0.5
                                    }}>
                                    {showPassword ? '🙈' : '👁️'}
                                </button>
                            </div>
                        </Field>

                        {/* ── Password checklist ── */}
                        {password && (
                            <div style={{
                                display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4,
                                marginBottom: 20, padding: '12px 14px',
                                background: 'var(--bg-secondary)', borderRadius: 12
                            }}>
                                {pwChecks.map(c => <PwCheck key={c.label} label={c.label} ok={c.test(password)} />)}
                            </div>
                        )}

                        {/* ── Submit ── */}
                        <button type="submit" className="btn-primary"
                            disabled={disabled}
                            style={{ width: '100%', opacity: disabled ? 0.55 : 1 }}>
                            {isLoading ? 'Creating Account...' : 'Create Account'}
                        </button>
                    </form>

                    <div style={{ textAlign: 'center', marginTop: 24, paddingTop: 20, borderTop: '1px solid var(--border-light)' }}>
                        <p style={{ fontSize: 14, color: 'var(--text-secondary)', margin: 0 }}>
                            Already have an account?{' '}
                            <Link to="/login" style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none' }}>
                                Sign in
                            </Link>
                        </p>
                    </div>
                </div>
            </motion.div>
        </div>
    );
};

export default Register;
