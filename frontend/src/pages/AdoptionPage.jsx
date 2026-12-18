import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { communityApi } from '../api/community.js';
import { formatDateTime, label, statusClass } from '../utils/format.js';

// Hasan: browse pets from verified shelters and apply to adopt (F13).
export default function AdoptionPage() {
  const [tab, setTab] = useState('browse');
  const [filters, setFilters] = useState({ species: '', area: '' });
  const [listings, setListings] = useState([]);
  const [applications, setApplications] = useState([]);
  const [applyingTo, setApplyingTo] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.listings(filters).then(setListings).catch((err) => setError(err.message));
  }, [filters]);

  useEffect(() => {
    communityApi.myApplications().then(setApplications).catch(() => {});
  }, []);

  return (
    <div>
      <div className="page-header"><h1>Adopt a pet</h1></div>
      <div className="tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'browse'} className={`tab ${tab === 'browse' ? 'active' : ''}`} onClick={() => setTab('browse')}>Available pets</button>
        <button type="button" role="tab" aria-selected={tab === 'mine'} className={`tab ${tab === 'mine' ? 'active' : ''}`} onClick={() => setTab('mine')}>My applications ({applications.length})</button>
      </div>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}

      {tab === 'browse' && (
        <>
          <div className="card row">
            <input aria-label="Species" placeholder="Species (Dog, Cat…)" value={filters.species} onChange={(e) => setFilters((f) => ({ ...f, species: e.target.value }))} />
            <input aria-label="Area" placeholder="Area" value={filters.area} onChange={(e) => setFilters((f) => ({ ...f, area: e.target.value }))} />
          </div>
          {listings.length === 0 && <p className="empty">No pets available right now.</p>}
          <div className="grid-3">
            {listings.map((l) => (
              <div key={l.id} className="card">
                {l.photoUrl
                  ? <img className="thumb" src={fileUrl(l.photoUrl)} alt={l.petName} style={{ width: '100%', height: 180, objectFit: 'cover' }} />
                  : <div className="placeholder-img" style={{ height: 180 }} aria-hidden="true">{l.species}</div>}
                <h2 style={{ margin: '8px 0 2px' }}>{l.petName}</h2>
                <div className="muted small">{l.species}{l.breed && ` · ${l.breed}`}{l.sex && l.sex !== 'UNKNOWN' && ` · ${label(l.sex)}`}{l.ageText && ` · ${l.ageText}`}</div>
                <div className="small">{l.shelterName} · {l.shelterArea} {l.shelterVerified && <span className="tag tag-ok">Verified shelter</span>}</div>
                {l.description && <p className="small">{l.description}</p>}
                {l.myApplicationStatus ? (
                  <span className={statusClass(l.myApplicationStatus)}>You applied · {label(l.myApplicationStatus)}</span>
                ) : (
                  <button className="btn" type="button" onClick={() => setApplyingTo(applyingTo?.id === l.id ? null : l)}>
                    {applyingTo?.id === l.id ? 'Close' : 'Apply to adopt'}
                  </button>
                )}
                {applyingTo?.id === l.id && (
                  <ApplyForm
                    listing={l}
                    onDone={(app) => {
                      setApplications((list) => [app, ...list]);
                      setListings((list) => list.map((x) => (x.id === l.id ? { ...x, myApplicationStatus: app.status } : x)));
                      setApplyingTo(null);
                      setMessage(`Application sent to ${l.shelterName}. They'll contact you to arrange a meeting.`);
                    }}
                  />
                )}
              </div>
            ))}
          </div>
        </>
      )}

      {tab === 'mine' && (
        applications.length === 0 ? <p className="empty">You haven't applied for any pets.</p> : (
          applications.map((a) => (
            <div key={a.id} className="card compact">
              <div className="row-between">
                <strong>{a.petName} <span className="muted small">· {a.shelterName}</span></strong>
                <span className={statusClass(a.status)}>{label(a.status)}</span>
              </div>
              <div className="muted small">Applied {formatDateTime(a.createdAt)}</div>
              {a.meetingAt && <div className="small">Meeting: <strong>{formatDateTime(a.meetingAt)}</strong></div>}
              {a.shelterNote && <div className="small">Shelter's note: {a.shelterNote}</div>}
              {a.status === 'APPROVED' && <div className="small">Congratulations! {a.petName} is now in <Link to="/pets">your pets</Link>.</div>}
            </div>
          ))
        )
      )}
    </div>
  );
}

function ApplyForm({ listing, onDone }) {
  const [form, setForm] = useState({ phone: '', housingDetails: '', experience: '', otherPets: '' });
  const [error, setError] = useState('');
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      onDone(await communityApi.apply(listing.id, { ...form, experience: form.experience || null, otherPets: form.otherPets || null }));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form onSubmit={submit} style={{ marginTop: 12 }}>
      <label>Phone<input value={form.phone} onChange={(e) => set('phone', e.target.value)} required minLength={5} /></label>
      <label>Your home<textarea rows={2} value={form.housingDetails} onChange={(e) => set('housingDetails', e.target.value)} required minLength={10}
        placeholder="Flat or house, space, who lives with you" /></label>
      <label>Experience with pets<textarea rows={2} value={form.experience} onChange={(e) => set('experience', e.target.value)} /></label>
      <label>Other pets at home<input value={form.otherPets} onChange={(e) => set('otherPets', e.target.value)} /></label>
      {error && <p className="error">{error}</p>}
      <button className="btn" type="submit">Send application</button>
    </form>
  );
}
