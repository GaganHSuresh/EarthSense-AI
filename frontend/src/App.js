import React, { useState } from 'react';
import Header         from './components/Header';
import UploadPanel    from './components/UploadPanel';
import ResultPanel    from './components/ResultPanel';
import MapView        from './components/MapView';
import ProtectionMap  from './components/ProtectionMap';
import Login          from './components/Login';
import { Toaster }    from 'react-hot-toast';

export default function App() {
  const [user,      setUser]      = useState(null);
  const [result,    setResult]    = useState(null);
  const [loading,   setLoading]   = useState(false);
  const [filename,  setFilename]  = useState('');
  const [activeTab, setActiveTab] = useState('analysis');

  // Show login page until user signs in
  if (!user) {
    return <Login onLogin={setUser} />;
  }

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-base)' }}>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'var(--bg-card)',
            color: 'var(--text-primary)',
            border: '1px solid var(--border-bright)',
            fontFamily: 'var(--font-body)',
            fontSize: '13px'
          }
        }}
      />

      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        user={user}
        onLogout={() => setUser(null)}
      />

      {activeTab === 'analysis' && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: '360px 1fr',
          gap: '12px', padding: '12px',
          maxWidth: '1600px', margin: '0 auto',
          height: 'calc(100vh - 64px)'
        }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', overflow: 'auto' }}>
            <UploadPanel
              setResult={setResult}
              setLoading={setLoading}
              setFilename={setFilename}
              loading={loading}
            />
            {result && <ResultPanel result={result} filename={filename} />}
          </div>
          <MapView result={result} />
        </div>
      )}

      {activeTab === 'protection' && <ProtectionMap />}
    </div>
  );
}