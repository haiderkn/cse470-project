import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { communityApi, currentPosition, DEFAULT_CENTER } from '../api/community.js';
import PetMap from '../components/PetMap.jsx';

// Hasan: nearby vets on a map, with an emergency mode that shows only open
// emergency / 24-hour clinics, nearest first (F11).
export default function VetMapPage() {
  const [params] = useSearchParams();
  const [center, setCenter] = useState(DEFAULT_CENTER);
  const [me, setMe] = useState(null);
  const [radiusKm, setRadiusKm] = useState(10);
  const [openNow, setOpenNow] = useState(false);
  const [emergency, setEmergency] = useState(params.get('emergency') === 'true');
  const [clinics, setClinics] = useState([]);
  const [locating, setLocating] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    currentPosition().then((pos) => {
      if (pos) {
        setMe(pos);
        setCenter(pos);
      }
      setLocating(false);
    });
  }, []);

  useEffect(() => {
    if (locating) return;
    setError('');
    communityApi
      .nearbyClinics({ lat: center.lat, lng: center.lng, radiusKm: emergency ? Math.max(radiusKm, 25) : radiusKm, openNow, emergency })
      .then(setClinics)
      .catch((err) => setError(err.message));
  }, [center.lat, center.lng, radiusKm, openNow, emergency, locating]);

  const markers = clinics.map((c) => ({
    id: c.id,
    lat: c.latitude,
    lng: c.longitude,
    color: c.hasEmergency || c.is24Hours ? '#dc2626' : undefined,
    popup: (
      <div>
        <strong>{c.name}</strong><br />
        {c.address}<br />
        {c.openNow ? 'Open now' : 'Closed'} · {c.todayHours}<br />
        {c.phone && <a href={`tel:${c.phone}`}>{c.phone}</a>}
      </div>
    ),
  }));

  return (
    <div>
      <div className="page-header">
        <h1>{emergency ? 'Emergency vet finder' : 'Vets near you'}</h1>
        <button className={emergency ? 'btn btn-ghost' : 'btn btn-danger'} type="button" onClick={() => setEmergency((v) => !v)}>
          {emergency ? 'Show all clinics' : 'Emergency'}
        </button>
      </div>
      {emergency && (
        <p className="notice strong">Showing only emergency or 24-hour clinics that are open now. Call before you go.</p>
      )}
      {!me && !locating && <p className="muted small">Location unavailable, so the map is centred on Dhaka. Click the map to search around another point.</p>}

      <div className="card row">
        <select aria-label="Search radius" value={radiusKm} onChange={(e) => setRadiusKm(Number(e.target.value))} style={{ width: 'auto' }}>
          {[2, 5, 10, 25, 50].map((r) => <option key={r} value={r}>Within {r} km</option>)}
        </select>
        {!emergency && <label className="check"><input type="checkbox" checked={openNow} onChange={(e) => setOpenNow(e.target.checked)} /> Open now</label>}
        {me && <button className="btn btn-ghost btn-sm" type="button" onClick={() => setCenter(me)}>Back to my location</button>}
      </div>
      {error && <p className="error">{error}</p>}

      <div className="split-even">
        <PetMap center={center} markers={markers} me={me} onPick={setCenter} height={480} />
        <div style={{ maxHeight: 480, overflowY: 'auto' }}>
          {locating ? <p>Finding your location…</p> : clinics.length === 0 ? (
            <p className="empty">No clinics found here. Try a bigger radius.</p>
          ) : clinics.map((c) => (
            <div key={c.id} className="card compact">
              <div className="row-between">
                <strong>{c.name}</strong>
                {c.distanceKm != null && <span className="muted small">{c.distanceKm.toFixed(1)} km</span>}
              </div>
              <div className="muted small">{c.address}, {c.area}</div>
              <div className="row small">
                <span className={c.openNow ? 'tag tag-ok' : 'tag tag-bad'}>{c.openNow ? 'Open' : 'Closed'}</span>
                <span>{c.todayHours}</span>
                {c.hasEmergency && <span className="tag tag-warn">Emergency</span>}
                {c.is24Hours && <span className="tag tag-info">24 h</span>}
              </div>
              <div className="row small" style={{ marginTop: 6 }}>
                {c.phone && <a className="btn btn-sm" href={`tel:${c.phone}`}>Call</a>}
                <a className="btn btn-ghost btn-sm" target="_blank" rel="noreferrer"
                  href={`https://www.openstreetmap.org/directions?to=${c.latitude}%2C${c.longitude}`}>Directions</a>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
