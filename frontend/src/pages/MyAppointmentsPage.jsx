import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CHANGE_CUTOFF_HOURS, labelOf, PROVIDER_TYPES, vetApi } from '../api/vet.js';
import SlotPicker from '../components/SlotPicker.jsx';
import { formatDateTime, formatPrice, label, statusClass } from '../utils/format.js';

// Haider: a pet owner's appointments. Reschedule/cancel (not within 2 h), join calls, chat (F1-F3).
export default function MyAppointmentsPage() {
  const navigate = useNavigate();
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [reschedulingId, setReschedulingId] = useState(null);
  const [newSlot, setNewSlot] = useState('');
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    load();
  }, []);

  async function load() {
    try {
      setAppointments(await vetApi.myAppointments());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const replace = (updated) => setAppointments((list) => list.map((a) => (a.id === updated.id ? updated : a)));

  async function cancel(a) {
    if (!window.confirm(`Cancel your appointment on ${formatDateTime(a.start)}?`)) return;
    setError('');
    try {
      replace(await vetApi.cancel(a.id));
      setMessage('Appointment cancelled.');
    } catch (err) {
      setError(err.message);
    }
  }

  async function confirmReschedule(a) {
    setError('');
    try {
      replace(await vetApi.reschedule(a.id, newSlot));
      setReschedulingId(null);
      setMessage(`Moved to ${formatDateTime(newSlot)}.`);
    } catch (err) {
      if (err.status === 409) {
        setError('That time was just booked by someone else. Please pick another one.');
        setNewSlot('');
        setRefreshKey((k) => k + 1);
      } else {
        setError(err.message);
      }
    }
  }

  async function chat(a) {
    try {
      const thread = await vetApi.openThread(a.provider.id, a.petId);
      navigate(`/chats/${thread.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  const now = Date.now();
  const upcoming = appointments.filter((a) => a.status === 'BOOKED' && new Date(a.end).getTime() > now);
  const past = appointments.filter((a) => !upcoming.includes(a)).reverse();

  return (
    <div>
      <div className="page-header">
        <h1>My appointments</h1>
        <Link className="btn" to="/providers">Book new</Link>
      </div>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}

      {loading ? <p>Loading…</p> : (
        <>
          <h2>Upcoming</h2>
          {upcoming.length === 0 && <p className="empty">No upcoming appointments.</p>}
          {upcoming.map((a) => (
            <div key={a.id} className="card">
              <div className="row-between">
                <div>
                  <strong>{formatDateTime(a.start)}</strong> {a.isOnline && <span className="tag tag-info">Video call</span>}
                  <div>{a.package.name} with {a.provider.name} <span className="muted small">({labelOf(PROVIDER_TYPES, a.provider.type)})</span></div>
                  <div className="muted small">For {a.petName} · {formatPrice(a.price)}</div>
                </div>
                <div className="row">
                  {a.isOnline && <Link className="btn btn-success" to={`/consultations/${a.id}`}>Join call</Link>}
                  {a.petId && <button className="btn btn-ghost" type="button" onClick={() => chat(a)}>Chat</button>}
                  <button className="btn btn-ghost" type="button" disabled={!a.canChange}
                    onClick={() => { setReschedulingId(reschedulingId === a.id ? null : a.id); setNewSlot(''); }}>
                    {reschedulingId === a.id ? 'Close' : 'Reschedule'}
                  </button>
                  <button className="btn btn-danger" type="button" disabled={!a.canChange} onClick={() => cancel(a)}>Cancel</button>
                </div>
              </div>
              {!a.canChange && (
                <p className="notice" style={{ marginTop: 12 }}>
                  Less than {CHANGE_CUTOFF_HOURS} hours to go, so this appointment can no longer be changed or cancelled.
                </p>
              )}
              {reschedulingId === a.id && (
                <div className="stack" style={{ marginTop: 16, paddingTop: 16, borderTop: '1px solid var(--border)' }}>
                  <SlotPicker providerId={a.provider.id} packageId={a.package.id} selected={newSlot} onSelect={setNewSlot} refreshKey={refreshKey} />
                  <div>
                    <button className="btn" type="button" disabled={!newSlot} onClick={() => confirmReschedule(a)}>
                      {newSlot ? `Move to ${formatDateTime(newSlot)}` : 'Pick a new time'}
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}

          <h2>Past &amp; cancelled</h2>
          {past.length === 0 && <p className="muted">Nothing here yet.</p>}
          {past.map((a) => (
            <div key={a.id} className="card compact row-between">
              <div>
                <strong>{formatDateTime(a.start)}</strong>
                <div className="muted small">{a.package.name} with {a.provider.name} · {a.petName}</div>
                {a.consultationNotes && <div className="small">Vet notes: {a.consultationNotes}</div>}
              </div>
              <div className="row">
                <span className={statusClass(a.status)}>{label(a.status)}</span>
                {a.status === 'COMPLETED' && <Link className="btn btn-ghost btn-sm" to={`/providers/${a.provider.id}`}>Review</Link>}
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
