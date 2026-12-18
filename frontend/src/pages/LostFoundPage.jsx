import { useEffect, useState } from 'react';
import { fileUrl } from '../api/client.js';
import { communityApi, currentPosition, DEFAULT_CENTER } from '../api/community.js';
import PetMap from '../components/PetMap.jsx';
import { formatDateTime, fromLocalInput, label, statusClass, toLocalInput } from '../utils/format.js';

// Hasan: lost & found pets with photo, map location and automatic matching (F12).
// Posting a report alerts nearby users and the owners of likely matches.

const EMPTY_REPORT = {
  reportType: 'LOST', petName: '', species: 'Dog', breed: '', color: '', description: '', locationText: '', contactPhone: '', seenAt: '',
};

export default function LostFoundPage() {
  const [tab, setTab] = useState('browse');
  const [center, setCenter] = useState(DEFAULT_CENTER);
  const [me, setMe] = useState(null);
  const [filters, setFilters] = useState({ type: '', species: '', radiusKm: 25 });
  const [reports, setReports] = useState([]);
  const [mine, setMine] = useState([]);
  const [matchesFor, setMatchesFor] = useState(null);
  const [matches, setMatches] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    currentPosition().then((pos) => {
      if (pos) {
        setMe(pos);
        setCenter(pos);
      }
    });
    communityApi.myReports().then(setMine).catch(() => {});
  }, []);

  useEffect(() => {
    communityApi
      .lostFound({ ...filters, lat: center.lat, lng: center.lng })
      .then(setReports)
      .catch((err) => setError(err.message));
  }, [filters, center.lat, center.lng]);

  async function showMatches(report) {
    setMatchesFor(report);
    setMatches([]);
    try {
      setMatches(await communityApi.matches(report.id));
    } catch (err) {
      setError(err.message);
    }
  }

  async function resolve(report) {
    if (!window.confirm('Mark this report as resolved? It will be hidden from searches.')) return;
    try {
      const updated = await communityApi.resolveReport(report.id);
      setMine((list) => list.map((r) => (r.id === updated.id ? updated : r)));
      setReports((list) => list.filter((r) => r.id !== updated.id));
    } catch (err) {
      setError(err.message);
    }
  }

  const markers = reports.map((r) => ({
    id: r.id,
    lat: r.latitude,
    lng: r.longitude,
    color: r.reportType === 'LOST' ? '#dc2626' : '#15803d',
    popup: <span><strong>{label(r.reportType)}: {r.petName || r.species}</strong><br />{r.color}<br />{formatDateTime(r.seenAt)}</span>,
  }));

  return (
    <div>
      <div className="page-header"><h1>Lost &amp; found</h1></div>
      <div className="tabs" role="tablist">
        {[['browse', 'Browse'], ['report', 'Report a pet'], ['mine', `My reports (${mine.length})`]].map(([key, text]) => (
          <button key={key} type="button" role="tab" aria-selected={tab === key} className={`tab ${tab === key ? 'active' : ''}`}
            onClick={() => { setTab(key); setMatchesFor(null); }}>{text}</button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}

      {tab === 'browse' && (
        <>
          <div className="card row">
            <select aria-label="Type" value={filters.type} onChange={(e) => setFilters((f) => ({ ...f, type: e.target.value }))}>
              <option value="">Lost and found</option>
              <option value="LOST">Lost only</option>
              <option value="FOUND">Found only</option>
            </select>
            <input aria-label="Species" placeholder="Species" value={filters.species} onChange={(e) => setFilters((f) => ({ ...f, species: e.target.value }))} />
            <select aria-label="Radius" value={filters.radiusKm} onChange={(e) => setFilters((f) => ({ ...f, radiusKm: Number(e.target.value) }))}>
              {[5, 10, 25, 50, 100].map((r) => <option key={r} value={r}>Within {r} km</option>)}
            </select>
            <span className="muted small"><span style={{ color: '#dc2626' }}>●</span> lost <span style={{ color: '#15803d' }}>●</span> found · click the map to search elsewhere</span>
          </div>
          <PetMap center={center} markers={markers} me={me} onPick={setCenter} height={360} />
          <div className="grid-3" style={{ marginTop: 16 }}>
            {reports.length === 0 && <p className="empty">No open reports in this area.</p>}
            {reports.map((r) => <ReportCard key={r.id} report={r} />)}
          </div>
        </>
      )}

      {tab === 'report' && (
        <ReportForm
          start={me || center}
          onCreated={(created) => {
            setMine((list) => [created, ...list]);
            setTab('mine');
            showMatches(created);
          }}
        />
      )}

      {tab === 'mine' && (
        <div className="split-even">
          <div>
            {mine.length === 0 && <p className="empty">You haven't posted any reports.</p>}
            {mine.map((r) => (
              <div key={r.id} className={`card compact ${matchesFor?.id === r.id ? 'selected' : ''}`}>
                <div className="row-between">
                  <span><span className={r.reportType === 'LOST' ? 'tag tag-bad' : 'tag tag-ok'}>{label(r.reportType)}</span> <strong>{r.petName || r.species}</strong></span>
                  <span className={statusClass(r.status)}>{label(r.status)}</span>
                </div>
                <div className="muted small">{r.color} · {formatDateTime(r.seenAt)}</div>
                <div className="row" style={{ marginTop: 6 }}>
                  <button className="btn btn-sm" type="button" onClick={() => showMatches(r)}>Possible matches</button>
                  {r.status === 'OPEN' && <button className="btn btn-ghost btn-sm" type="button" onClick={() => resolve(r)}>Mark resolved</button>}
                </div>
              </div>
            ))}
          </div>
          <div>
            {matchesFor && (
              <>
                <h2>Matches for {matchesFor.petName || matchesFor.species}</h2>
                <p className="muted small">Based on species, colour, breed and distance. Contact the poster to confirm.</p>
                {matches.length === 0 && <p className="empty">No likely matches yet. You'll be notified when one is posted.</p>}
                {matches.map((m) => <ReportCard key={m.id} report={m} score={m.matchScore} />)}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function ReportCard({ report: r, score }) {
  return (
    <div className="card compact">
      <img className="thumb" src={fileUrl(r.photoUrl)} alt={r.petName || r.species} style={{ width: '100%', height: 160, objectFit: 'cover' }} />
      <div className="row-between" style={{ marginTop: 6 }}>
        <span className={r.reportType === 'LOST' ? 'tag tag-bad' : 'tag tag-ok'}>{label(r.reportType)}</span>
        {score != null && <span className="tag tag-info">{score}% match</span>}
        {r.distanceKm != null && <span className="muted small">{r.distanceKm.toFixed(1)} km</span>}
      </div>
      <strong>{r.petName || r.species}</strong>
      <div className="small">{r.species}{r.breed && ` · ${r.breed}`} · {r.color}</div>
      <div className="muted small">{r.locationText && `${r.locationText} · `}{formatDateTime(r.seenAt)}</div>
      {r.description && <p className="small">{r.description}</p>}
      <div className="small">Posted by {r.reporterName}{r.contactPhone && <> · <a href={`tel:${r.contactPhone}`}>{r.contactPhone}</a></>}</div>
    </div>
  );
}

function ReportForm({ start, onCreated }) {
  const [form, setForm] = useState({ ...EMPTY_REPORT, seenAt: toLocalInput() });
  const [point, setPoint] = useState(start);
  const [photo, setPhoto] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      onCreated(await communityApi.createReport({ ...form, seenAt: fromLocalInput(form.seenAt), latitude: point.lat, longitude: point.lng }, photo));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <div className="row">
        <label className="check"><input type="radio" name="type" checked={form.reportType === 'LOST'} onChange={() => set('reportType', 'LOST')} /> I lost a pet</label>
        <label className="check"><input type="radio" name="type" checked={form.reportType === 'FOUND'} onChange={() => set('reportType', 'FOUND')} /> I found a pet</label>
      </div>
      <div className="form-grid">
        {form.reportType === 'LOST' && <label>Pet's name<input value={form.petName} onChange={(e) => set('petName', e.target.value)} /></label>}
        <label>Species<input value={form.species} onChange={(e) => set('species', e.target.value)} required /></label>
        <label>Breed<input value={form.breed} onChange={(e) => set('breed', e.target.value)} /></label>
        <label>Colour<input value={form.color} onChange={(e) => set('color', e.target.value)} required placeholder="e.g. black with white paws" /></label>
        <label>{form.reportType === 'LOST' ? 'Last seen' : 'Found at'}<input type="datetime-local" value={form.seenAt} onChange={(e) => set('seenAt', e.target.value)} required /></label>
        <label>Contact phone<input value={form.contactPhone} onChange={(e) => set('contactPhone', e.target.value)} /></label>
        <label>Place description<input value={form.locationText} onChange={(e) => set('locationText', e.target.value)} placeholder="Near Road 27 park" /></label>
        <label>Photo<input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0] || null)} required /></label>
      </div>
      <label>Details<textarea rows={2} value={form.description} onChange={(e) => set('description', e.target.value)} placeholder="Collar, behaviour, marks" /></label>
      <p className="small">Click the map to set where the pet was {form.reportType === 'LOST' ? 'last seen' : 'found'}.</p>
      <PetMap center={point} picked={point} onPick={setPoint} height={300} />
      {error && <p className="error">{error}</p>}
      <button className="btn" type="submit" disabled={busy || !photo} style={{ marginTop: 12 }}>{busy ? 'Posting…' : 'Post report'}</button>
    </form>
  );
}
