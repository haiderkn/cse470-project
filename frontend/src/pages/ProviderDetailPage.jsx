import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { CHANGE_CUTOFF_HOURS, labelOf, PROVIDER_TYPES, SERVICE_TYPES, vetApi } from '../api/vet.js';
import ReviewsSection from '../components/ReviewsSection.jsx';
import SlotPicker from '../components/SlotPicker.jsx';
import { formatDateTime, formatPrice } from '../utils/format.js';

// Haider: provider profile, packages, free slots and booking (F1, F4, F5).
export default function ProviderDetailPage() {
  const { id } = useParams();
  const [provider, setProvider] = useState(null);
  const [pets, setPets] = useState([]);
  const [packageId, setPackageId] = useState('');
  const [slot, setSlot] = useState('');
  const [petId, setPetId] = useState('');
  const [petName, setPetName] = useState('');
  const [notes, setNotes] = useState('');
  const [refreshKey, setRefreshKey] = useState(0);
  const [booked, setBooked] = useState(null);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    vetApi
      .getProvider(id)
      .then((data) => {
        setProvider(data);
        if (data.packages.length) setPackageId(String(data.packages[0].id));
      })
      .catch((err) => setError(err.message));
    api('/api/pets')
      .then((list) => {
        setPets(list);
        if (list.length) setPetId(String(list[0].id));
      })
      .catch(() => {});
  }, [id]);

  async function book(e) {
    e.preventDefault();
    if (!slot) return;
    setSubmitting(true);
    setError('');
    try {
      setBooked(await vetApi.book({
        providerId: Number(id),
        packageId: Number(packageId),
        start: slot,
        petId: petId ? Number(petId) : null,
        petName: petId ? null : petName,
        notes,
      }));
    } catch (err) {
      if (err.status === 409) {
        setError('Someone just booked that time. Please pick another one.');
        setSlot('');
        setRefreshKey((k) => k + 1);
      } else {
        setError(err.message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (!provider) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  if (booked) {
    return (
      <div className="card">
        <h1>Appointment booked</h1>
        <p>
          {booked.package.name} with <strong>{provider.name}</strong> for {booked.petName} on{' '}
          <strong>{formatDateTime(booked.start)}</strong>.
        </p>
        {booked.isOnline && <p>This is a video consultation. Join it from My appointments when it's time.</p>}
        <p className="muted">You can reschedule or cancel up to {CHANGE_CUTOFF_HOURS} hours before it starts.</p>
        <div className="row">
          <Link className="btn" to="/appointments">See my appointments</Link>
          <Link className="btn btn-ghost" to="/providers">Book another</Link>
        </div>
      </div>
    );
  }

  const selectedPackage = provider.packages.find((p) => String(p.id) === packageId);

  return (
    <div>
      <Link to="/providers">← Back to search</Link>
      <div className="card row" style={{ marginTop: 12 }}>
        <div className="avatar avatar-lg" aria-hidden="true">{provider.name[0]}</div>
        <div className="grow">
          <h1 style={{ marginBottom: 4 }}>{provider.name}</h1>
          <div className="muted">
            {labelOf(PROVIDER_TYPES, provider.type)}{provider.specialization && ` · ${provider.specialization}`}
            {provider.clinicName && ` · ${provider.clinicName}`} · {provider.area}
          </div>
          <div>{provider.rating != null ? `★ ${provider.rating.toFixed(1)}` : 'No ratings yet'} ({provider.reviewCount} reviews)</div>
          {provider.phone && <div className="small">Phone: <a href={`tel:${provider.phone}`}>{provider.phone}</a></div>}
          {provider.bio && <p className="small">{provider.bio}</p>}
        </div>
        {provider.verified && <span className="tag tag-ok">Verified</span>}
      </div>

      {provider.packages.length === 0 ? (
        <p className="empty">This provider hasn't added any services yet.</p>
      ) : (
        <form className="card" onSubmit={book}>
          <h2>1. Choose a service</h2>
          <div className="grid-3" style={{ marginBottom: 16 }}>
            {provider.packages.map((p) => (
              <label key={p.id} className={`card compact check ${String(p.id) === packageId ? 'selected' : ''}`} style={{ alignItems: 'flex-start', margin: 0 }}>
                <input type="radio" name="package" value={p.id} checked={String(p.id) === packageId}
                  onChange={(e) => { setPackageId(e.target.value); setSlot(''); }} />
                <span>
                  <strong>{p.name}</strong><br />
                  <span className="muted small">{labelOf(SERVICE_TYPES, p.serviceType)} · {p.durationMinutes} min</span><br />
                  {formatPrice(p.price)}
                  {p.description && <><br /><span className="muted small">{p.description}</span></>}
                </span>
              </label>
            ))}
          </div>

          <h2>2. Pick a time</h2>
          <SlotPicker providerId={id} packageId={packageId} selected={slot} onSelect={setSlot} refreshKey={refreshKey} />

          <h2 style={{ marginTop: 20 }}>3. Details</h2>
          <div className="form-grid">
            <label>
              Pet
              <select value={petId} onChange={(e) => setPetId(e.target.value)}>
                {pets.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.species})</option>)}
                <option value="">Another pet (type the name)</option>
              </select>
            </label>
            {!petId && (
              <label>Pet name<input value={petName} onChange={(e) => setPetName(e.target.value)} required /></label>
            )}
          </div>
          <label>Notes for the provider (optional)<textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={2} /></label>
          <p className="notice">You can reschedule or cancel until {CHANGE_CUTOFF_HOURS} hours before the appointment.</p>
          {error && <p className="error">{error}</p>}
          <button className="btn" type="submit" disabled={!slot || submitting}>
            {submitting ? 'Booking…' : slot ? `Book ${formatDateTime(slot)} · ${formatPrice(selectedPackage?.price)}` : 'Pick a time to book'}
          </button>
        </form>
      )}

      <ReviewsSection targetType="PROVIDER" targetId={id} />
    </div>
  );
}
