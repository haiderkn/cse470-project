import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { healthApi } from '../api/health.js';

// Maruf: vet writes an e-prescription (F7). It's saved to the pet's record, adds
// medication reminders to the owner's care plan, and can be downloaded as a PDF.

const EMPTY_ITEM = { medication: '', dosage: '', timesPerDay: 2, durationDays: 7, notes: '' };

export default function PrescriptionFormPage() {
  const [params] = useSearchParams();
  const petId = params.get('petId');
  const appointmentId = params.get('appointmentId');
  const [pet, setPet] = useState(null);
  const [diagnosis, setDiagnosis] = useState('');
  const [instructions, setInstructions] = useState('');
  const [items, setItems] = useState([{ ...EMPTY_ITEM }]);
  const [createReminders, setCreateReminders] = useState(true);
  const [saved, setSaved] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (petId) healthApi.pet(petId).then(setPet).catch((err) => setError(err.message));
  }, [petId]);

  const setItem = (index, name, value) => setItems((list) => list.map((it, i) => (i === index ? { ...it, [name]: value } : it)));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      setSaved(await healthApi.createPrescription({
        petId: Number(petId),
        appointmentId: appointmentId ? Number(appointmentId) : null,
        diagnosis,
        instructions: instructions || null,
        createReminders,
        items: items.map((it) => ({
          ...it,
          timesPerDay: Number(it.timesPerDay),
          durationDays: Number(it.durationDays),
          notes: it.notes || null,
        })),
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!petId) return <p className="error">Open this page from a booking or a pet's record so the pet is known.</p>;
  if (!pet) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  if (saved) {
    return (
      <div className="card" style={{ maxWidth: 640 }}>
        <h1>Prescription saved</h1>
        <p>
          It's in {saved.petName}'s health record and the owner has been notified.
          {createReminders && ' Medication reminders were added to their care plan.'}
        </p>
        <div className="row">
          <button className="btn" type="button" onClick={() => healthApi.downloadPrescription(saved.id).catch((err) => setError(err.message))}>Download PDF</button>
          <Link className="btn btn-ghost" to={`/pets/${saved.petId}`}>Open pet record</Link>
          <Link className="btn btn-ghost" to="/provider/schedule">Back to bookings</Link>
        </div>
        {error && <p className="error">{error}</p>}
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 860 }}>
      <div className="page-header"><h1>Prescription for {pet.name}</h1></div>
      <p className="muted">{pet.species}{pet.breed && ` · ${pet.breed}`}{pet.ageText && ` · ${pet.ageText}`}{pet.weightKg && ` · ${pet.weightKg} kg`} · owner {pet.ownerName}</p>
      {pet.allergies.length > 0 && <p className="notice strong">Known allergies: {pet.allergies.join(', ')}</p>}

      <form className="card" onSubmit={submit}>
        <label>Diagnosis<input value={diagnosis} onChange={(e) => setDiagnosis(e.target.value)} required minLength={2} /></label>
        <h2>Medicines</h2>
        {items.map((it, i) => (
          <div key={i} className="card compact">
            <div className="form-grid">
              <label>Medicine<input value={it.medication} onChange={(e) => setItem(i, 'medication', e.target.value)} required /></label>
              <label>Dose<input value={it.dosage} onChange={(e) => setItem(i, 'dosage', e.target.value)} required placeholder="e.g. 1 tablet, 5 ml" /></label>
              <label>
                Times a day
                <select value={it.timesPerDay} onChange={(e) => setItem(i, 'timesPerDay', e.target.value)}>
                  {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              <label>Days<input type="number" min={1} max={365} value={it.durationDays} onChange={(e) => setItem(i, 'durationDays', e.target.value)} required /></label>
            </div>
            <label>Notes<input value={it.notes} onChange={(e) => setItem(i, 'notes', e.target.value)} placeholder="e.g. after food" /></label>
            {items.length > 1 && (
              <button className="link-btn small" type="button" onClick={() => setItems((list) => list.filter((_, n) => n !== i))}>Remove medicine</button>
            )}
          </div>
        ))}
        {items.length < 20 && (
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setItems((list) => [...list, { ...EMPTY_ITEM }])}>Add medicine</button>
        )}
        <label style={{ marginTop: 12 }}>Instructions<textarea rows={3} value={instructions} onChange={(e) => setInstructions(e.target.value)} placeholder="Diet, rest, follow-up visit…" /></label>
        <label className="check">
          <input type="checkbox" checked={createReminders} onChange={(e) => setCreateReminders(e.target.checked)} /> Add medication reminders to the owner's care plan
        </label>
        {error && <p className="error">{error}</p>}
        <button className="btn" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Issue prescription'}</button>
      </form>
    </div>
  );
}
