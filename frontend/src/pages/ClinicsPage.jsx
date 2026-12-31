import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { vetApi } from '../api/vet.js';
import { DAYS } from '../utils/format.js';

// Haider: verified clinic directory with search and "open now" filter (F4).
export default function ClinicsPage() {
  const [filters, setFilters] = useState({ q: '', area: '', openNow: false });
  const [clinics, setClinics] = useState([]);
  const [expanded, setExpanded] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    search();
  }, [filters.openNow]); // eslint-disable-line react-hooks/exhaustive-deps

  async function search(e) {
    e?.preventDefault();
    setLoading(true);
    setError('');
    try {
      setClinics(await vetApi.searchClinics(filters));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Clinic directory</h1>
        <Link to="/map">View on map</Link>
      </div>
      <form className="card row" onSubmit={search}>
        <input className="grow" aria-label="Search" value={filters.q} placeholder="Clinic name or service"
          onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value }))} />
        <input aria-label="Area" value={filters.area} placeholder="Area"
          onChange={(e) => setFilters((f) => ({ ...f, area: e.target.value }))} />
        <label className="check">
          <input type="checkbox" checked={filters.openNow} onChange={(e) => setFilters((f) => ({ ...f, openNow: e.target.checked }))} /> Open now
        </label>
        <button className="btn" type="submit">Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {loading ? <p>Loading…</p> : clinics.length === 0 ? <p className="empty">No verified clinics found.</p> : (
        <div className="grid-2">
          {clinics.map((c) => (
            <div key={c.id} className="card">
              <div className="row-between">
                <h2 style={{ margin: 0 }}>{c.name}</h2>
                <span className={c.openNow ? 'tag tag-ok' : 'tag tag-bad'}>{c.openNow ? 'Open now' : 'Closed'}</span>
              </div>
              <div className="muted small">{c.address} · {c.area}</div>
              <div className="row small" style={{ margin: '6px 0' }}>
                <span className="tag tag-ok">Verified</span>
                {c.is24Hours && <span className="tag tag-info">24 hours</span>}
                {c.hasEmergency && <span className="tag tag-warn">Emergency</span>}
              </div>
              {c.services && <p className="small">Services: {c.services}</p>}
              {c.phone && <p className="small">Phone: <a href={`tel:${c.phone}`}>{c.phone}</a></p>}
              <button className="link-btn small" type="button" onClick={() => setExpanded(expanded === c.id ? null : c.id)}>
                {expanded === c.id ? 'Hide details' : 'Hours & details'}
              </button>
              {expanded === c.id && (
                <div className="small" style={{ marginTop: 8 }}>
                  {c.description && <p>{c.description}</p>}
                  {c.is24Hours ? <p>Open 24 hours, every day.</p> : (
                    <table className="table">
                      <tbody>
                        {DAYS.map((day, n) => {
                          const hours = c.openingHours.filter((h) => h.dayOfWeek === n);
                          return (
                            <tr key={day}>
                              <th scope="row">{day}</th>
                              <td>{hours.length ? hours.map((h) => `${h.open}–${h.close}`).join(', ') : 'Closed'}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  )}
                  <Link to={`/providers?q=${encodeURIComponent(c.name)}`}>Vets at this clinic</Link>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
