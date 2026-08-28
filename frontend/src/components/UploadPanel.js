import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import toast from 'react-hot-toast';

export default function UploadPanel({ setResult, setLoading, setFilename, loading }) {
  const [preview, setPreview] = useState(null);
  const [progress, setProgress] = useState(0);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (!acceptedFiles.length) return;
    const file = acceptedFiles[0];
    setFilename(file.name);
    setPreview(URL.createObjectURL(file));
    setLoading(true);
    setProgress(0);

    const timer = setInterval(() => {
      setProgress(p => Math.min(p + 8, 90));
    }, 200);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await axios.post(
        '/api/analyze/full',
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } }
      );
      setProgress(100);
      setResult(res.data);
      toast.success('Analysis complete');
    } catch {
      toast.error('Analysis failed — check backend');
    } finally {
      clearInterval(timer);
      setTimeout(() => setProgress(0), 600);
      setLoading(false);
    }
  }, [setResult, setLoading, setFilename]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.jpg', '.jpeg', '.png', '.tif'] },
    multiple: false
  });

  return (
    <div className="panel">
      <div className="panel-header">
        <span className="panel-title">Image Input</span>
        <span style={{
          fontFamily: 'var(--font-mono)', fontSize: '10px',
          color: 'var(--accent-cyan)', letterSpacing: '0.08em'
        }}>SENTINEL-2 · EuroSAT</span>
      </div>

      <div style={{ padding: '12px' }}>
        {/* Drop zone */}
        <div {...getRootProps()} style={{
          border: `1px dashed ${isDragActive ? 'var(--accent-blue)' : 'var(--border-bright)'}`,
          borderRadius: '8px',
          padding: preview ? '10px' : '28px 16px',
          textAlign: 'center',
          cursor: 'pointer',
          background: isDragActive ? 'rgba(59,130,246,0.06)' : 'rgba(255,255,255,0.01)',
          transition: 'all 0.2s',
          position: 'relative',
          overflow: 'hidden'
        }}>
          <input {...getInputProps()} />

          {preview ? (
            <div style={{ position: 'relative' }}>
              <img src={preview} alt="preview" style={{
                width: '100%', height: '140px',
                objectFit: 'cover', borderRadius: '6px',
                display: 'block'
              }} />
              <div style={{
                position: 'absolute', inset: 0,
                background: 'linear-gradient(to top, rgba(6,8,16,0.7) 0%, transparent 50%)',
                borderRadius: '6px'
              }} />
              <div style={{
                position: 'absolute', bottom: '8px', left: '10px',
                fontFamily: 'var(--font-mono)', fontSize: '10px',
                color: '#e2e8f0', letterSpacing: '0.05em'
              }}>
                {loading ? 'ANALYSING...' : '✓ LOADED — CLICK TO REPLACE'}
              </div>
            </div>
          ) : (
            <>
              <div style={{ fontSize: '28px', marginBottom: '8px' }}>🛰️</div>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '14px',
                            fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                {isDragActive ? 'Drop image here' : 'Drag & drop satellite image'}
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '10px',
                            color: 'var(--text-muted)', letterSpacing: '0.06em' }}>
                JPG · PNG · TIF ACCEPTED
              </div>
            </>
          )}
        </div>

        {/* Progress bar */}
        {loading && (
          <div style={{ marginTop: '10px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between',
                          marginBottom: '5px' }}>
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '10px',
                             color: 'var(--accent-blue)' }}>
                RUNNING AI PIPELINE
              </span>
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '10px',
                             color: 'var(--text-muted)' }}>
                {progress}%
              </span>
            </div>
            <div style={{ background: 'var(--border)', borderRadius: '2px', height: '3px' }}>
              <div style={{
                width: `${progress}%`, height: '3px',
                background: 'linear-gradient(90deg, var(--accent-blue), var(--accent-cyan))',
                borderRadius: '2px',
                transition: 'width 0.2s',
                boxShadow: '0 0 8px rgba(59,130,246,0.6)'
              }} />
            </div>
          </div>
        )}

        {/* Module status grid — shows while loading */}
        {loading && (
          <div style={{
            display: 'grid', gridTemplateColumns: '1fr 1fr',
            gap: '6px', marginTop: '10px'
          }}>
            {['LULC Classifier','Disaster Detect','NDVI Compute','Health Score'].map((m, i) => (
              <div key={m} style={{
                background: progress > i * 22 ? 'rgba(16,185,129,0.08)' : 'var(--bg-card)',
                border: `1px solid ${progress > i * 22 ? 'rgba(16,185,129,0.3)' : 'var(--border)'}`,
                borderRadius: '6px', padding: '6px 8px',
                transition: 'all 0.4s'
              }}>
                <div style={{
                  fontFamily: 'var(--font-mono)', fontSize: '9px',
                  color: progress > i * 22 ? 'var(--accent-green)' : 'var(--text-muted)',
                  letterSpacing: '0.06em'
                }}>
                  {progress > i * 22 ? '✓ ' : '○ '}{m}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}