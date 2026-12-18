import { useEffect, useState } from 'react';
import { healthApi } from '../api/health.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { label } from '../utils/format.js';

// Maruf: owner profile (F9). The saved location is used for nearby lost-pet alerts (F12).
export default function ProfilePage() {
  const { updateUser } = useAuth();
  const [form, setForm] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi
      .myProfile()
      .then((p) => setForm({ ...p, phone: p.phone ?? '', address: p.address ?? '', area: p.area ?? '', latitude: p.latitude ?? '', longitude: p.longitude ?? '' }))
      .catch((err) => setError(err.message));
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  function useMyLocation() {
    if (!navigator.geolocation) {
      setError('Your browser cannot share its location.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => setForm((f) => ({ ...f, latitude: pos.coords.latitude.toFixed(6), longitude: pos.coords.longitude.toFixed(6) })),
      () => setError('Location permission was denied.'),
    );
  }

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      const saved = await healthApi.saveProfile({
        name: form.name,
        phone: form.phone || null,
        address: form.address || null,
        area: form.area || null,
        latitude: form.latitude === '' ? null : Number(form.latitude),
        longitude: form.longitude === '' ? null : Number(form.longitude),
      });
      updateUser({ name: saved.name });
      setMessage('Profile saved.');
    } catch (err) {
      setError(err.message);
    }
  }

  if (!form) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  return (
    <div style={{ maxWidth: 640 }}>
      <div className="page-header"><h1>My profile</h1><span className="tag">{label(form.role)}</span></div>
      <form className="card" onSubmit={save}>
        <label>Name<input value={form.name} onChange={(e) => set('name', e.target.value)} required /></label>
        <label>Email<input value={form.email} disabled /></label>
        <div className="form-grid">
          <label>Phone<input value={form.phone} onChange={(e) => set('phone', e.target.value)} placeholder="01XXXXXXXXX" /></label>
          <label>Area<input value={form.area} onChange={(e) => set('area', e.target.value)} placeholder="e.g. Mirpur" /></label>
        </div>
        <label>Address<input value={form.address} onChange={(e) => set('address', e.target.value)} /></label>
        <fieldset style={{ border: '1px solid var(--border)', borderRadius: 8, padding: 12, margin: '12px 0' }}>
          <legend>Home location</legend>
          <p className="muted small">Used to alert you about lost and found pets near you and to sort nearby vets. Only the distance is used; your exact location isn't shown to others.</p>
          <div className="form-grid">
            <label>Latitude<input type="number" step="any" value={form.latitude} onChange={(e) => set('latitude', e.target.value)} /></label>
            <label>Longitude<input type="number" step="any" value={form.longitude} onChange={(e) => set('longitude', e.target.value)} /></label>
          </div>
          <button className="btn btn-ghost btn-sm" type="button" onClick={useMyLocation}>Use my current location</button>
        </fieldset>
        {message && <p className="success" role="status">{message}</p>}
        {error && <p className="error">{error}</p>}
        <button className="btn" type="submit">Save</button>
      </form>
    </div>
  );
}
