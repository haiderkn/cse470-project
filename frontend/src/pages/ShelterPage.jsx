import { useEffect, useState } from 'react';
import { fileUrl } from '../api/client.js';
import { communityApi } from '../api/community.js';
import { SEXES } from '../api/health.js';
import { formatDateTime, fromLocalInput, label, statusClass, toLocalInput } from '../utils/format.js';

// Hasan: shelter workspace. Register the shelter, list pets, review applications,
// schedule meetings, approve or reject. Approval transfers the pet to the adopter (F13).
export default function ShelterPage() {
  const [shelter, setShelter] = useState(undefined);
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi
      .myShelter()
      .then(setShelter)
      .catch((err) => (err.status === 404 ? setShelter(null) : setError(err.message)));
  }, []);

  if (shelter === undefined) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  return (
    <div>
      <div className="page-header">
        <h1>{shelter ? shelter.name : 'Register your shelter'}</h1>
        {shelter && <span className={statusClass(shelter.verificationStatus)}>{label(shelter.verificationStatus)}</span>}
      </div>
      {shelter?.verificationStatus === 'PENDING' && <p className="notice">An admin is reviewing your registration. You can list pets once you're verified.</p>}
      {shelter?.verificationStatus === 'REJECTED' && <p className="notice strong">Your registration was rejected. Check your notifications, update the details and save to send it for review again.</p>}
      <div className="split-wide">
        <div>
          {shelter?.verificationStatus === 'VERIFIED' ? <Listings /> : <p className="muted">Listings appear here after verification.</p>}
        </div>
        <ShelterForm shelter={shelter} onSaved={setShelter} />
      </div>
    </div>
  );
}

function ShelterForm({ shelter, onSaved }) {
  const [form, setForm] = useState({
    name: shelter?.name ?? '', registrationNumber: shelter?.registrationNumber ?? '', address: shelter?.address ?? '',
    area: shelter?.area ?? '', phone: shelter?.phone ?? '', description: shelter?.description ?? '',
  });
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      onSaved(await communityApi.saveShelter({ ...form, description: form.description || null }));
      setMessage('Saved.');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card" onSubmit={save}>
      <h2>Shelter details</h2>
      <label>Name<input value={form.name} onChange={(e) => set('name', e.target.value)} required minLength={2} /></label>
      <label>Registration number<input value={form.registrationNumber} onChange={(e) => set('registrationNumber', e.target.value)} required minLength={2} /></label>
      <label>Address<input value={form.address} onChange={(e) => set('address', e.target.value)} required minLength={3} /></label>
      <div className="form-grid">
        <label>Area<input value={form.area} onChange={(e) => set('area', e.target.value)} required minLength={2} /></label>
        <label>Phone<input value={form.phone} onChange={(e) => set('phone', e.target.value)} required minLength={5} /></label>
      </div>
      <label>About<textarea rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} /></label>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}
      <button className="btn" type="submit">{shelter ? 'Save' : 'Submit for verification'}</button>
    </form>
  );
}

const EMPTY_LISTING = { petName: '', species: 'Dog', breed: '', sex: 'UNKNOWN', birthDate: '', color: '', description: '' };

function Listings() {
  const [listings, setListings] = useState([]);
  const [form, setForm] = useState(null);
  const [photo, setPhoto] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.myListings().then(setListings).catch((err) => setError(err.message));
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function create(e) {
    e.preventDefault();
    setError('');
    try {
      let listing = await communityApi.createListing({
        ...form, breed: form.breed || null, birthDate: form.birthDate || null, color: form.color || null, description: form.description || null,
      });
      if (photo) {
        const pet = await communityApi.uploadListingPhoto(listing.petId, photo);
        listing = { ...listing, photoUrl: pet.photoUrl };
      }
      setListings((list) => [listing, ...list]);
      setForm(null);
      setPhoto(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function close(l) {
    if (!window.confirm(`Close the listing for ${l.petName}? It will no longer be shown to adopters.`)) return;
    try {
      const updated = await communityApi.closeListing(l.id);
      setListings((list) => list.map((x) => (x.id === updated.id ? updated : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="row-between">
        <h2>Pets for adoption</h2>
        <button className="btn" type="button" onClick={() => setForm(form ? null : { ...EMPTY_LISTING })}>{form ? 'Close' : 'List a pet'}</button>
      </div>
      {error && <p className="error">{error}</p>}
      {form && (
        <form className="card" onSubmit={create}>
          <div className="form-grid">
            <label>Name<input value={form.petName} onChange={(e) => set('petName', e.target.value)} required /></label>
            <label>Species<input value={form.species} onChange={(e) => set('species', e.target.value)} required minLength={2} /></label>
            <label>Breed<input value={form.breed} onChange={(e) => set('breed', e.target.value)} /></label>
            <label>Sex
              <select value={form.sex} onChange={(e) => set('sex', e.target.value)}>
                {SEXES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
              </select>
            </label>
            <label>Birth date (approx.)<input type="date" max={new Date().toISOString().slice(0, 10)} value={form.birthDate} onChange={(e) => set('birthDate', e.target.value)} /></label>
            <label>Colour<input value={form.color} onChange={(e) => set('color', e.target.value)} /></label>
          </div>
          <label>Photo<input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0] || null)} /></label>
          <label>Description<textarea rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} placeholder="Temperament, vaccinations, needs" /></label>
          <button className="btn" type="submit">Publish listing</button>
        </form>
      )}
      {listings.length === 0 && !form && <p className="empty">No listings yet.</p>}
      {listings.map((l) => (
        <div key={l.id} className="card compact">
          <div className="row">
            {l.photoUrl && <img className="thumb" src={fileUrl(l.photoUrl)} alt={l.petName} style={{ width: 64, height: 64, objectFit: 'cover' }} />}
            <div className="grow">
              <strong>{l.petName}</strong> <span className={statusClass(l.status)}>{label(l.status)}</span>
              <div className="muted small">{l.species}{l.breed && ` · ${l.breed}`} · {l.applicationCount} application{l.applicationCount === 1 ? '' : 's'}</div>
            </div>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setOpenId(openId === l.id ? null : l.id)}>
              {openId === l.id ? 'Hide' : 'Applications'}
            </button>
            {l.status === 'AVAILABLE' && <button className="btn btn-ghost btn-sm" type="button" onClick={() => close(l)}>Close</button>}
          </div>
          {openId === l.id && (
            <Applications listing={l} onApproved={() => setListings((list) => list.map((x) => (x.id === l.id ? { ...x, status: 'ADOPTED' } : x)))} />
          )}
        </div>
      ))}
    </div>
  );
}

function Applications({ listing, onApproved }) {
  const [apps, setApps] = useState([]);
  const [meeting, setMeeting] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.listingApplications(listing.id).then(setApps).catch((err) => setError(err.message));
  }, [listing.id]);

  const replace = (a) => setApps((list) => list.map((x) => (x.id === a.id ? a : x)));

  async function schedule(a) {
    setError('');
    try {
      replace(await communityApi.scheduleMeeting(a.id, fromLocalInput(meeting[a.id]), null));
    } catch (err) {
      setError(err.message);
    }
  }

  async function decide(a, approve) {
    const note = window.prompt(approve ? `Approve ${a.applicantName}? Optional note:` : `Reject ${a.applicantName}? Reason (optional):`, '');
    if (note === null) return;
    setError('');
    try {
      replace(await communityApi.decide(a.id, approve, note || null));
      if (approve) {
        onApproved();
        setApps(await communityApi.listingApplications(listing.id)); // others were auto-rejected
      }
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div style={{ marginTop: 12, borderTop: '1px solid var(--border)', paddingTop: 12 }}>
      {error && <p className="error">{error}</p>}
      {apps.length === 0 && <p className="muted">No applications yet.</p>}
      {apps.map((a) => {
        const open = a.status === 'SUBMITTED' || a.status === 'MEETING_SCHEDULED';
        return (
          <div key={a.id} style={{ marginBottom: 12 }}>
            <div className="row-between">
              <strong>{a.applicantName}</strong>
              <span className={statusClass(a.status)}>{label(a.status)}</span>
            </div>
            <div className="small">{a.applicantEmail} · {a.phone}</div>
            <div className="small">Home: {a.housingDetails}</div>
            {a.experience && <div className="small">Experience: {a.experience}</div>}
            {a.otherPets && <div className="small">Other pets: {a.otherPets}</div>}
            {a.meetingAt && <div className="small">Meeting: {formatDateTime(a.meetingAt)}</div>}
            {open && listing.status === 'AVAILABLE' && (
              <div className="row" style={{ marginTop: 6 }}>
                <input type="datetime-local" aria-label="Meeting time" value={meeting[a.id] ?? (a.meetingAt ? toLocalInput(a.meetingAt) : '')}
                  onChange={(e) => setMeeting((m) => ({ ...m, [a.id]: e.target.value }))} />
                <button className="btn btn-ghost btn-sm" type="button" disabled={!meeting[a.id]} onClick={() => schedule(a)}>
                  {a.meetingAt ? 'Reschedule meeting' : 'Schedule meeting'}
                </button>
                <button className="btn btn-success btn-sm" type="button" onClick={() => decide(a, true)}>Approve</button>
                <button className="btn btn-danger btn-sm" type="button" onClick={() => decide(a, false)}>Reject</button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
