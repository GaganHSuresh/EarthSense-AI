import React, { useState } from 'react';

export default function Login({ onLogin }) {
  const [isRegister, setIsRegister] = useState(false);
  const [form, setForm] = useState({
    name: '', email: '', password: '', confirm: ''
  });
  const [error, setError] = useState('');

  function handle(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
    setError('');
  }

  function submit() {
    if (!form.email || !form.password) {
      setError('Email and password are required.');
      return;
    }
    if (isRegister) {
      if (!form.name) { setError('Name is required.'); return; }
      if (form.password !== form.confirm) {
        setError('Passwords do not match.'); return;
      }
      if (form.password.length < 6) {
        setError('Password must be at least 6 characters.'); return;
      }
    }
    // UI-only — just pass through to dashboard
    onLogin({ name: form.name || form.email.split('@')[0], email: form.email });
  }

  const inputStyle = {
    width: '100%',
    background: '#0d1117',
    border: '1px solid #1f2937',
    color: '#f0f4ff',
    borderRadius: '8px',
    padding: '11px 14px',
    fontSize: '14px',
    fontFamily: 'var(--font-body)',
    outline: 'none',
    marginBottom: '12px',
    boxSizing: 'border-box'
  };

  const labelStyle = {
    fontFamily: 'var(--font-mono)',
    fontSize: '10px',
    color: '#4b5563',
    textTransform: 'uppercase',
    letterSpacing: '0.08em',
    display: 'block',
    marginBottom: '5px'
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--bg-base)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px'
    }}>
      <div style={{ width: '100%', maxWidth: '420px' }}>

        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: '32px' }}>
          <div style={{
            width: '52px', height: '52px',
            background: 'linear-gradient(135deg, #1d4ed8, #06b6d4)',
            borderRadius: '12px',
            display: 'flex', alignItems: 'center',
            justifyContent: 'center',
            fontSize: '26px', margin: '0 auto 14px'
          }}>🌍</div>
          <div style={{
            fontFamily: 'var(--font-display)',
            fontSize: '22px', fontWeight: 700,
            letterSpacing: '0.08em',
            color: 'var(--text-primary)'
          }}>EARTHSENSE AI</div>
          <div style={{
            fontFamily: 'var(--font-mono)',
            fontSize: '10px', color: 'var(--accent-cyan)',
            letterSpacing: '0.14em', marginTop: '4px'
          }}>SATELLITE INTELLIGENCE PLATFORM</div>
        </div>

        {/* Card */}
        <div style={{
          background: 'var(--bg-panel)',
          border: '1px solid var(--border)',
          borderRadius: '14px',
          padding: '28px'
        }}>

          {/* Tab switcher */}
          <div style={{
            display: 'flex', gap: '4px',
            background: '#0d1117',
            borderRadius: '8px', padding: '4px',
            marginBottom: '24px'
          }}>
            {['Login', 'Register'].map(tab => (
              <button
                key={tab}
                onClick={() => { setIsRegister(tab === 'Register'); setError(''); }}
                style={{
                  flex: 1, padding: '8px',
                  background: (tab === 'Register') === isRegister
                    ? 'var(--accent-blue)' : 'transparent',
                  color: (tab === 'Register') === isRegister
                    ? '#fff' : 'var(--text-secondary)',
                  border: 'none', borderRadius: '6px',
                  fontFamily: 'var(--font-display)',
                  fontSize: '13px', fontWeight: 600,
                  cursor: 'pointer', transition: 'all 0.2s'
                }}
              >{tab}</button>
            ))}
          </div>

          {/* Fields */}
          {isRegister && (
            <>
              <label style={labelStyle}>Full Name</label>
              <input
                name="name" placeholder="Your full name"
                value={form.name} onChange={handle}
                style={inputStyle}
              />
            </>
          )}

          <label style={labelStyle}>Email Address</label>
          <input
            name="email" type="email"
            placeholder="you@example.com"
            value={form.email} onChange={handle}
            style={inputStyle}
          />

          <label style={labelStyle}>Password</label>
          <input
            name="password" type="password"
            placeholder="••••••••"
            value={form.password} onChange={handle}
            style={inputStyle}
          />

          {isRegister && (
            <>
              <label style={labelStyle}>Confirm Password</label>
              <input
                name="confirm" type="password"
                placeholder="••••••••"
                value={form.confirm} onChange={handle}
                style={{ ...inputStyle, marginBottom: '0' }}
              />
            </>
          )}

          {/* Error */}
          {error && (
            <div style={{
              marginTop: '10px',
              background: 'rgba(239,68,68,0.1)',
              border: '1px solid rgba(239,68,68,0.3)',
              borderRadius: '6px', padding: '8px 12px',
              fontFamily: 'var(--font-mono)',
              fontSize: '11px', color: '#ef4444'
            }}>
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            onClick={submit}
            style={{
              width: '100%', marginTop: '18px',
              padding: '12px',
              background: 'linear-gradient(135deg, #1d4ed8, #06b6d4)',
              color: '#fff', border: 'none',
              borderRadius: '8px',
              fontFamily: 'var(--font-display)',
              fontSize: '14px', fontWeight: 700,
              letterSpacing: '0.06em',
              cursor: 'pointer',
              boxShadow: '0 0 20px rgba(6,182,212,0.25)'
            }}
          >
            {isRegister ? 'CREATE ACCOUNT' : 'SIGN IN'}
          </button>

          {/* Classification notice */}
          <div style={{
            marginTop: '20px', textAlign: 'center',
            fontFamily: 'var(--font-mono)',
            fontSize: '10px', color: 'var(--text-muted)',
            letterSpacing: '0.06em'
          }}>
            🔒 RESTRICTED ACCESS · FOR AUTHORISED USERS ONLY
          </div>
        </div>

        {/* Footer */}
        <div style={{
          textAlign: 'center', marginTop: '16px',
          fontFamily: 'var(--font-mono)',
          fontSize: '10px', color: 'var(--text-muted)'
        }}>
          AIML Group 46 · Parul University · Vadodara
        </div>
      </div>
    </div>
  );
}
