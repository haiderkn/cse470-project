import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { shopApi } from '../api/shop.js';
import { formatDate } from '../utils/format.js';

// Nazmus: public policy pages (returns, delivery, privacy…) and the helpline, managed by admins (F18).
export default function PoliciesPage() {
  const { slug } = useParams();
  const [policies, setPolicies] = useState([]);
  const [policy, setPolicy] = useState(null);
  const [helpline, setHelpline] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.policies().then(setPolicies).catch((err) => setError(err.message));
    shopApi.helpline().then(setHelpline).catch(() => {});
  }, []);

  useEffect(() => {
    setPolicy(null);
    setError('');
    if (slug) shopApi.policy(slug).then(setPolicy).catch((err) => setError(err.message));
  }, [slug]);

  return (
    <div className="split">
      <nav className="card compact" aria-label="Policies">
        <h2 style={{ marginTop: 0 }}>Policies</h2>
        {policies.length === 0 && <p className="muted small">No policies published yet.</p>}
        {policies.map((p) => (
          <div key={p.slug} style={{ padding: '4px 0' }}>
            <Link to={`/policies/${p.slug}`} aria-current={p.slug === slug ? 'page' : undefined} style={p.slug === slug ? { fontWeight: 600 } : undefined}>{p.title}</Link>
          </div>
        ))}
        {helpline && (helpline.phone || helpline.email) && (
          <div style={{ marginTop: 16 }} className="small">
            <strong>Helpline</strong>
            {helpline.phone && <div><a href={`tel:${helpline.phone}`}>{helpline.phone}</a></div>}
            {helpline.email && <div><a href={`mailto:${helpline.email}`}>{helpline.email}</a></div>}
            {helpline.hours && <div className="muted">{helpline.hours}</div>}
          </div>
        )}
      </nav>
      <article className="card">
        {error && <p className="error">{error}</p>}
        {!slug && <><h1 style={{ marginTop: 0 }}>Policies &amp; help</h1><p>Choose a policy on the left. For anything else, <Link to="/support">open a support ticket</Link>.</p></>}
        {policy && (
          <>
            <h1 style={{ marginTop: 0 }}>{policy.title}</h1>
            <p className="muted small">Last updated {formatDate(policy.updatedAt)}</p>
            <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{policy.content}</div>
          </>
        )}
      </article>
    </div>
  );
}
