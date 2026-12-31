import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { labelOf, PROVIDER_TYPES, SERVICE_TYPES, vetApi } from '../api/vet.js';
import { formatPrice } from '../utils/format.js';

const MAX_COMPARE = 3;

// Haider: search vets & groomers, compare up to 3 by rating and price (F1, F4).
export default function ProvidersPage() {
  const [params] = useSearchParams();
  const [filters, setFilters] = useState({ q: params.get('q') || '', type: '', service: '', area: '', sort: 'rating' });
  const [providers, setProviders] = useState([]);
  const [compareIds, setCompareIds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    search();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  async function search(e) {
    e?.preventDefault();
    setLoading(true);
    setError('');
    try {
      setProviders(await vetApi.searchProviders(filters));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const setFilter = (name, value) => setFilters((f) => ({ ...f, [name]: value }));

  function toggleCompare(id) {
    setCompareIds((ids) => {
      if (ids.includes(id)) return ids.filter((x) => x !== id);
      return ids.length >= MAX_COMPARE ? ids : [...ids, id];
    });
  }

  const compared = providers.filter((p) => compareIds.includes(p.id));

  return (
    <div>
      <div className="page-header">
        <h1>Find a vet or groomer</h1>
        <Link to="/appointments">My appointments</Link>
      </div>

      <form className="card" onSubmit={search}>
        <div className="form-grid">
          <label>Search<input value={filters.q} onChange={(e) => setFilter('q', e.target.value)} placeholder="Name, clinic, specialization" /></label>
          <label>Area<input value={filters.area} onChange={(e) => setFilter('area', e.target.value)} placeholder="e.g. Dhanmondi" /></label>
          <label>
            Type
            <select value={filters.type} onChange={(e) => setFilter('type', e.target.value)}>
              <option value="">All</option>
              {PROVIDER_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </label>
          <label>
            Service
            <select value={filters.service} onChange={(e) => setFilter('service', e.target.value)}>
              <option value="">Any</option>
              {SERVICE_TYPES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
            </select>
          </label>
          <label>
            Sort by
            <select value={filters.sort} onChange={(e) => setFilter('sort', e.target.value)}>
              <option value="rating">Highest rated</option>
              <option value="price_asc">Lowest price</option>
              <option value="price_desc">Highest price</option>
            </select>
          </label>
        </div>
        <button className="btn" type="submit">Search</button>
      </form>

      {error && <p className="error">{error}</p>}

      {compared.length >= 2 && (
        <div className="card">
          <div className="row-between">
            <h2>Compare</h2>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setCompareIds([])}>Clear</button>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col"></th>{compared.map((p) => <th key={p.id} scope="col">{p.name}</th>)}</tr></thead>
              <tbody>
                <tr><th scope="row">Type</th>{compared.map((p) => <td key={p.id}>{labelOf(PROVIDER_TYPES, p.type)}</td>)}</tr>
                <tr><th scope="row">Rating</th>{compared.map((p) => <td key={p.id}>{p.rating != null ? `★ ${p.rating.toFixed(1)}` : 'New'} ({p.reviewCount})</td>)}</tr>
                <tr><th scope="row">Price from</th>{compared.map((p) => <td key={p.id}>{p.minPrice != null ? formatPrice(p.minPrice) : '–'}</td>)}</tr>
                <tr><th scope="row">Area</th>{compared.map((p) => <td key={p.id}>{p.area}</td>)}</tr>
                <tr><th scope="row">Clinic</th>{compared.map((p) => <td key={p.id}>{p.clinicName || '–'}</td>)}</tr>
                <tr><th scope="row">Services</th>{compared.map((p) => <td key={p.id}>{p.services.map((s) => labelOf(SERVICE_TYPES, s)).join(', ') || '–'}</td>)}</tr>
                <tr><th scope="row"></th>{compared.map((p) => <td key={p.id}><Link className="btn btn-sm" to={`/providers/${p.id}`}>Book</Link></td>)}</tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {loading ? (
        <p>Loading providers…</p>
      ) : providers.length === 0 ? (
        <p className="empty">No verified providers match your search. Try removing a filter.</p>
      ) : (
        <>
          <p className="muted">{providers.length} found · tick up to {MAX_COMPARE} to compare.</p>
          {providers.map((p) => (
            <div key={p.id} className="card compact row">
              <div className="avatar" aria-hidden="true">{p.name[0]}</div>
              <div className="grow">
                <strong>{p.name}</strong> <span className="tag tag-ok">Verified</span>
                <div className="muted small">
                  {labelOf(PROVIDER_TYPES, p.type)}{p.specialization && ` · ${p.specialization}`}
                  {p.clinicName && ` · ${p.clinicName}`} · {p.area}
                </div>
                <div className="small">
                  {p.rating != null ? `★ ${p.rating.toFixed(1)}` : 'No ratings yet'} ({p.reviewCount} reviews)
                  {p.minPrice != null && ` · from ${formatPrice(p.minPrice)}`}
                </div>
              </div>
              <label className="check small">
                <input
                  type="checkbox"
                  checked={compareIds.includes(p.id)}
                  disabled={!compareIds.includes(p.id) && compareIds.length >= MAX_COMPARE}
                  onChange={() => toggleCompare(p.id)}
                />
                Compare
              </label>
              <Link className="btn" to={`/providers/${p.id}`}>View &amp; book</Link>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
