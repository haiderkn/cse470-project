import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { formatDateTime } from '../utils/format.js';

export default function NotificationsPage() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    load();
  }, []);

  async function load() {
    try {
      setItems(await api('/api/notifications'));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function markAll() {
    await api('/api/notifications/read-all', { method: 'POST' });
    setItems(items.map((n) => ({ ...n, isRead: true })));
  }

  async function open(n) {
    if (!n.isRead) {
      await api(`/api/notifications/${n.id}/read`, { method: 'POST' }).catch(() => {});
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Notifications</h1>
        <button className="btn btn-ghost" onClick={markAll} disabled={!items.some((n) => !n.isRead)}>
          Mark all as read
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      {loading ? (
        <p>Loading…</p>
      ) : items.length === 0 ? (
        <p className="empty">Nothing yet. Updates about bookings, orders, reminders and alerts appear here.</p>
      ) : (
        items.map((n) => (
          <div key={n.id} className={`card compact ${n.isRead ? '' : 'selected'}`}>
            <div className="row-between">
              <strong>{n.title}</strong>
              <span className="muted small">{formatDateTime(n.createdAt)}</span>
            </div>
            <p style={{ margin: '4px 0 0' }}>{n.body}</p>
            {n.link && (
              <Link to={n.link} onClick={() => open(n)} className="small">Open</Link>
            )}
          </div>
        ))
      )}
    </div>
  );
}
