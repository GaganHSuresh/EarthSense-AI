import React, { useState } from 'react';
import {
  MapContainer, TileLayer, Rectangle,
  Marker, Popup, useMap
} from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl:       require('leaflet/dist/images/marker-icon.png'),
  shadowUrl:     require('leaflet/dist/images/marker-shadow.png'),
});

// Flies map to given position
function FlyTo({ pos }) {
  const map = useMap();
  if (pos) map.flyTo(pos, 10, { duration: 1.5 });
  return null;
}

// Quick-select conflict zones
const PRESETS = [
  { label: 'Khartoum, Sudan',     lat: 15.5527,  lon: 32.5324 },
  { label: 'Gaza Strip',          lat: 31.3547,  lon: 34.3088 },
  { label: 'Kyiv, Ukraine',       lat: 50.4501,  lon: 30.5234 },
  { label: 'Aleppo, Syria',       lat: 36.2021,  lon: 37.1343 },
  { label: 'Kabul, Afghanistan',  lat: 34.5553,  lon: 69.2075 },
];

export default function MapView({ result }) {
  const [lat, setLat]   = useState('');
  const [lon, setLon]   = useState('');
  const [pos, setPos]   = useState(null);

  const lulcColor  = result?.lulc?.color || '#3b82f6';
  const lulcClass  = result?.lulc?.predicted_class || '';
  const isDisaster = result?.disaster?.is_disaster || false;
  const health     = result?.health_score?.total_score ?? null;
  const gradeColor = result?.health_score?.grade_color || '#3b82f6';

  const bounds = pos ? [
    [pos[0] - 0.05, pos[1] - 0.05],
    [pos[0] + 0.05, pos[1] + 0.05]
  ] : null;

  function applyCoords() {
    const la = parseFloat(lat);
    const lo = parseFloat(lon);
    if (isNaN(la) || isNaN(lo)) return;
    setPos([la, lo]);
  }

  function applyPreset(p) {
    setLat(String(p.lat));
    setLon(String(p.lon));
    setPos([p.lat, p.lon]);
  }

  const inputStyle = {
    background: '#0f1117', border: '1px solid #2d3148',
    color: '#e2e8f0', borderRadius: '6px',
    padding: '6px 10px', fontSize: '13px', width: '120px'
  };

  return (
    <div style={{
      background: '#1a1d27', borderRadius: '12px',
      border: '1px solid #2d3148', overflow: 'hidden',
      display: 'flex', flexDirection: 'column'
    }}>

      {/* Header */}
      <div style={{
        padding: '12px 18px', borderBottom: '1px solid #2d3148',
        display: 'flex', alignItems: 'center',
        justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px'
      }}>
        <span style={{ fontSize: '13px', fontWeight: 600,
                       color: '#94a3b8', textTransform: 'uppercase',
                       letterSpacing: '0.05em' }}>
          Interactive Map
        </span>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {lulcClass && (
            <span style={{ background: lulcColor + '33', color: lulcColor,
                           padding: '2px 10px', borderRadius: '12px',
                           fontSize: '12px', border: `1px solid ${lulcColor}66` }}>
              🗺️ {lulcClass}
            </span>
          )}
          {isDisaster && (
            <span style={{ background: '#ef444422', color: '#ef4444',
                           padding: '2px 10px', borderRadius: '12px',
                           fontSize: '12px', border: '1px solid #ef444466' }}>
              ⚠️ {result.disaster.predicted_class.toUpperCase()} — ALERT
            </span>
          )}
          {health !== null && (
            <span style={{ background: gradeColor + '22', color: gradeColor,
                           padding: '2px 10px', borderRadius: '12px',
                           fontSize: '12px', border: `1px solid ${gradeColor}66` }}>
              Health: {health}/100
            </span>
          )}
        </div>
      </div>

      {/* Coordinate input bar */}
      <div style={{
        padding: '10px 18px', background: '#141720',
        borderBottom: '1px solid #2d3148',
        display: 'flex', alignItems: 'center',
        gap: '10px', flexWrap: 'wrap'
      }}>
        <span style={{ fontSize: '12px', color: '#64748b', flexShrink: 0 }}>
          📍 Set location:
        </span>
        <input
          style={inputStyle}
          placeholder="Latitude (e.g. 15.55)"
          value={lat}
          onChange={e => setLat(e.target.value)}
        />
        <input
          style={inputStyle}
          placeholder="Longitude (e.g. 32.53)"
          value={lon}
          onChange={e => setLon(e.target.value)}
        />
        <button
          onClick={applyCoords}
          style={{
            background: '#3b82f6', color: '#fff',
            border: 'none', borderRadius: '6px',
            padding: '6px 14px', fontSize: '12px',
            cursor: 'pointer', fontWeight: 600
          }}>
          Place on Map
        </button>

        {/* Quick presets */}
        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
          {PRESETS.map(p => (
            <button
              key={p.label}
              onClick={() => applyPreset(p)}
              style={{
                background: '#1e2a3a', color: '#94a3b8',
                border: '1px solid #2d3148', borderRadius: '6px',
                padding: '4px 10px', fontSize: '11px',
                cursor: 'pointer'
              }}>
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Map */}
      <MapContainer
        center={[20, 30]} zoom={3}
        style={{ height: 'calc(100vh - 260px)', width: '100%' }}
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

        {pos && <FlyTo pos={pos} />}

        {bounds && result && (
          <Rectangle
            bounds={bounds}
            pathOptions={{
              color: lulcColor, fillColor: lulcColor,
              fillOpacity: 0.40, weight: 2,
              dashArray: isDisaster ? '6 4' : null
            }}
          >
            <Popup>
              <div style={{ minWidth: '200px', fontFamily: 'sans-serif' }}>
                <div style={{ fontWeight: 700, color: lulcColor,
                              fontSize: '14px', marginBottom: '6px' }}>
                  {lulcClass}
                </div>
                <div style={{ fontSize: '12px', color: '#374151',
                              lineHeight: '1.9' }}>
                  <b>Confidence:</b> {result.lulc.confidence.toFixed(1)}%<br />
                  <b>NDVI:</b> {result.ndvi.mean_ndvi.toFixed(3)}
                  &nbsp;— {result.ndvi.health_status}<br />
                  <b>Disaster:</b> {isDisaster
                    ? `⚠️ ${result.disaster.predicted_class}`
                    : '✅ None detected'}<br />
                  <b>Health Score:</b> {health}/100
                  &nbsp;(Grade {result.health_score.grade})
                </div>
              </div>
            </Popup>
          </Rectangle>
        )}

        {pos && (
          <Marker position={pos}>
            <Popup>
              <div style={{ fontSize: '12px', fontFamily: 'sans-serif' }}>
                <b>📍 {lat}, {lon}</b>
                {!result && (
                  <><br />
                    <span style={{ color: '#888' }}>
                      Upload an image to see results here
                    </span>
                  </>
                )}
              </div>
            </Popup>
          </Marker>
        )}
      </MapContainer>

      {/* Legend */}
      {result && (
        <div style={{
          padding: '8px 18px', background: '#141720',
          borderTop: '1px solid #2d3148',
          display: 'flex', gap: '14px',
          flexWrap: 'wrap', alignItems: 'center'
        }}>
          <span style={{ fontSize: '11px', color: '#475569', fontWeight: 600 }}>
            LULC:
          </span>
          {[
            { color: '#228B22', label: 'Forest' },
            { color: '#F5C518', label: 'Crop' },
            { color: '#FF6347', label: 'Residential' },
            { color: '#1E90FF', label: 'Water' },
            { color: '#808080', label: 'Highway' },
            { color: '#FF4500', label: 'Industrial' },
            { color: '#90EE90', label: 'Vegetation' },
          ].map(item => (
            <div key={item.label}
              style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <div style={{
                width: '11px', height: '11px',
                background: item.color, borderRadius: '2px'
              }} />
              <span style={{ fontSize: '11px', color: '#64748b' }}>
                {item.label}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}