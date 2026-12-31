import { useEffect, useState } from 'react';
import { vetApi } from '../api/vet.js';
import { formatTime } from '../utils/format.js';

// Haider: a week of time slots for one provider and package (F1).
// Booked slots come back with available=false and can't be picked; the server
// checks again when booking, so two people can never get the same slot.

function startOfDay(date) {
  const d = new Date(date);
  d.setHours(0, 0, 0, 0);
  return d;
}

function addDays(date, days) {
  const d = new Date(date);
  d.setDate(d.getDate() + days);
  return d;
}

function dateKey(date) {
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

const dayName = new Intl.DateTimeFormat(undefined, { weekday: 'short', day: 'numeric', month: 'short' });

const styles = {
  week: { display: 'grid', gridTemplateColumns: 'repeat(7, minmax(88px, 1fr))', gap: 8, overflowX: 'auto' },
  day: { display: 'flex', flexDirection: 'column', gap: 6, minWidth: 0 },
  dayName: { fontSize: '0.8rem', fontWeight: 700, textAlign: 'center', paddingBottom: 4, borderBottom: '1px solid var(--border)' },
  slot: { minHeight: 36, border: '1px solid var(--border)', borderRadius: 6, background: '#fff', font: 'inherit', fontSize: '0.85rem', cursor: 'pointer' },
  taken: { background: 'var(--bg)', color: 'var(--muted)', textDecoration: 'line-through', cursor: 'not-allowed' },
  chosen: { background: 'var(--primary)', borderColor: 'var(--primary)', color: '#fff', fontWeight: 600 },
};

export default function SlotPicker({ providerId, packageId, selected, onSelect, refreshKey = 0 }) {
  const [weekStart, setWeekStart] = useState(() => startOfDay(new Date()));
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(Boolean(providerId && packageId));
  const [error, setError] = useState('');

  useEffect(() => {
    if (!providerId || !packageId) return undefined;
    let cancelled = false;
    setLoading(true);
    setError('');
    vetApi
      .getSlots(providerId, packageId, dateKey(weekStart), 7)
      .then((data) => !cancelled && setSlots(data))
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [providerId, packageId, weekStart, refreshKey]);

  const days = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));
  const byDay = {};
  for (const slot of slots) (byDay[dateKey(slot.start)] ??= []).push(slot);
  const isThisWeek = dateKey(weekStart) === dateKey(new Date());

  return (
    <div className="stack">
      <div className="row-between">
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setWeekStart(addDays(weekStart, -7))} disabled={isThisWeek}>
          ← Previous week
        </button>
        <strong>{dayName.format(days[0])} – {dayName.format(days[6])}</strong>
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setWeekStart(addDays(weekStart, 7))}>
          Next week →
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      {loading ? (
        <p className="muted">Loading times…</p>
      ) : (
        <div style={styles.week}>
          {days.map((day) => {
            const daySlots = byDay[dateKey(day)] ?? [];
            return (
              <div key={dateKey(day)} style={styles.day}>
                <div style={styles.dayName}>{dayName.format(day)}</div>
                {daySlots.length === 0 && <span className="muted small" style={{ textAlign: 'center' }}>No times</span>}
                {daySlots.map((slot) => {
                  const isSelected = selected === slot.start;
                  return (
                    <button
                      key={slot.start}
                      type="button"
                      style={{ ...styles.slot, ...(slot.available ? {} : styles.taken), ...(isSelected ? styles.chosen : {}) }}
                      disabled={!slot.available}
                      aria-pressed={isSelected}
                      title={slot.available ? 'Available' : 'Already booked'}
                      onClick={() => onSelect(slot.start)}
                    >
                      {formatTime(slot.start)}
                    </button>
                  );
                })}
              </div>
            );
          })}
        </div>
      )}
      <p className="muted small" style={{ margin: 0 }}>Crossed-out times are already booked.</p>
    </div>
  );
}
