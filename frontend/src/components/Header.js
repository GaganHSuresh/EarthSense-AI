import React from 'react';

const TABS = [
  { id: 'analysis',   icon: '🛰️', label: 'Satellite Analysis' },
  { id: 'protection', icon: '🛡️', label: 'Civilian Protection', badge: 'LIVE' },
];

export default function Header({ activeTab, setActiveTab, user, onLogout }) {
  return (
    <header style={{
      height: '64px',
      background: 'var(--bg-panel)',
      borderBottom: '1px solid var(--border)',
      display: 'flex',
      alignItems: 'center',
      padding: '0 16px',
      gap: '0',
      position: 'sticky',
      top: 0,
      zIndex: 100
    }}>

      {/* Logo block */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginRight: '28px' }}>
        <div style={{
          width: '36px', height: '36px',
          background: 'linear-gradient(135deg, #1d4ed8, #06b6d4)',
          borderRadius: '8px',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: '18px',
          boxShadow: '0 0 16px rgba(6,182,212,0.35)'
        }}>🌍</div>
        <div>
          <div style={{
            fontFamily: 'var(--font-display)',
            fontSize: '18px',
            fontWeight: 700,
            letterSpacing: '0.08em',
            color: 'var(--text-primary)',
            lineHeight: 1
          }}>EARTHSENSE AI</div>
          <div style={{
            fontFamily: 'var(--font-mono)',
            fontSize: '9px',
            color: 'var(--accent-cyan)',
            letterSpacing: '0.14em',
            marginTop: '1px'
          }}>SATELLITE INTELLIGENCE PLATFORM</div>
        </div>
      </div>

      {/* Divider */}
      <div style={{ width: '1px', height: '32px', background: 'var(--border)', marginRight: '20px' }} />

      {/* Tabs */}
      <nav style={{ display: 'flex', gap: '4px' }}>
        {TABS.map(tab => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex', alignItems: 'center', gap: '7px',
                padding: '6px 14px',
                background: active ? 'rgba(59,130,246,0.12)' : 'transparent',
                border: active ? '1px solid rgba(59,130,246,0.4)' : '1px solid transparent',
                borderRadius: '8px',
                color: active ? 'var(--accent-blue)' : 'var(--text-secondary)',
                cursor: 'pointer',
                fontFamily: 'var(--font-display)',
                fontSize: '13px',
                fontWeight: 600,
                letterSpacing: '0.05em',
                transition: 'all 0.15s'
              }}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
              {tab.badge && (
                <span style={{
                  fontFamily: 'var(--font-mono)',
                  fontSize: '9px',
                  background: 'var(--accent-green)',
                  color: '#000',
                  padding: '1px 5px',
                  borderRadius: '3px',
                  fontWeight: 700,
                  letterSpacing: '0.06em'
                }}>{tab.badge}</span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Right — user info + logout */}
      <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <div className="pulse-dot" />
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--accent-green)' }}>
            SYSTEM ONLINE
          </span>
        </div>
        {user && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{
              fontFamily: 'var(--font-mono)', fontSize: '11px',
              color: 'var(--text-secondary)'
            }}>
              {user.name.toUpperCase()}
            </span>
            <button
              onClick={onLogout}
              style={{
                background: 'transparent',
                border: '1px solid var(--border)',
                color: 'var(--text-muted)',
                borderRadius: '6px', padding: '3px 10px',
                fontFamily: 'var(--font-mono)', fontSize: '10px',
                cursor: 'pointer', letterSpacing: '0.06em'
              }}
            >LOGOUT</button>
          </div>
        )}
      </div>
    </header>
  );
}