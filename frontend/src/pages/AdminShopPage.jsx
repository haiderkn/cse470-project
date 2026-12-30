import { useEffect, useState } from 'react';
import { shopApi, TICKET_STATUSES } from '../api/shop.js';
import { formatDateTime, label, statusClass } from '../utils/format.js';

// Nazmus: admin tools for the marketplace. Shop verification (F19), support
// tickets (F18), policy pages and the helpline (F18).
const TABS = ['Shops', 'Tickets', 'Policies', 'Helpline'];

export default function AdminShopPage() {
  const [tab, setTab] = useState(TABS[0]);
  return (
    <div>
      <div className="page-header"><h1>Marketplace admin</h1></div>
      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={`tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      {tab === 'Shops' && <Shops />}
      {tab === 'Tickets' && <Tickets />}
      {tab === 'Policies' && <Policies />}
      {tab === 'Helpline' && <Helpline />}
    </div>
  );
}

function Shops() {
  const [shops, setShops] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.allShops().then(setShops).catch((err) => setError(err.message));
  }, []);

  async function decide(s, status) {
    const note = status === 'REJECTED' ? window.prompt('Reason for rejecting (shown to the shop owner):') : null;
    if (status === 'REJECTED' && note === null) return;
    try {
      const saved = await shopApi.verifyShop(s.id, status, note);
      setShops((list) => list.map((x) => (x.id === saved.id ? saved : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      {error && <p className="error">{error}</p>}
      {shops.length === 0 ? <p className="empty">No shops registered.</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th scope="col">Shop</th><th scope="col">Trade licence</th><th scope="col">Address</th><th scope="col">Phone</th><th scope="col">Status</th><th scope="col"></th></tr></thead>
            <tbody>
              {shops.map((s) => (
                <tr key={s.id}>
                  <td>{s.name}<div className="muted small">{formatDateTime(s.createdAt)}</div></td>
                  <td>{s.tradeLicenseNo}</td>
                  <td>{s.address}, {s.area}</td>
                  <td>{s.phone}</td>
                  <td><span className={statusClass(s.verificationStatus)}>{label(s.verificationStatus)}</span>{s.reviewNote && <div className="muted small">{s.reviewNote}</div>}</td>
                  <td className="row">
                    {s.verificationStatus !== 'VERIFIED' && <button className="btn btn-success btn-sm" type="button" onClick={() => decide(s, 'VERIFIED')}>Verify</button>}
                    {s.verificationStatus !== 'REJECTED' && <button className="btn btn-danger btn-sm" type="button" onClick={() => decide(s, 'REJECTED')}>Reject</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Tickets() {
  const [status, setStatus] = useState('OPEN');
  const [tickets, setTickets] = useState([]);
  const [replies, setReplies] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.allTickets(status).then(setTickets).catch((err) => setError(err.message));
  }, [status]);

  async function update(t, next) {
    setError('');
    try {
      const saved = await shopApi.setTicketStatus(t.id, next, replies[t.id] || null);
      setTickets((list) => (status && saved.status !== status ? list.filter((x) => x.id !== saved.id) : list.map((x) => (x.id === saved.id ? saved : x))));
      setReplies((r) => ({ ...r, [t.id]: '' }));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="">All tickets</option>
        {TICKET_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
      </select>
      {error && <p className="error">{error}</p>}
      {tickets.length === 0 && <p className="empty">No tickets.</p>}
      {tickets.map((t) => (
        <div key={t.id} className="card compact">
          <div className="row-between">
            <strong>#{t.id} {t.subject}</strong>
            <span className={statusClass(t.status)}>{label(t.status)}</span>
          </div>
          <div className="muted small">{t.userName} ({t.userEmail}) · {label(t.category)}{t.reference && ` · ${t.reference}`} · {formatDateTime(t.createdAt)}</div>
          <p className="small" style={{ whiteSpace: 'pre-wrap' }}>{t.description}</p>
          {t.adminReply && <p className="notice small">Last reply: {t.adminReply}</p>}
          <textarea rows={2} aria-label="Reply" placeholder="Reply to the customer (optional)" value={replies[t.id] || ''}
            onChange={(e) => setReplies((r) => ({ ...r, [t.id]: e.target.value }))} />
          <div className="row">
            {t.status === 'OPEN' && <button className="btn btn-sm" type="button" onClick={() => update(t, 'IN_PROGRESS')}>Start working</button>}
            {t.status !== 'RESOLVED' && <button className="btn btn-success btn-sm" type="button" onClick={() => update(t, 'RESOLVED')}>Resolve</button>}
            {t.status === 'RESOLVED' && <button className="btn btn-ghost btn-sm" type="button" onClick={() => update(t, 'IN_PROGRESS')}>Reopen</button>}
            {replies[t.id] && <button className="btn btn-ghost btn-sm" type="button" onClick={() => update(t, t.status)}>Send reply only</button>}
          </div>
        </div>
      ))}
    </div>
  );
}

const EMPTY_POLICY = { slug: '', title: '', content: '' };

function Policies() {
  const [policies, setPolicies] = useState([]);
  const [form, setForm] = useState(EMPTY_POLICY);
  const [editing, setEditing] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.policies().then(setPolicies).catch((err) => setError(err.message));
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      const saved = await shopApi.savePolicy(form.slug, { title: form.title, content: form.content });
      setPolicies((list) => (list.some((p) => p.slug === saved.slug) ? list.map((p) => (p.slug === saved.slug ? saved : p)) : [...list, saved]));
      setForm(EMPTY_POLICY);
      setEditing(false);
      setMessage(`Published /policies/${saved.slug}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(p) {
    if (!window.confirm(`Delete "${p.title}"?`)) return;
    try {
      await shopApi.deletePolicy(p.slug);
      setPolicies((list) => list.filter((x) => x.slug !== p.slug));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split-wide">
      <div>
        {policies.length === 0 && <p className="empty">No policy pages yet.</p>}
        {policies.map((p) => (
          <div key={p.slug} className="card compact row-between">
            <div><strong>{p.title}</strong><div className="muted small">/policies/{p.slug} · updated {formatDateTime(p.updatedAt)}</div></div>
            <div className="row">
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => { setForm({ slug: p.slug, title: p.title, content: p.content }); setEditing(true); }}>Edit</button>
              <button className="btn btn-danger btn-sm" type="button" onClick={() => remove(p)}>Delete</button>
            </div>
          </div>
        ))}
      </div>
      <form className="card" onSubmit={save}>
        <h2 style={{ marginTop: 0 }}>{editing ? 'Edit policy' : 'New policy'}</h2>
        <label>Address (slug)<input value={form.slug} onChange={(e) => set('slug', e.target.value.toLowerCase())} required disabled={editing}
          pattern="[a-z0-9]+(-[a-z0-9]+)*" placeholder="return-policy" /></label>
        <label>Title<input value={form.title} onChange={(e) => set('title', e.target.value)} required minLength={2} /></label>
        <label>Content<textarea rows={10} value={form.content} onChange={(e) => set('content', e.target.value)} required minLength={10} /></label>
        {message && <p className="success" role="status">{message}</p>}
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button className="btn" type="submit">Publish</button>
          {editing && <button className="btn btn-ghost" type="button" onClick={() => { setForm(EMPTY_POLICY); setEditing(false); }}>Cancel</button>}
        </div>
      </form>
    </div>
  );
}

function Helpline() {
  const [form, setForm] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.helpline().then(setForm).catch((err) => setError(err.message));
  }, []);

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      setForm(await shopApi.saveHelpline(form));
      setMessage('Helpline updated. It shows in the footer and on the help pages.');
    } catch (err) {
      setError(err.message);
    }
  }

  if (!form) return error ? <p className="error">{error}</p> : <p>Loading…</p>;
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  return (
    <form className="card" onSubmit={save} style={{ maxWidth: 560 }}>
      <label>Phone<input value={form.phone} onChange={(e) => set('phone', e.target.value)} maxLength={30} /></label>
      <label>Email<input type="email" value={form.email} onChange={(e) => set('email', e.target.value)} maxLength={120} /></label>
      <label>Hours<input value={form.hours} onChange={(e) => set('hours', e.target.value)} maxLength={120} placeholder="Sat–Thu, 9 AM – 9 PM" /></label>
      <label>Emergency note<input value={form.emergencyNote} onChange={(e) => set('emergencyNote', e.target.value)} maxLength={300} /></label>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}
      <button className="btn" type="submit">Save</button>
    </form>
  );
}
