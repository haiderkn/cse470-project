import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { shopApi, TICKET_CATEGORIES } from '../api/shop.js';
import { formatDateTime, label, statusClass } from '../utils/format.js';

// Nazmus: complaints & customer care for users (F18). Tickets move Open → In progress → Resolved.
export default function SupportPage() {
  const [params] = useSearchParams();
  const [tickets, setTickets] = useState([]);
  const [helpline, setHelpline] = useState(null);
  const [form, setForm] = useState({
    category: params.get('category') || 'ORDER', reference: params.get('reference') || '', subject: '', description: '',
  });
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.myTickets().then(setTickets).catch((err) => setError(err.message));
    shopApi.helpline().then(setHelpline).catch(() => {});
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function submit(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      const ticket = await shopApi.createTicket({ ...form, reference: form.reference || null });
      setTickets((list) => [ticket, ...list]);
      setForm({ category: 'ORDER', reference: '', subject: '', description: '' });
      setMessage(`Ticket #${ticket.id} opened. We'll reply here and notify you.`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header"><h1>Help &amp; complaints</h1><Link to="/policies">Policies</Link></div>
      {helpline && (helpline.phone || helpline.email) && (
        <div className="card compact row">
          <strong>Helpline</strong>
          {helpline.phone && <a href={`tel:${helpline.phone}`}>{helpline.phone}</a>}
          {helpline.email && <a href={`mailto:${helpline.email}`}>{helpline.email}</a>}
          {helpline.hours && <span className="muted">{helpline.hours}</span>}
          {helpline.emergencyNote && <span className="small">{helpline.emergencyNote}</span>}
        </div>
      )}
      <div className="split-wide">
        <div>
          <h2>My tickets</h2>
          {error && <p className="error">{error}</p>}
          {tickets.length === 0 && <p className="empty">No tickets yet.</p>}
          {tickets.map((t) => (
            <div key={t.id} className="card compact">
              <div className="row-between">
                <strong>#{t.id} {t.subject}</strong>
                <span className={statusClass(t.status)}>{label(t.status)}</span>
              </div>
              <div className="muted small">{label(t.category)}{t.reference && ` · ${t.reference}`} · {formatDateTime(t.createdAt)}</div>
              <p className="small" style={{ whiteSpace: 'pre-wrap' }}>{t.description}</p>
              {t.adminReply && (
                <div className="notice small"><strong>Support:</strong> {t.adminReply} <span className="muted">({formatDateTime(t.updatedAt)})</span></div>
              )}
            </div>
          ))}
        </div>
        <form className="card" onSubmit={submit}>
          <h2 style={{ marginTop: 0 }}>Open a ticket</h2>
          <label>
            About
            <select value={form.category} onChange={(e) => set('category', e.target.value)}>
              {TICKET_CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
            </select>
          </label>
          <label>Reference (optional)<input value={form.reference} onChange={(e) => set('reference', e.target.value)} placeholder="e.g. Order #12" /></label>
          <label>Subject<input value={form.subject} onChange={(e) => set('subject', e.target.value)} required minLength={4} /></label>
          <label>What happened?<textarea rows={5} value={form.description} onChange={(e) => set('description', e.target.value)} required minLength={10} /></label>
          {message && <p className="success" role="status">{message}</p>}
          <button className="btn" type="submit">Submit</button>
        </form>
      </div>
    </div>
  );
}
