import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { healthApi, RECORD_TYPES, REPEATS, TASK_TYPES } from '../api/health.js';
import { useAuth } from '../auth/AuthContext.jsx';
import PetForm, { petBody, petValues } from '../components/PetForm.jsx';
import { formatDate, formatDateTime, fromLocalInput, label, statusClass, toLocalInput } from '../utils/format.js';

// Maruf: one pet's profile, health record, care plan, prescriptions and AI screenings (F6-F10).
// Vets who have an appointment with this pet can view it and add records.

const TABS = ['Health record', 'Care plan', 'Prescriptions', 'Screenings', 'Profile'];

export default function PetDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [pet, setPet] = useState(null);
  const [tab, setTab] = useState(TABS[0]);
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi.pet(id).then(setPet).catch((err) => setError(err.message));
  }, [id]);

  async function remove() {
    if (!window.confirm(`Delete ${pet.name} and all of its records? This can't be undone.`)) return;
    try {
      await healthApi.deletePet(pet.id);
      navigate('/pets');
    } catch (err) {
      setError(err.message);
    }
  }

  if (!pet) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  return (
    <div>
      <Link to={pet.isMine ? '/pets' : '/provider/schedule'}>← Back</Link>
      <div className="card row" style={{ marginTop: 12 }}>
        {pet.photoUrl
          ? <img className="avatar avatar-lg" src={fileUrl(pet.photoUrl)} alt={pet.name} style={{ objectFit: 'cover' }} />
          : <div className="avatar avatar-lg" aria-hidden="true">{pet.name[0]}</div>}
        <div className="grow">
          <h1 style={{ margin: 0 }}>{pet.name}</h1>
          <div className="muted">
            {pet.species}{pet.breed && ` · ${pet.breed}`}{pet.sex && pet.sex !== 'UNKNOWN' && ` · ${label(pet.sex)}`}
            {pet.ageText && ` · ${pet.ageText}`}{pet.weightKg && ` · ${pet.weightKg} kg`}
          </div>
          {!pet.isMine && <div className="small">Owner: {pet.ownerName}</div>}
          {pet.allergies.length > 0 && <div className="small"><span className="tag tag-bad">Allergies</span> {pet.allergies.join(', ')}</div>}
        </div>
        {pet.isMine && (
          <div className="row">
            <Link className="btn btn-ghost" to={`/screening?petId=${pet.id}`}>AI symptom check</Link>
            <Link className="btn btn-ghost" to="/providers">Book a vet</Link>
          </div>
        )}
      </div>
      {error && <p className="error">{error}</p>}

      <div className="tabs" role="tablist">
        {TABS.filter((t) => pet.isMine || t !== 'Profile').map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={`tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>

      {tab === 'Health record' && <RecordsTab pet={pet} userId={user.id} />}
      {tab === 'Care plan' && <CarePlanTab pet={pet} />}
      {tab === 'Prescriptions' && <PrescriptionsTab pet={pet} isVet={user.role === 'VET'} />}
      {tab === 'Screenings' && <ScreeningsTab pet={pet} />}
      {tab === 'Profile' && pet.isMine && (
        <div className="card">
          <PetForm
            initial={petValues(pet)}
            submitLabel="Save changes"
            onSubmit={async (values, photo) => {
              let saved = await healthApi.updatePet(pet.id, petBody(values));
              if (photo) saved = await healthApi.uploadPetPhoto(pet.id, photo);
              setPet(saved);
              setTab(TABS[0]);
            }}
          />
          <hr style={{ margin: '20px 0', border: 0, borderTop: '1px solid var(--border)' }} />
          <button className="btn btn-danger" type="button" onClick={remove}>Delete pet</button>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- Records (F10)
function RecordsTab({ pet, userId }) {
  const [records, setRecords] = useState([]);
  const [type, setType] = useState('');
  const [form, setForm] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi.records(pet.id, type).then(setRecords).catch((err) => setError(err.message));
  }, [pet.id, type]);

  async function save(e) {
    e.preventDefault();
    setError('');
    try {
      const saved = await healthApi.createRecord({ ...form, petId: pet.id, details: form.details || null, vetName: form.vetName || null });
      if (!type || type === saved.recordType) setRecords((list) => [saved, ...list]);
      setForm(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(r) {
    if (!window.confirm(`Delete "${r.title}"?`)) return;
    try {
      await healthApi.deleteRecord(r.id);
      setRecords((list) => list.filter((x) => x.id !== r.id));
    } catch (err) {
      setError(err.message);
    }
  }

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  return (
    <div>
      <div className="row-between">
        <select aria-label="Filter by type" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="">All entries</option>
          {RECORD_TYPES.map((t) => <option key={t} value={t}>{label(t)}</option>)}
        </select>
        <button className="btn" type="button" onClick={() => setForm(form ? null : { recordType: 'VACCINATION', title: '', details: '', recordDate: new Date().toISOString().slice(0, 10), vetName: '' })}>
          {form ? 'Close' : 'Add entry'}
        </button>
      </div>
      {error && <p className="error">{error}</p>}

      {form && (
        <form className="card" onSubmit={save}>
          <div className="form-grid">
            <label>
              Type
              <select value={form.recordType} onChange={(e) => set('recordType', e.target.value)}>
                {RECORD_TYPES.filter((t) => t !== 'PRESCRIPTION' && t !== 'SCREENING').map((t) => <option key={t} value={t}>{label(t)}</option>)}
              </select>
            </label>
            <label>Date<input type="date" value={form.recordDate} onChange={(e) => set('recordDate', e.target.value)} required /></label>
            <label>Title<input value={form.title} onChange={(e) => set('title', e.target.value)} required minLength={2}
              placeholder={form.recordType === 'ALLERGY' ? 'e.g. Chicken' : 'e.g. Rabies vaccine'} /></label>
            <label>Vet / clinic<input value={form.vetName} onChange={(e) => set('vetName', e.target.value)} /></label>
          </div>
          <label>Details<textarea rows={3} value={form.details} onChange={(e) => set('details', e.target.value)} /></label>
          <button className="btn" type="submit">Save entry</button>
        </form>
      )}

      {records.length === 0 ? <p className="empty">No entries yet.</p> : (
        <ul className="timeline">
          {records.map((r) => (
            <li key={r.id}>
              <div className="row-between">
                <span><span className="tag">{label(r.recordType)}</span> <strong>{r.title}</strong></span>
                <span className="muted small">{formatDate(r.recordDate)}</span>
              </div>
              {r.vetName && <div className="muted small">By {r.vetName}</div>}
              {r.details && <p className="small" style={{ whiteSpace: 'pre-wrap', margin: '4px 0' }}>{r.details}</p>}
              {r.attachmentUrl && (
                <a href={fileUrl(r.attachmentUrl)} target="_blank" rel="noreferrer">
                  <img className="thumb" src={fileUrl(r.attachmentUrl)} alt="Attachment" style={{ maxWidth: 160 }} />
                </a>
              )}
              {(pet.isMine || r.createdById === userId) && !r.prescriptionId && !r.appointmentId && (
                <button className="link-btn small" type="button" onClick={() => remove(r)}>Delete</button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- Care plan (F8)
const EMPTY_TASK = { taskType: 'VACCINATION', title: '', notes: '', dueAt: '', repeat: 'NONE', repeatUntil: '', remindInApp: true, remindEmail: false };

function CarePlanTab({ pet }) {
  const [tasks, setTasks] = useState([]);
  const [form, setForm] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [showDone, setShowDone] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi.tasks(pet.id, showDone).then(setTasks).catch((err) => setError(err.message));
  }, [pet.id, showDone]);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  const replace = (t) => setTasks((list) => list.map((x) => (x.id === t.id ? t : x)));

  async function save(e) {
    e.preventDefault();
    setError('');
    const body = {
      ...form,
      petId: pet.id,
      notes: form.notes || null,
      dueAt: fromLocalInput(form.dueAt),
      repeatUntil: form.repeat !== 'NONE' && form.repeatUntil ? fromLocalInput(form.repeatUntil) : null,
    };
    try {
      if (editingId) {
        replace(await healthApi.updateTask(editingId, body));
      } else {
        const saved = await healthApi.createTask(body);
        setTasks((list) => [...list, saved].sort((a, b) => new Date(a.dueAt) - new Date(b.dueAt)));
      }
      setForm(null);
      setEditingId(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function complete(t) {
    try {
      replace(await healthApi.completeTask(t.id));
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(t) {
    if (!window.confirm(`Remove "${t.title}" from the care plan?`)) return;
    try {
      await healthApi.deleteTask(t.id);
      setTasks((list) => list.filter((x) => x.id !== t.id));
    } catch (err) {
      setError(err.message);
    }
  }

  const overdue = tasks.filter((t) => t.state === 'OVERDUE').length;

  return (
    <div>
      <div className="row-between">
        <label className="check"><input type="checkbox" checked={showDone} onChange={(e) => setShowDone(e.target.checked)} /> Show finished</label>
        {pet.isMine && (
          <button className="btn" type="button" onClick={() => { setEditingId(null); setForm(form ? null : { ...EMPTY_TASK, dueAt: toLocalInput() }); }}>
            {form ? 'Close' : 'Add task'}
          </button>
        )}
      </div>
      {overdue > 0 && <p className="notice strong">{overdue} task{overdue > 1 ? 's are' : ' is'} overdue.</p>}
      {error && <p className="error">{error}</p>}

      {form && (
        <form className="card" onSubmit={save}>
          <h2>{editingId ? 'Edit task' : 'New task'}</h2>
          <div className="form-grid">
            <label>
              Type
              <select value={form.taskType} onChange={(e) => set('taskType', e.target.value)}>
                {TASK_TYPES.map((t) => <option key={t} value={t}>{label(t)}</option>)}
              </select>
            </label>
            <label>Title<input value={form.title} onChange={(e) => set('title', e.target.value)} required minLength={2} /></label>
            <label>Due<input type="datetime-local" value={form.dueAt} onChange={(e) => set('dueAt', e.target.value)} required /></label>
            <label>
              Repeat
              <select value={form.repeat} onChange={(e) => set('repeat', e.target.value)}>
                {REPEATS.map((r) => <option key={r} value={r}>{r === 'NONE' ? 'Does not repeat' : label(r)}</option>)}
              </select>
            </label>
            {form.repeat !== 'NONE' && (
              <label>Repeat until (optional)<input type="datetime-local" value={form.repeatUntil} onChange={(e) => set('repeatUntil', e.target.value)} /></label>
            )}
          </div>
          <label>Notes<input value={form.notes} onChange={(e) => set('notes', e.target.value)} /></label>
          <label className="check"><input type="checkbox" checked={form.remindInApp} onChange={(e) => set('remindInApp', e.target.checked)} /> Remind me in the app</label>
          <label className="check"><input type="checkbox" checked={form.remindEmail} onChange={(e) => set('remindEmail', e.target.checked)} /> Also send an email</label>
          <button className="btn" type="submit">{editingId ? 'Save changes' : 'Add to care plan'}</button>
        </form>
      )}

      {tasks.length === 0 ? <p className="empty">Nothing in the care plan.</p> : (
        tasks.map((t) => (
          <div key={t.id} className="card compact row-between"
            style={t.state === 'OVERDUE' ? { borderLeft: '4px solid var(--danger)', background: 'var(--bad-soft)' } : undefined}>
            <div>
              <span className={statusClass(t.state)}>{label(t.state)}</span>{' '}
              <strong>{t.title}</strong> <span className="muted small">· {label(t.taskType)}</span>
              <div className="small">
                {t.active ? `Due ${formatDateTime(t.dueAt)}` : `Finished ${formatDateTime(t.lastCompletedAt)}`}
                {t.repeat !== 'NONE' && ` · repeats ${label(t.repeat).toLowerCase()}`}
                {t.repeatUntil && ` until ${formatDate(t.repeatUntil)}`}
              </div>
              {t.notes && <div className="muted small">{t.notes}</div>}
              {t.prescriptionId && <div className="muted small">From a prescription</div>}
            </div>
            {pet.isMine && t.active && (
              <div className="row">
                <button className="btn btn-success btn-sm" type="button" onClick={() => complete(t)}>Mark done</button>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => {
                  setEditingId(t.id);
                  setForm({
                    taskType: t.taskType, title: t.title, notes: t.notes ?? '', dueAt: toLocalInput(t.dueAt), repeat: t.repeat,
                    repeatUntil: t.repeatUntil ? toLocalInput(t.repeatUntil) : '', remindInApp: t.remindInApp, remindEmail: t.remindEmail,
                  });
                }}>Edit</button>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => remove(t)}>Remove</button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}

// ---------------------------------------------------------------- Prescriptions (F7)
function PrescriptionsTab({ pet, isVet }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi.prescriptions(pet.id).then(setItems).catch((err) => setError(err.message));
  }, [pet.id]);

  async function download(p) {
    try {
      await healthApi.downloadPrescription(p.id);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      {isVet && !pet.isMine && (
        <div className="row-between"><span /><Link className="btn" to={`/prescriptions/new?petId=${pet.id}`}>Write prescription</Link></div>
      )}
      {error && <p className="error">{error}</p>}
      {items.length === 0 ? <p className="empty">No prescriptions yet.</p> : items.map((p) => (
        <div key={p.id} className="card">
          <div className="row-between">
            <div>
              <strong>{p.diagnosis}</strong>
              <div className="muted small">Dr. {p.vetName} · {formatDateTime(p.issuedAt)}</div>
            </div>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => download(p)}>Download PDF</button>
          </div>
          <table className="table" style={{ marginTop: 8 }}>
            <thead><tr><th scope="col">Medicine</th><th scope="col">Dose</th><th scope="col">Times a day</th><th scope="col">Days</th><th scope="col">Notes</th></tr></thead>
            <tbody>
              {p.items.map((it, i) => (
                <tr key={i}><td>{it.medication}</td><td>{it.dosage}</td><td>{it.timesPerDay}</td><td>{it.durationDays}</td><td>{it.notes || '–'}</td></tr>
              ))}
            </tbody>
          </table>
          {p.instructions && <p className="small" style={{ whiteSpace: 'pre-wrap' }}>{p.instructions}</p>}
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- Screenings (F6)
function ScreeningsTab({ pet }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    healthApi.screenings(pet.id).then(setItems).catch((err) => setError(err.message));
  }, [pet.id]);

  return (
    <div>
      {pet.isMine && <div className="row-between"><span /><Link className="btn" to={`/screening?petId=${pet.id}`}>New symptom check</Link></div>}
      {error && <p className="error">{error}</p>}
      {items.length === 0 ? <p className="empty">No AI screenings yet.</p> : items.map((s) => (
        <div key={s.id} className="card compact row">
          <img className="thumb" src={fileUrl(s.imageUrl)} alt="Screening upload" style={{ width: 80, height: 80, objectFit: 'cover' }} />
          <div className="grow">
            <div><span className={s.urgency === 'high' ? 'tag tag-bad' : s.urgency === 'medium' ? 'tag tag-warn' : 'tag tag-ok'}>Urgency: {s.urgency}</span>{' '}
              <span className="muted small">{formatDateTime(s.createdAt)}</span></div>
            <div className="small">{s.possibleConditions.map((c) => `${c.name} (${c.likelihood})`).join(', ')}</div>
            <div className="muted small">{s.disclaimer}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
