import React, { useState } from 'react';
import {
  MapContainer, TileLayer, Circle,
  Marker, Popup, Rectangle
} from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import axios from 'axios';
import toast from 'react-hot-toast';

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl:       require('leaflet/dist/images/marker-icon.png'),
  shadowUrl:     require('leaflet/dist/images/marker-shadow.png'),
});

const hospitalIcon = new L.DivIcon({
  html: '<div style="font-size:20px;line-height:1">🏥</div>',
  className: '', iconSize: [24, 24], iconAnchor: [12, 12]
});
const schoolIcon = new L.DivIcon({
  html: '<div style="font-size:20px;line-height:1">🏫</div>',
  className: '', iconSize: [24, 24], iconAnchor: [12, 12]
});
const campIcon = new L.DivIcon({
  html: '<div style="font-size:20px;line-height:1">⛺</div>',
  className: '', iconSize: [24, 24], iconAnchor: [12, 12]
});

const PRESETS = [
  { label: 'Khartoum, Sudan',    lat: 15.5527, lon: 32.5324 },
  { label: 'Gaza Strip',         lat: 31.3547, lon: 34.3088 },
  { label: 'Kyiv, Ukraine',      lat: 50.4501, lon: 30.5234 },
  { label: 'Aleppo, Syria',      lat: 36.2021, lon: 37.1343 },
];

// Parses coordinates like "48.37", "48.37N", "48.37S" (negative), "31.16W" (negative)
function parseCoordinate(input) {
  if (!input) return NaN;
  const cleaned = input.trim().toUpperCase();
  const match = cleaned.match(/^(-?\d+\.?\d*)\s*([NSEW]?)$/);
  if (!match) return NaN;
  let value = parseFloat(match[1]);
  const direction = match[2];
  if (direction === 'S' || direction === 'W') value = -Math.abs(value);
  return value;
}

export default function ProtectionMap() {
  const [lat,      setLat]      = useState('15.5527');
  const [lon,      setLon]      = useState('32.5324');
  const [radius,   setRadius]   = useState('50');
  const [result,   setResult]   = useState(null);
  const [loading,  setLoading]  = useState(false);

  function applyPreset(p) {
    setLat(String(p.lat));
    setLon(String(p.lon));
  }

  async function runAnalysis() {
    const la = parseCoordinate(lat);
    const lo = parseCoordinate(lon);
    if (isNaN(la) || isNaN(lo)) {
      toast.error('Enter valid coordinates'); return;
    }
    setLoading(true);
    try {
      const res = await axios.get(
        `/api/protection/analyze`,
        { params: { lat: la, lon: lo, radius_km: radius } }
      );
      setResult(res.data);
      if (res.data.civilian_risk?.alert_required) {
        toast.error(`🚨 CRITICAL: ${res.data.civilian_risk.score}/100`);
      } else {
        toast.success(`Done — Risk: ${res.data.civilian_risk?.score}/100`);
      }
    } catch (err) {
      const msg = err.response?.data?.detail || 'Analysis failed';
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }

  const riskColor  = result?.civilian_risk?.color || '#3b82f6';
  const riskScore  = result?.civilian_risk?.score ?? null;
  const riskLevel  = result?.civilian_risk?.level || '';
  const hospitals  = result?.infrastructure?.hospitals  || [];
  const schools    = result?.infrastructure?.schools    || [];
  const camps      = result?.infrastructure?.refugee_camps || [];
  const mapCenter  = [parseFloat(lat) || 15.55, parseFloat(lon) || 32.53];
  const bounds     = result ? [
    [mapCenter[0] - 0.05, mapCenter[1] - 0.05],
    [mapCenter[0] + 0.05, mapCenter[1] + 0.05]
  ] : null;

  const cardStyle = {
    background: '#1a1d27', borderRadius: '10px',
    border: '1px solid #2d3148', padding: '16px'
  };
  const inputStyle = {
    background: '#0f1117', border: '1px solid #2d3148',
    color: '#e2e8f0', borderRadius: '6px',
    padding: '7px 10px', fontSize: '13px', width: '100%'
  };
  const labelStyle = {
    fontSize: '11px', color: '#64748b',
    marginBottom: '4px', display: 'block'
  };

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: '360px 1fr',
      gap: '16px', padding: '16px',
      maxWidth: '1400px', margin: '0 auto'
    }}>

      {/* ── LEFT PANEL ─────────────────────────────────────────────── */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>

        {/* Title card */}
        <div style={cardStyle}>
          <div style={{ fontSize: '15px', fontWeight: 700,
                        color: '#f1f5f9', marginBottom: '6px' }}>
            🛡️ Civilian Protection Mapping
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', lineHeight: 1.6 }}>
            Automatically calculates civilian danger risk by combining
            satellite damage analysis with hospital, school and refugee camp
            proximity. No existing system (UNOSAT, AAAS) does this automatically.
          </div>
        </div>

        {/* Input card */}
        <div style={cardStyle}>
          <div style={{ fontSize: '13px', fontWeight: 600,
                        color: '#94a3b8', marginBottom: '12px',
                        textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Configure Analysis
          </div>

         {result?.satellite_image_base64 && (
  <div style={{ marginTop: '12px' }}>
    <label style={labelStyle}>Real Sentinel-2 Image Fetched</label>
    <img
      src={`data:image/jpeg;base64,${result.satellite_image_base64}`}
      alt="Sentinel-2 satellite"
      style={{
        width: '100%', borderRadius: '8px',
        border: '1px solid #2d3148'
      }}
    />
  </div>
)}

{result?.damage_heatmap_base64 && (
  <div style={{ marginTop: '12px' }}>
    <label style={labelStyle}>
      AI Damage Detection — {result.damage_grid?.tiles_flagged || 0} of{' '}
      {result.damage_grid?.total_tiles || 16} tiles flagged
    </label>
    <img
      src={`data:image/jpeg;base64,${result.damage_heatmap_base64}`}
      alt="Damage heatmap"
      style={{
        width: '100%', borderRadius: '8px',
        border: '1px solid #2d3148'
      }}
    />
    <div style={{
      fontSize: '11px', color: '#64748b', marginTop: '4px'
    }}>
      Red overlay shows ONLY tiles where the trained AI model
      genuinely detected disaster signatures — not generic texture
    </div>
  </div>
)}

          {/* Coordinates */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr',
                        gap: '10px', marginBottom: '12px' }}>
            <div>
              <label style={labelStyle}>Latitude</label>
              <input style={inputStyle} value={lat}
                     onChange={e => setLat(e.target.value)}
                     placeholder="e.g. 15.5527" />
            </div>
            <div>
              <label style={labelStyle}>Longitude</label>
              <input style={inputStyle} value={lon}
                     onChange={e => setLon(e.target.value)}
                     placeholder="e.g. 32.5324" />
            </div>
          </div>

          {/* Radius */}
          <label style={labelStyle}>Search Radius: {radius} km</label>
          <input type="range" min="10" max="100" value={radius}
                 onChange={e => setRadius(e.target.value)}
                 style={{ width: '100%', marginBottom: '12px' }} />

          {/* Conflict zone presets */}
          <label style={labelStyle}>Quick select — Conflict Zone</label>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px',
                        marginBottom: '14px' }}>
            {PRESETS.map(p => (
              <button key={p.label} onClick={() => applyPreset(p)}
                style={{
                  background: '#1e2a3a', color: '#94a3b8',
                  border: '1px solid #2d3148', borderRadius: '6px',
                  padding: '4px 10px', fontSize: '11px', cursor: 'pointer'
                }}>
                  {p.label}
                </button>
            ))}
          </div>

          {/* Run button */}
          <button
            onClick={runAnalysis}
            disabled={loading}
            style={{
              width: '100%', padding: '10px',
              background: loading ? '#374151' : '#3b82f6',
              color: '#fff', border: 'none', borderRadius: '8px',
              fontSize: '14px', fontWeight: 700, cursor: 'pointer'
            }}>
            {loading ? 'Analysing...' : '🛡️ Run Civilian Risk Analysis'}
          </button>

          {/* Download civilian protection report */}
{result && (
  <button
    onClick={async () => {
      toast.loading('Generating UNOSAT-style report...');
      try {
        const res = await axios.post(
          '/api/report/civilian-protection',
          {
          protection_result: result,
            satellite_image_base64: result.damage_heatmap_base64 || result.satellite_image_base64
          },
          { responseType: 'blob' }
        );
        const url  = window.URL.createObjectURL(new Blob([res.data]));
        const link = document.createElement('a');
        link.href  = url;
        link.download = `CivProtection_Report_${Date.now()}.pdf`;
        link.click();
        toast.dismiss();
        toast.success('Report downloaded');
      } catch {
        toast.dismiss();
        toast.error('Report generation failed');
      }
    }}
    style={{
      width: '100%', padding: '10px',
      background: '#065f46',
      color: '#fff', border: '1px solid #10b981',
      borderRadius: '8px', fontSize: '13px',
      fontFamily: 'var(--font-display)',
      fontWeight: 700, cursor: 'pointer',
      letterSpacing: '0.05em', marginTop: '8px'
    }}
  >
    📋 Download UNOSAT-Style Report
  </button>
)}
        </div>

        {/* Risk Score result */}
        {result && (
          <div style={{
            ...cardStyle,
            border: `1px solid ${riskColor}66`
          }}>
            <div style={{ textAlign: 'center', marginBottom: '12px' }}>
              <div style={{
                fontSize: '52px', fontWeight: 800,
                color: riskColor, lineHeight: 1
              }}>
                {riskScore}
              </div>
              <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                Civilian Risk Score / 100
              </div>
              <div style={{
                display: 'inline-block', marginTop: '8px',
                background: riskColor + '22', color: riskColor,
                padding: '3px 16px', borderRadius: '12px',
                fontSize: '13px', fontWeight: 700
              }}>
                {riskLevel}
              </div>
            </div>

            {/* Score breakdown */}
            {result.civilian_risk?.components && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {[
                  { label: 'Land Cover Risk',   value: result.civilian_risk.components.land_cover_component,  max: 50, color: '#ef4444' },
                  { label: 'Proximity Risk',    value: result.civilian_risk.components.proximity_component,   max: 50, color: '#f97316' },
                ].map(c => (
                  <div key={c.label}>
                    <div style={{ display: 'flex', justifyContent: 'space-between',
                                  fontSize: '11px', color: '#64748b', marginBottom: '3px' }}>
                      <span>{c.label}</span>
                      <span>{c.value} / {c.max}</span>
                    </div>
                    <div style={{ background: '#0f1117', borderRadius: '4px', height: '6px' }}>
                      <div style={{
                        width: `${(c.value / c.max) * 100}%`,
                        background: c.color,
                        height: '6px', borderRadius: '4px',
                        transition: 'width 0.5s'
                      }} />
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div style={{
              marginTop: '12px', padding: '10px',
              background: '#141720', borderRadius: '8px',
              fontSize: '12px', color: '#94a3b8', lineHeight: 1.6
            }}>
              💡 {result.civilian_risk?.recommended_action}
            </div>
          </div>
        )}

        {/* Infrastructure count */}
        {result && (
          <div style={cardStyle}>
            <div style={{ fontSize: '13px', fontWeight: 600,
                          color: '#94a3b8', marginBottom: '10px' }}>
              Civilian Infrastructure Found
            </div>
            {[
              { icon: '🏥', label: 'Hospitals & Clinics', count: hospitals.length, color: '#ef4444' },
              { icon: '🏫', label: 'Schools & Universities', count: schools.length, color: '#3b82f6' },
              { icon: '⛺', label: 'Refugee Camps', count: camps.length, color: '#f97316' },
            ].map(item => (
              <div key={item.label} style={{
                display: 'flex', alignItems: 'center',
                gap: '10px', padding: '8px 0',
                borderBottom: '1px solid #1e2233'
              }}>
                <span style={{ fontSize: '18px' }}>{item.icon}</span>
                <span style={{ flex: 1, fontSize: '13px', color: '#e2e8f0' }}>
                  {item.label}
                </span>
                <span style={{
                  background: item.color + '22', color: item.color,
                  padding: '2px 10px', borderRadius: '12px',
                  fontSize: '13px', fontWeight: 700
                }}>
                  {item.count}
                </span>
              </div>
            ))}

            {/* Nearest items */}
            {result.proximity && (
              <div style={{ marginTop: '10px', fontSize: '12px',
                            color: '#64748b', lineHeight: 1.8 }}>
                <div>🏥 Nearest hospital: <span style={{ color: '#e2e8f0' }}>
                  {result.proximity.nearest_hospital?.name}
                  &nbsp;({result.proximity.nearest_hospital?.distance_km} km)
                </span></div>
                <div>🏫 Nearest school: <span style={{ color: '#e2e8f0' }}>
                  {result.proximity.nearest_school?.name}
                  &nbsp;({result.proximity.nearest_school?.distance_km} km)
                </span></div>
                <div>⛺ Nearest camp: <span style={{ color: '#e2e8f0' }}>
                  {result.proximity.nearest_refugee_camp?.name}
                  &nbsp;({result.proximity.nearest_refugee_camp?.distance_km} km)
                </span></div>
              </div>
            )}
          </div>
        )}

        {/* Satellite analysis summary */}
        {result?.satellite_analysis && (
          <div style={cardStyle}>
            <div style={{ fontSize: '13px', fontWeight: 600,
                          color: '#94a3b8', marginBottom: '10px' }}>
              Satellite Analysis
            </div>
            {[
              { label: 'Land Cover',       value: result.satellite_analysis.land_cover },
              { label: 'LULC Confidence',  value: result.satellite_analysis.lulc_confidence?.toFixed(1) + '%' },

            ].map(row => (
              <div key={row.label} style={{
                display: 'flex', justifyContent: 'space-between',
                padding: '5px 0', fontSize: '12px',
                borderBottom: '1px solid #1e2233'
              }}>
                <span style={{ color: '#64748b' }}>{row.label}</span>
                <span style={{ color: '#e2e8f0', fontWeight: 600 }}>{row.value}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ── RIGHT PANEL — MAP ───────────────────────────────────────── */}
      <div style={{
        background: '#1a1d27', borderRadius: '12px',
        border: '1px solid #2d3148', overflow: 'hidden',
        display: 'flex', flexDirection: 'column'
      }}>
        {/* Map header */}
        <div style={{
          padding: '12px 18px', borderBottom: '1px solid #2d3148',
          display: 'flex', alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <span style={{ fontSize: '13px', fontWeight: 600,
                         color: '#94a3b8', textTransform: 'uppercase',
                         letterSpacing: '0.05em' }}>
            Civilian Infrastructure Map
          </span>
          <div style={{ display: 'flex', gap: '14px' }}>
            {[
              { icon: '🏥', label: 'Hospital', color: '#ef4444' },
              { icon: '🏫', label: 'School',   color: '#3b82f6' },
              { icon: '⛺', label: 'Camp',     color: '#f97316' },
            ].map(l => (
              <div key={l.label}
                style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ fontSize: '14px' }}>{l.icon}</span>
                <span style={{ fontSize: '11px', color: '#64748b' }}>{l.label}</span>
              </div>
            ))}
          </div>
        </div>

        {!result && (
          <div style={{
            padding: '10px 18px', background: '#141720',
            borderBottom: '1px solid #2d3148',
            fontSize: '12px', color: '#64748b'
          }}>
            Upload a satellite image, set coordinates, then click
            Run Civilian Risk Analysis to see hospitals, schools and
            refugee camps on the map.
          </div>
        )}

        <MapContainer
          center={mapCenter} zoom={result ? 10 : 5}
          key={`${lat}-${lon}-${result ? 'result' : 'empty'}`}
          style={{ height: 'calc(100vh - 180px)', width: '100%' }}
        >
          {/* Base layer — real satellite imagery, no labels */}
          <TileLayer
            url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
            attribution="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics"
            maxZoom={19}
          />
          {/* Overlay layer — English place names and borders on top */}
          <TileLayer
            url="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}"
            maxZoom={19}
            opacity={0.9}
          />

          {/* Risk zone rectangle */}
          {bounds && result && (
            <Rectangle
              bounds={bounds}
              pathOptions={{
                color: riskColor, fillColor: riskColor,
                fillOpacity: 0.30, weight: 3,
                dashArray: riskLevel === 'CRITICAL' ? '6 3' : null
              }}
            >
              <Popup>
                <div style={{ fontFamily: 'sans-serif', minWidth: '180px' }}>
                  <div style={{ fontWeight: 700, color: riskColor,
                                fontSize: '14px', marginBottom: '4px' }}>
                    {riskLevel} — {riskScore}/100
                  </div>
                  <div style={{ fontSize: '12px', color: '#374151' }}>
                    {result.civilian_risk?.recommended_action}
                  </div>
                </div>
              </Popup>
            </Rectangle>
          )}

          {/* Risk radius circle */}
          {result && (
            <Circle
              center={mapCenter}
              radius={parseFloat(radius) * 1000}
              pathOptions={{
                color: riskColor, fillColor: riskColor,
                fillOpacity: 0.05, weight: 1, dashArray: '4 4'
              }}
            />
          )}

          {/* Hospital markers */}
          {hospitals.map((h, i) => (
            h.lat && h.lon && (
              <Marker key={`h-${i}`}
                      position={[h.lat, h.lon]}
                      icon={hospitalIcon}>
                <Popup>
                  <div style={{ fontFamily: 'sans-serif', fontSize: '12px' }}>
                    <strong>🏥 {h.name}</strong><br />
                    <span style={{ color: '#888' }}>Type: {h.type}</span><br />
                    <span style={{ color: '#888' }}>
                      Lat: {h.lat?.toFixed(4)}, Lon: {h.lon?.toFixed(4)}
                    </span>
                  </div>
                </Popup>
              </Marker>
            )
          ))}

          {/* School markers */}
          {schools.map((s, i) => (
            s.lat && s.lon && (
              <Marker key={`s-${i}`}
                      position={[s.lat, s.lon]}
                      icon={schoolIcon}>
                <Popup>
                  <div style={{ fontFamily: 'sans-serif', fontSize: '12px' }}>
                    <strong>🏫 {s.name}</strong><br />
                    <span style={{ color: '#888' }}>Type: {s.type}</span>
                  </div>
                </Popup>
              </Marker>
            )
          ))}

          {/* Refugee camp markers */}
          {camps.map((c, i) => (
            c.lat && c.lon && (
              <Marker key={`c-${i}`}
                      position={[c.lat, c.lon]}
                      icon={campIcon}>
                <Popup>
                  <div style={{ fontFamily: 'sans-serif', fontSize: '12px' }}>
                    <strong>⛺ {c.name}</strong><br />
                    <span style={{ color: '#888' }}>Refugee Camp</span>
                  </div>
                </Popup>
              </Marker>
            )
          ))}
        </MapContainer>
      </div>
    </div>
  );
}

