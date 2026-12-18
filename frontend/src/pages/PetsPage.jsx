import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { healthApi } from '../api/health.js';
import PetForm, { petBody } from '../components/PetForm.jsx';
import { formatDateTime, label, statusClass } from '../utils/format.js';

// Maruf: my pets plus every care task that is due or overdue (F8, F9).
export default function PetsPage() {
  const [pets, setPets] = useState([]);
  const [due, setDue] = useState([]);
  const [adding, setAdding] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([healthApi.pets(), healthApi.dueTasks()])
      .then(([petList, tasks]) => {
        setPets(petList);
        setDue(tasks);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function create(values, photo) {
    const pet = await healthApi.createPet(petBody(values));
    const saved = photo ? await healthApi.uploadPetPhoto(pet.id, photo) : pet;
    setPets((list) => [...list, saved]);
    setAdding(false);
  }

  async function complete(task) {
    try {
      const updated = await healthApi.completeTask(task.id);
      setDue((list) => (updated.state === 'OVERDUE' || updated.state === 'DUE_TODAY'
        ? list.map((t) => (t.id === updated.id ? updated : t))
        : list.filter((t) => t.id !== updated.id)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>My pets</h1>
        <button className="btn" type="button" onClick={() => setAdding((v) => !v)}>{adding ? 'Close' : 'Add a pet'}</button>
      </div>
      {error && <p className="error">{error}</p>}

      {adding && (
        <div className="card">
          <h2>New pet</h2>
          <PetForm submitLabel="Add pet" onSubmit={create} />
        </div>
      )}

      {due.length > 0 && (
        <div className="card">
          <h2>Due soon &amp; overdue</h2>
          {due.map((t) => (
            <div key={t.id} className="row-between" style={{ padding: '6px 0', borderBottom: '1px solid var(--border)' }}>
              <span>
                <span className={statusClass(t.state)}>{label(t.state)}</span>{' '}
                <strong>{t.title}</strong> <span className="muted small">· {t.petName} · {formatDateTime(t.dueAt)}</span>
              </span>
              <button className="btn btn-success btn-sm" type="button" onClick={() => complete(t)}>Mark done</button>
            </div>
          ))}
        </div>
      )}

      {loading ? <p>Loading…</p> : pets.length === 0 ? (
        !adding && <p className="empty">No pets yet. Add your first pet to keep its health record and care plan.</p>
      ) : (
        <div className="grid-3">
          {pets.map((p) => (
            <Link key={p.id} to={`/pets/${p.id}`} className="card" style={{ color: 'inherit', textDecoration: 'none' }}>
              {p.photoUrl
                ? <img className="thumb" src={fileUrl(p.photoUrl)} alt={p.name} style={{ width: '100%', height: 160, objectFit: 'cover' }} />
                : <div className="placeholder-img" style={{ height: 160 }} aria-hidden="true">{p.species}</div>}
              <h2 style={{ margin: '8px 0 2px' }}>{p.name}</h2>
              <div className="muted small">{p.species}{p.breed && ` · ${p.breed}`}{p.ageText && ` · ${p.ageText}`}</div>
              {p.allergies.length > 0 && <div className="small" style={{ marginTop: 4 }}><span className="tag tag-bad">Allergies</span> {p.allergies.join(', ')}</div>}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
