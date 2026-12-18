import { useState } from 'react';
import { SEXES } from '../api/health.js';
import { label } from '../utils/format.js';

// Maruf: create / edit form for a pet profile (F9). Used by PetsPage and PetDetailPage.

export const EMPTY_PET = { name: '', species: 'Dog', breed: '', sex: 'UNKNOWN', birthDate: '', weightKg: '', color: '', careNotes: '' };

/** Form values -> request body (empty strings become null). */
export function petBody(values) {
  return {
    name: values.name.trim(),
    species: values.species.trim(),
    breed: values.breed || null,
    sex: values.sex || null,
    birthDate: values.birthDate || null,
    weightKg: values.weightKg === '' ? null : Number(values.weightKg),
    color: values.color || null,
    careNotes: values.careNotes || null,
  };
}

/** A PetResponse -> form values. */
export function petValues(pet) {
  return {
    name: pet.name,
    species: pet.species,
    breed: pet.breed ?? '',
    sex: pet.sex ?? 'UNKNOWN',
    birthDate: pet.birthDate ?? '',
    weightKg: pet.weightKg ?? '',
    color: pet.color ?? '',
    careNotes: pet.careNotes ?? '',
  };
}

export default function PetForm({ initial = EMPTY_PET, submitLabel = 'Save', onSubmit, onCancel }) {
  const [values, setValues] = useState(initial);
  const [photo, setPhoto] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const set = (name, value) => setValues((v) => ({ ...v, [name]: value }));
  const today = new Date().toISOString().slice(0, 10);

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await onSubmit(values, photo);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <div className="form-grid">
        <label>Name<input value={values.name} onChange={(e) => set('name', e.target.value)} required /></label>
        <label>
          Species
          <input list="species-list" value={values.species} onChange={(e) => set('species', e.target.value)} required minLength={2} />
          <datalist id="species-list">
            {['Dog', 'Cat', 'Bird', 'Rabbit', 'Fish', 'Hamster', 'Other'].map((s) => <option key={s} value={s} />)}
          </datalist>
        </label>
        <label>Breed<input value={values.breed} onChange={(e) => set('breed', e.target.value)} /></label>
        <label>
          Sex
          <select value={values.sex} onChange={(e) => set('sex', e.target.value)}>
            {SEXES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </select>
        </label>
        <label>Birth date<input type="date" max={today} value={values.birthDate} onChange={(e) => set('birthDate', e.target.value)} /></label>
        <label>Weight (kg)<input type="number" min="0.01" step="0.01" value={values.weightKg} onChange={(e) => set('weightKg', e.target.value)} /></label>
        <label>Colour<input value={values.color} onChange={(e) => set('color', e.target.value)} placeholder="e.g. Brown and white" /></label>
        <label>Photo<input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0] || null)} /></label>
      </div>
      <label>Care notes<textarea rows={2} value={values.careNotes} onChange={(e) => set('careNotes', e.target.value)} placeholder="Diet, habits, anything a vet or sitter should know" /></label>
      {error && <p className="error">{error}</p>}
      <div className="row">
        <button className="btn" type="submit" disabled={saving}>{saving ? 'Saving…' : submitLabel}</button>
        {onCancel && <button className="btn btn-ghost" type="button" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}
