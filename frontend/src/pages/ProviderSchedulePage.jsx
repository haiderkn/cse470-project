import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { labelOf, SERVICE_TYPES, vetApi } from '../api/vet.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { DAYS, formatDateTime, formatPrice, label, statusClass } from '../utils/format.js';

// Haider: the vet's / groomer's workspace: bookings, weekly availability,
// service packages, profile and clinic (F1, F2, F4).

const TABS = ['Bookings', 'Availability', 'Packages', 'Profile & clinic'];

export default function ProviderSchedulePage() {
  const [tab, setTab] = useState(TABS[0]);
  const [profile, setProfile] = useState(undefined); // undefined = loading, null = not set up yet
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi
      .myProvider()
      .then(setProfile)
      .catch((err) => {
        if (err.status === 404) {
          setProfile(null);
          setTab('Profile & clinic');
        } else setError(err.message);
      });
  }, []);

  if (profile === undefined) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  return (
    <div>
      <div className="page-header">
        <h1>My practice</h1>
        {profile && <span className={statusClass(profile.verificationStatus)}>{label(profile.verificationStatus)}</span>}
      </div>
      {!profile && <p className="notice strong">Set up your profile first. An admin verifies it before owners can find and book you.</p>}
      {profile && !profile.verified && (
        <p className="notice">Your profile is waiting for admin verification. You can prepare packages and hours meanwhile.</p>
      )}

      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t}
            className={`tab ${tab === t ? 'active' : ''}`} disabled={!profile && t !== 'Profile & clinic'} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === 'Bookings' && <BookingsTab />}
      {tab === 'Availability' && <AvailabilityTab />}
      {tab === 'Packages' && <PackagesTab />}
      {tab === 'Profile & clinic' && <ProfileTab profile={profile} onSaved={setProfile} />}
    </div>
  );
}

// ---------------------------------------------------------------- Bookings
function BookingsTab() {
  const { user } = useAuth();
  const [appointments, setAppointments] = useState([]);
  const [showPast, setShowPast] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.practiceAppointments().then(setAppointments).catch((err) => setError(err.message));
  }, []);

  async function complete(a) {
    setError('');
    try {
      const updated = await vetApi.complete(a.id);
      setAppointments((list) => list.map((x) => (x.id === updated.id ? updated : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  const now = Date.now();
  const visible = appointments.filter((a) =>
    showPast ? a.status !== 'BOOKED' || new Date(a.end).getTime() <= now : a.status === 'BOOKED');

  return (
    <div>
      <div className="row-between">
        <label className="check"><input type="checkbox" checked={showPast} onChange={(e) => setShowPast(e.target.checked)} /> Show past &amp; cancelled</label>
      </div>
      {error && <p className="error">{error}</p>}
      {visible.length === 0 && <p className="empty">No bookings here.</p>}
      {visible.map((a) => {
        const started = new Date(a.start).getTime() <= now;
        return (
          <div key={a.id} className="card compact">
            <div className="row-between">
              <div>
                <strong>{formatDateTime(a.start)}</strong> {a.isOnline && <span className="tag tag-info">Video call</span>}{' '}
                <span className={statusClass(a.status)}>{label(a.status)}</span>
                <div>{a.package.name} · {formatPrice(a.price)}</div>
                <div className="muted small">
                  {a.petName} · owner {a.owner.name}{a.owner.phone && ` (${a.owner.phone})`}
                </div>
                {a.notes && <div className="small">Owner's note: {a.notes}</div>}
                {a.consultationNotes && <div className="small">Your notes: {a.consultationNotes}</div>}
              </div>
              <div className="row">
                {a.status === 'BOOKED' && a.isOnline && <Link className="btn btn-success btn-sm" to={`/consultations/${a.id}`}>Join call</Link>}
                {a.status === 'BOOKED' && (
                  <button className="btn btn-ghost btn-sm" type="button" disabled={!started} title={started ? '' : 'Available once the appointment starts'}
                    onClick={() => complete(a)}>Mark completed</button>
                )}
                {user.role === 'VET' && a.petId && a.status !== 'CANCELLED' && (
                  <Link className="btn btn-ghost btn-sm" to={`/prescriptions/new?appointmentId=${a.id}&petId=${a.petId}`}>Write prescription</Link>
                )}
                {a.petId && <Link className="btn btn-ghost btn-sm" to={`/pets/${a.petId}`}>Health record</Link>}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------- Availability
function AvailabilityTab() {
  const [rules, setRules] = useState([]);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.getAvailability().then(setRules).catch((err) => setError(err.message));
  }, []);

  const update = (index, field, value) =>
    setRules((list) => list.map((r, i) => (i === index ? { ...r, [field]: field === 'dayOfWeek' ? Number(value) : value } : r)));

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      setRules(await vetApi.saveAvailability(rules));
      setMessage('Weekly hours saved.');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card" onSubmit={save}>
      <h2>Weekly hours</h2>
      <p className="muted small">Owners can book any slot inside these hours that isn't already taken. Add several rows for split shifts.</p>
      {rules.length === 0 && <p className="empty">No hours yet, so nobody can book you.</p>}
      {rules.map((r, i) => (
        <div key={i} className="row" style={{ marginBottom: 8 }}>
          <select aria-label="Day" value={r.dayOfWeek} onChange={(e) => update(i, 'dayOfWeek', e.target.value)}>
            {DAYS.map((d, n) => <option key={d} value={n}>{d}</option>)}
          </select>
          <input aria-label="From" type="time" value={r.startTime} onChange={(e) => update(i, 'startTime', e.target.value)} required />
          <span>to</span>
          <input aria-label="To" type="time" value={r.endTime} onChange={(e) => update(i, 'endTime', e.target.value)} required />
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setRules((list) => list.filter((_, n) => n !== i))}>Remove</button>
        </div>
      ))}
      <div className="row">
        <button className="btn btn-ghost" type="button"
          onClick={() => setRules((list) => [...list, { dayOfWeek: 0, startTime: '09:00', endTime: '17:00' }])}>Add hours</button>
        <button className="btn" type="submit">Save</button>
      </div>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}
    </form>
  );
}

// ---------------------------------------------------------------- Packages
const EMPTY_PACKAGE = { name: '', serviceType: 'CHECKUP', durationMinutes: 30, price: 500, description: '' };

function PackagesTab() {
  const [packages, setPackages] = useState([]);
  const [form, setForm] = useState(EMPTY_PACKAGE);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.myProvider().then((p) => setPackages(p.packages)).catch((err) => setError(err.message));
  }, []);

  const setField = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    const body = { ...form, durationMinutes: Number(form.durationMinutes), price: Number(form.price), description: form.description || null };
    try {
      if (editingId) {
        const saved = await vetApi.updatePackage(editingId, body);
        setPackages((list) => list.map((p) => (p.id === saved.id ? saved : p)));
      } else {
        const saved = await vetApi.createPackage(body);
        setPackages((list) => [...list, saved]);
      }
      setForm(EMPTY_PACKAGE);
      setEditingId(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(p) {
    if (!window.confirm(`Remove "${p.name}"? Existing bookings stay.`)) return;
    try {
      await vetApi.deletePackage(p.id);
      setPackages((list) => list.filter((x) => x.id !== p.id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split-wide">
      <div>
        {packages.length === 0 && <p className="empty">No packages yet.</p>}
        {packages.map((p) => (
          <div key={p.id} className="card compact row-between">
            <div>
              <strong>{p.name}</strong>
              <div className="muted small">{labelOf(SERVICE_TYPES, p.serviceType)} · {p.durationMinutes} min · {formatPrice(p.price)}</div>
              {p.description && <div className="small">{p.description}</div>}
            </div>
            <div className="row">
              <button className="btn btn-ghost btn-sm" type="button"
                onClick={() => { setEditingId(p.id); setForm({ ...p, description: p.description || '' }); }}>Edit</button>
              <button className="btn btn-danger btn-sm" type="button" onClick={() => remove(p)}>Remove</button>
            </div>
          </div>
        ))}
      </div>
      <form className="card" onSubmit={save}>
        <h2>{editingId ? 'Edit package' : 'New package'}</h2>
        <label>Name<input value={form.name} onChange={(e) => setField('name', e.target.value)} required minLength={2} /></label>
        <label>
          Service
          <select value={form.serviceType} onChange={(e) => setField('serviceType', e.target.value)}>
            {SERVICE_TYPES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </select>
        </label>
        <div className="form-grid">
          <label>Minutes<input type="number" min={10} max={480} step={5} value={form.durationMinutes} onChange={(e) => setField('durationMinutes', e.target.value)} required /></label>
          <label>Price (৳)<input type="number" min={0} step="any" value={form.price} onChange={(e) => setField('price', e.target.value)} required /></label>
        </div>
        <label>Description<textarea rows={2} value={form.description} onChange={(e) => setField('description', e.target.value)} /></label>
        {form.serviceType === 'ONLINE' && <p className="muted small">Online packages get a "Join call" button for both of you.</p>}
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button className="btn" type="submit">{editingId ? 'Save changes' : 'Add package'}</button>
          {editingId && <button className="btn btn-ghost" type="button" onClick={() => { setEditingId(null); setForm(EMPTY_PACKAGE); }}>Cancel</button>}
        </div>
      </form>
    </div>
  );
}

// ---------------------------------------------------------------- Profile & clinic
const EMPTY_CLINIC = {
  name: '', address: '', area: '', phone: '', latitude: '', longitude: '',
  openingHours: [], is24Hours: false, hasEmergency: false, services: '', description: '',
};

function ProfileTab({ profile, onSaved }) {
  const [form, setForm] = useState({
    clinicId: profile?.clinicId ?? '',
    specialization: profile?.specialization ?? '',
    area: profile?.area ?? '',
    phone: profile?.phone ?? '',
    bio: profile?.bio ?? '',
  });
  const [clinics, setClinics] = useState([]);
  const [verifiedClinics, setVerifiedClinics] = useState([]);
  const [clinicForm, setClinicForm] = useState(null); // null = closed
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.myClinics().then(setClinics).catch(() => {});
    vetApi.searchClinics().then(setVerifiedClinics).catch(() => {});
  }, []);

  const choices = [...clinics, ...verifiedClinics.filter((v) => !clinics.some((c) => c.id === v.id))];
  const setField = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function saveProfile(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      const saved = await vetApi.saveMyProvider({
        clinicId: form.clinicId ? Number(form.clinicId) : null,
        specialization: form.specialization || null,
        area: form.area,
        phone: form.phone || null,
        bio: form.bio || null,
      });
      onSaved(saved);
      setMessage('Profile saved.');
    } catch (err) {
      setError(err.message);
    }
  }

  async function saveClinic(e) {
    e.preventDefault();
    setError('');
    const body = {
      ...clinicForm,
      phone: clinicForm.phone || null,
      services: clinicForm.services || null,
      description: clinicForm.description || null,
      latitude: clinicForm.latitude === '' ? null : Number(clinicForm.latitude),
      longitude: clinicForm.longitude === '' ? null : Number(clinicForm.longitude),
    };
    try {
      const saved = clinicForm.id ? await vetApi.updateClinic(clinicForm.id, body) : await vetApi.createClinic(body);
      setClinics((list) => (clinicForm.id ? list.map((c) => (c.id === saved.id ? saved : c)) : [...list, saved]));
      if (!clinicForm.id) setField('clinicId', String(saved.id));
      setClinicForm(null);
      setMessage(clinicForm.id ? 'Clinic updated.' : 'Clinic registered. An admin will verify it.');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split-even">
      <form className="card" onSubmit={saveProfile}>
        <h2>Profile</h2>
        <label>Area<input value={form.area} onChange={(e) => setField('area', e.target.value)} required minLength={2} placeholder="e.g. Gulshan" /></label>
        <label>Specialization<input value={form.specialization} onChange={(e) => setField('specialization', e.target.value)} placeholder="e.g. Small animals, dermatology" /></label>
        <label>Phone<input value={form.phone} onChange={(e) => setField('phone', e.target.value)} /></label>
        <label>
          Clinic
          <select value={form.clinicId} onChange={(e) => setField('clinicId', e.target.value)}>
            <option value="">Independent / home visits</option>
            {choices.map((c) => <option key={c.id} value={c.id}>{c.name} · {c.area}{c.verificationStatus !== 'VERIFIED' ? ' (pending)' : ''}</option>)}
          </select>
        </label>
        <label>About you<textarea rows={4} value={form.bio} onChange={(e) => setField('bio', e.target.value)} /></label>
        {message && <p className="success" role="status">{message}</p>}
        {error && <p className="error">{error}</p>}
        <button className="btn" type="submit">Save profile</button>
      </form>

      <div>
        <div className="card">
          <div className="row-between">
            <h2>My clinics</h2>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setClinicForm({ ...EMPTY_CLINIC })}>Register clinic</button>
          </div>
          {clinics.length === 0 && <p className="muted">You haven't registered a clinic.</p>}
          {clinics.map((c) => (
            <div key={c.id} className="row-between" style={{ padding: '6px 0' }}>
              <span>{c.name} <span className={statusClass(c.verificationStatus)}>{label(c.verificationStatus)}</span></span>
              <button className="link-btn" type="button"
                onClick={() => setClinicForm({ ...EMPTY_CLINIC, ...c, phone: c.phone ?? '', services: c.services ?? '', description: c.description ?? '', latitude: c.latitude ?? '', longitude: c.longitude ?? '' })}>Edit</button>
            </div>
          ))}
        </div>

        {clinicForm && (
          <form className="card" onSubmit={saveClinic}>
            <h2>{clinicForm.id ? 'Edit clinic' : 'Register clinic'}</h2>
            <ClinicFields value={clinicForm} onChange={setClinicForm} />
            <div className="row">
              <button className="btn" type="submit">Save clinic</button>
              <button className="btn btn-ghost" type="button" onClick={() => setClinicForm(null)}>Cancel</button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

function ClinicFields({ value, onChange }) {
  const set = (name, v) => onChange({ ...value, [name]: v });
  const setHours = (index, field, v) =>
    set('openingHours', value.openingHours.map((h, i) => (i === index ? { ...h, [field]: field === 'dayOfWeek' ? Number(v) : v } : h)));

  function useMyLocation() {
    navigator.geolocation?.getCurrentPosition((pos) =>
      onChange({ ...value, latitude: pos.coords.latitude.toFixed(6), longitude: pos.coords.longitude.toFixed(6) }));
  }

  return (
    <>
      <label>Name<input value={value.name} onChange={(e) => set('name', e.target.value)} required minLength={2} /></label>
      <label>Address<input value={value.address} onChange={(e) => set('address', e.target.value)} required minLength={3} /></label>
      <div className="form-grid">
        <label>Area<input value={value.area} onChange={(e) => set('area', e.target.value)} required minLength={2} /></label>
        <label>Phone<input value={value.phone} onChange={(e) => set('phone', e.target.value)} /></label>
        <label>Latitude<input type="number" step="any" value={value.latitude} onChange={(e) => set('latitude', e.target.value)} /></label>
        <label>Longitude<input type="number" step="any" value={value.longitude} onChange={(e) => set('longitude', e.target.value)} /></label>
      </div>
      <button className="link-btn small" type="button" onClick={useMyLocation}>Use my current location</button>
      <label>Services offered<input value={value.services} onChange={(e) => set('services', e.target.value)} placeholder="Surgery, X-ray, vaccination" /></label>
      <label>Description<textarea rows={2} value={value.description} onChange={(e) => set('description', e.target.value)} /></label>
      <label className="check"><input type="checkbox" checked={value.is24Hours} onChange={(e) => set('is24Hours', e.target.checked)} /> Open 24 hours</label>
      <label className="check"><input type="checkbox" checked={value.hasEmergency} onChange={(e) => set('hasEmergency', e.target.checked)} /> Emergency service</label>
      {!value.is24Hours && (
        <fieldset style={{ border: '1px solid var(--border)', borderRadius: 8, padding: 12, margin: '12px 0' }}>
          <legend>Opening hours</legend>
          {value.openingHours.map((h, i) => (
            <div key={i} className="row" style={{ marginBottom: 6 }}>
              <select aria-label="Day" value={h.dayOfWeek} onChange={(e) => setHours(i, 'dayOfWeek', e.target.value)}>
                {DAYS.map((d, n) => <option key={d} value={n}>{d}</option>)}
              </select>
              <input aria-label="Opens" type="time" value={h.open} onChange={(e) => setHours(i, 'open', e.target.value)} required />
              <input aria-label="Closes" type="time" value={h.close} onChange={(e) => setHours(i, 'close', e.target.value)} required />
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => set('openingHours', value.openingHours.filter((_, n) => n !== i))}>Remove</button>
            </div>
          ))}
          <div className="row">
            <button className="btn btn-ghost btn-sm" type="button"
              onClick={() => set('openingHours', [...value.openingHours, { dayOfWeek: 0, open: '09:00', close: '21:00' }])}>Add day</button>
            <button className="btn btn-ghost btn-sm" type="button"
              onClick={() => set('openingHours', DAYS.map((_, n) => ({ dayOfWeek: n, open: '09:00', close: '21:00' })))}>Every day 9–9</button>
          </div>
        </fieldset>
      )}
    </>
  );
}
