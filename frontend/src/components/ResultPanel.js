import React from 'react';
import {
  RadarChart, Radar, PolarGrid,
  PolarAngleAxis, ResponsiveContainer
} from 'recharts';

export default function ResultPanel({ result, filename }) {
  const { lulc, disaster, ndvi, health_score } = result;

  const radarData = [
    { subject: 'Vegetation', value: Math.max(0, ndvi.mean_ndvi * 100) },
    { subject: 'Land',       value: health_score.components.lulc_component * 2.5 },
    { subject: 'NDVI',       value: health_score.components.ndvi_component * 2.5 },
    { subject: 'Safety',     value: health_score.components.disaster_component * 5 },
    { subject: 'Confidence', value: lulc.confidence },
  ];

  return (
    <div className="panel fade-in">
      <div className="panel-header">
        <span className="panel-title">Analysis Results</span>
        <span style={{
          fontFamily: 'var(--font-mono)', fontSize: '10px',
          color: 'var(--text-muted)',
          overflow: 'hidden', textOverflow: 'ellipsis',
          maxWidth: '140px', whiteSpace: 'nowrap'
        }}>
          {filename}
        </span>
      </div>

      <div style={{
        padding: '12px',
        display: 'flex', flexDirection: 'column', gap: '10px'
      }}>

        {/* ── Health Score ── */}
        <div style={{
          background: `linear-gradient(135deg,
            ${health_score.grade_color}14, transparent)`,
          border: `1px solid ${health_score.grade_color}40`,
          borderRadius: '10px', padding: '16px', textAlign: 'center'
        }}>
          <div className="stat-label" style={{ marginBottom: '6px' }}>
            ENVIRONMENTAL HEALTH SCORE
          </div>
          <div style={{
            fontFamily: 'var(--font-display)',
            fontSize: '56px', fontWeight: 700, lineHeight: 1,
            color: health_score.grade_color,
            textShadow: `0 0 30px ${health_score.grade_color}60`
          }}>
            {health_score.total_score}
          </div>
          <div style={{ marginTop: '8px' }}>
            <span style={{
              fontFamily: 'var(--font-display)',
              fontSize: '12px', fontWeight: 700,
              background: health_score.grade_color + '20',
              color: health_score.grade_color,
              padding: '3px 14px', borderRadius: '4px',
              letterSpacing: '0.12em', textTransform: 'uppercase',
              border: `1px solid ${health_score.grade_color}40`
            }}>
              GRADE {health_score.grade} — {health_score.grade_label}
            </span>
          </div>

          {/* Score breakdown bars */}
          <div style={{
            marginTop: '14px',
            display: 'flex', flexDirection: 'column', gap: '6px',
            textAlign: 'left'
          }}>
            {[
              { label: 'LULC',
                val: health_score.components.lulc_component,
                max: 40, color: '#3b82f6' },
              { label: 'NDVI',
                val: health_score.components.ndvi_component,
                max: 40, color: '#10b981' },
              { label: 'DSST',
                val: health_score.components.disaster_component,
                max: 20, color: '#8b5cf6' },
            ].map(b => (
              <div key={b.label}
                   style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{
                  fontFamily: 'var(--font-mono)', fontSize: '9px',
                  color: 'var(--text-muted)', width: '32px', textAlign: 'right',
                  letterSpacing: '0.06em'
                }}>
                  {b.label}
                </span>
                <div style={{
                  flex: 1, background: 'rgba(255,255,255,0.06)',
                  borderRadius: '2px', height: '5px'
                }}>
                  <div style={{
                    width: `${(b.val / b.max) * 100}%`,
                    height: '5px', background: b.color,
                    borderRadius: '2px',
                    boxShadow: `0 0 8px ${b.color}80`,
                    transition: 'width 0.8s ease'
                  }} />
                </div>
                <span style={{
                  fontFamily: 'var(--font-mono)', fontSize: '9px',
                  color: 'var(--text-secondary)', width: '32px'
                }}>
                  {b.val.toFixed(1)}/{b.max}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* ── LULC row ── */}
        <ResultRow
          icon="🗺️" label="LAND COVER"
          value={lulc.predicted_class}
          sub={`${lulc.confidence.toFixed(1)}% confidence · ResNet-50`}
          color={lulc.color}
        />

        {/* ── Disaster row ── */}
        <ResultRow
          icon={disaster.is_disaster ? '⚠️' : '✅'}
          label="DISASTER STATUS"
          value={
            disaster.predicted_class.charAt(0).toUpperCase()
            + disaster.predicted_class.slice(1)
          }
          sub={disaster.description}
          color={disaster.color}
          alert={disaster.alert_required}
        />

        {/* ── NDVI row ── */}
        <ResultRow
          icon="🌿" label="VEGETATION HEALTH"
          value={ndvi.health_status}
          sub={`NDVI: ${ndvi.mean_ndvi.toFixed(4)}`}
          color={ndvi.health_color}
        />

        {/* ── Radar chart ── */}
        <div style={{ height: '165px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData}>
              <PolarGrid stroke="#1f2937" />
              <PolarAngleAxis
                dataKey="subject"
                tick={{
                  fill: '#4b5563', fontSize: 10,
                  fontFamily: 'Source Code Pro, monospace'
                }}
              />
              <Radar
                dataKey="value"
                stroke="#06b6d4"
                fill="#06b6d4"
                fillOpacity={0.12}
                strokeWidth={1.5}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* ── Recommendation ── */}
        <div style={{
          background: 'var(--bg-card)', borderRadius: '8px',
          padding: '10px 12px', fontSize: '11px',
          color: 'var(--text-secondary)', lineHeight: '1.65',
          borderLeft: '3px solid var(--accent-blue)'
        }}>
          {health_score.recommendation}
        </div>

        {/* ── Hint about report buttons ── */}
        <div style={{
          background: 'rgba(59,130,246,0.06)',
          border: '1px solid rgba(59,130,246,0.2)',
          borderRadius: '8px', padding: '8px 12px',
          fontFamily: 'var(--font-mono)', fontSize: '10px',
          color: 'var(--accent-blue)', letterSpacing: '0.05em',
          textAlign: 'center'
        }}>
          📄 PDF REPORT &amp; 📡 SEND TO DEFENSE buttons are in the bar above ↑
        </div>
      </div>
    </div>
  );
}

function ResultRow({ icon, label, value, sub, color, alert }) {
  return (
    <div style={{
      background: alert
        ? 'rgba(239,68,68,0.06)'
        : 'var(--bg-card)',
      border: `1px solid ${alert
        ? 'rgba(239,68,68,0.3)'
        : 'var(--border)'}`,
      borderRadius: '8px', padding: '10px 12px',
      display: 'flex', alignItems: 'center', gap: '10px',
      transition: 'border-color 0.2s'
    }}>
      <span style={{ fontSize: '20px', flexShrink: 0 }}>{icon}</span>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div className="stat-label" style={{ marginBottom: '2px' }}>
          {label}
        </div>
        <div style={{
          fontFamily: 'var(--font-display)',
          fontSize: '15px', fontWeight: 600,
          color: color || 'var(--text-primary)',
          letterSpacing: '0.03em'
        }}>
          {value}
        </div>
        <div style={{
          fontFamily: 'var(--font-mono)', fontSize: '10px',
          color: 'var(--text-muted)', marginTop: '1px',
          letterSpacing: '0.04em'
        }}>
          {sub}
        </div>
      </div>
      {alert && (
        <div style={{
          fontFamily: 'var(--font-mono)', fontSize: '10px',
          fontWeight: 700, letterSpacing: '0.1em',
          background: 'rgba(239,68,68,0.15)',
          color: '#ef4444',
          padding: '4px 10px', borderRadius: '4px',
          border: '1px solid rgba(239,68,68,0.35)',
          animation: 'pulse 1.5s infinite',
          flexShrink: 0
        }}>
          ALERT
        </div>
      )}
    </div>
  );
}