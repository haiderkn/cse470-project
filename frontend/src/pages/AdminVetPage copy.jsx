import { useEffect, useState } from 'react';
import { labelOf, PROVIDER_TYPES, vetApi } from '../api/vet.js';
import { label, statusClass } from '../utils/format.js';

// Haider: admin verification of clinics and vets/groomers (F4).
export default function AdminVetPage() {
  const [tab, setTab] = useState('providers');
  const [providers, setProviders] = useState([]);
  const [clinics, setClinics] = useState([]);
  const [pendingOnly, setPendingOnly] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.allProviders().then(setProviders).catch((err) => setError(err.message));
    vetApi.allClinics().then(setClinics).catch((err) => setError(err.message));
  }, []);

  async function decide(kind, item, status) {
    const note = status === 'REJECTED' ? window.prompt('Reason for rejecting (sent to the user):') : null;
    if (status === 'REJECTED' && note === null) return;
    setError('');
    try {
      if (kind === 'provider') {
        const saved = await vetApi.verifyProvider(item.id, status, note);
        setProviders((list) => list.map((p) => (p.id === saved.id ? { ...p, ...saved } : p)));
      } else {
        const saved = await vetApi.verifyClinic(item.id, status, note);
        setClinics((list) => list.map((c) => (c.id === saved.id ? saved : c)));
      }
    } catch (err) {
      setError(err.message);
    }
  }

  const filter = (list) => (pendingOnly ? list.filter((x) => x.verificationStatus === 'PENDING') : list);
  const actions = (kind, item) => (
    <div className="row">
      {item.verificationStatus !== 'VERIFIED' && <button className="btn btn-success btn-sm" type="button" onClick={() => decide(kind, item, 'VERIFIED')}>Verify</button>}
      {item.verificationStatus !== 'REJECTED' && <button className="btn btn-danger btn-sm" type="button" onClick={() => decide(kind, item, 'REJECTED')}>Reject</button>}
    </div>
  );

  return (
    <div>
      <div className="page-header">
        <h1>Vet &amp; clinic verification</h1>
        <label className="check"><input type="checkbox" checked={pendingOnly} onChange={(e) => setPendingOnly(e.target.checked)} /> Pending only</label>
      </div>
      <div className="tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'providers'} className={`tab ${tab === 'providers' ? 'active' : ''}`} onClick={() => setTab('providers')}>
          Vets &amp; groomers ({providers.filter((p) => p.verificationStatus === 'PENDING').length} pending)
        </button>
        <button type="button" role="tab" aria-selected={tab === 'clinics'} className={`tab ${tab === 'clinics' ? 'active' : ''}`} onClick={() => setTab('clinics')}>
          Clinics ({clinics.filter((c) => c.verificationStatus === 'PENDING').length} pending)
        </button>
      </div>
      {error && <p className="error">{error}</p>}

      {tab === 'providers' && (
        filter(providers).length === 0 ? <p className="empty">Nothing to review.</p> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col">Name</th><th scope="col">Type</th><th scope="col">Specialization</th><th scope="col">Clinic</th><th scope="col">Area</th><th scope="col">Status</th><th scope="col"></th></tr></thead>
              <tbody>
                {filter(providers).map((p) => (
                  <tr key={p.id}>
                    <td>{p.name}</td>
                    <td>{labelOf(PROVIDER_TYPES, p.type)}</td>
                    <td>{p.specialization || '–'}</td>
                    <td>{p.clinicName || '–'}</td>
                    <td>{p.area}</td>
                    <td><span className={statusClass(p.verificationStatus)}>{label(p.verificationStatus)}</span></td>
                    <td>{actions('provider', p)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}

      {tab === 'clinics' && (
        filter(clinics).length === 0 ? <p className="empty">Nothing to review.</p> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col">Clinic</th><th scope="col">Address</th><th scope="col">Phone</th><th scope="col">Flags</th><th scope="col">Status</th><th scope="col"></th></tr></thead>
              <tbody>
                {filter(clinics).map((c) => (
                  <tr key={c.id}>
                    <td>{c.name}</td>
                    <td>{c.address}, {c.area}</td>
                    <td>{c.phone || '–'}</td>
                    <td>{[c.is24Hours && '24 h', c.hasEmergency && 'Emergency'].filter(Boolean).join(', ') || '–'}</td>
                    <td><span className={statusClass(c.verificationStatus)}>{label(c.verificationStatus)}</span></td>
                    <td>{actions('clinic', c)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
    </div>
  );
}
