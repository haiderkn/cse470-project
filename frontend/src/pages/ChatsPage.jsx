import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { fileUrl, socketUrl } from '../api/client.js';
import { vetApi } from '../api/vet.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { formatDateTime } from '../utils/format.js';

// Haider: owner <-> vet chat with photo/video sharing, stored with the pet (F3).
// Messages are sent over REST (so they are saved first); a WebSocket pushes new ones live.

export default function ChatsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [threads, setThreads] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    vetApi.threads().then(setThreads).catch((err) => setError(err.message));
  }, [id]);

  const active = threads.find((t) => String(t.id) === id);
  const otherName = (t) => (t.ownerId === user.id ? t.providerName : t.ownerName);

  return (
    <div>
      <div className="page-header"><h1>Messages</h1></div>
      {error && <p className="error">{error}</p>}
      <div className="split">
        <div className="card compact" style={{ padding: 0 }}>
          {threads.length === 0 && (
            <p className="empty" style={{ padding: 16 }}>
              No conversations yet. Open a chat from <Link to="/appointments">My appointments</Link>.
            </p>
          )}
          {threads.map((t) => (
            <button key={t.id} type="button" onClick={() => navigate(`/chats/${t.id}`)}
              className={`link-btn ${String(t.id) === id ? 'selected' : ''}`}
              style={{
                display: 'block', width: '100%', textAlign: 'left', padding: 12, borderBottom: '1px solid var(--border)',
                background: String(t.id) === id ? 'var(--primary-soft)' : 'transparent', color: 'inherit', textDecoration: 'none',
              }}>
              <strong>{otherName(t)}</strong> <span className="muted small">· {t.petName}</span>
              <div className="muted small" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {t.lastMessage || 'No messages yet'}
              </div>
            </button>
          ))}
        </div>
        {active ? (
          <Conversation key={active.id} thread={active} title={`${otherName(active)} · ${active.petName}`} myId={user.id}
            onSent={(text) => setThreads((list) => list.map((t) => (t.id === active.id ? { ...t, lastMessage: text } : t)))} />
        ) : (
          <div className="card empty">{id ? 'Conversation not found.' : 'Pick a conversation.'}</div>
        )}
      </div>
    </div>
  );
}

function Conversation({ thread, title, myId, onSent }) {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState('');
  const [file, setFile] = useState(null);
  const [sending, setSending] = useState(false);
  const [live, setLive] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef(null);
  const fileInput = useRef(null);

  const addMessage = (m) => setMessages((list) => (list.some((x) => x.id === m.id) ? list : [...list, m]));

  useEffect(() => {
    vetApi.messages(thread.id).then(setMessages).catch((err) => setError(err.message));

    let ws;
    let pingTimer;
    let retryTimer;
    let closed = false;
    const connect = () => {
      ws = new WebSocket(socketUrl(`/api/chats/${thread.id}/ws`));
      ws.onopen = () => {
        setLive(true);
        pingTimer = setInterval(() => ws.readyState === WebSocket.OPEN && ws.send('ping'), 25000);
      };
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'message') addMessage(data.message);
      };
      ws.onclose = () => {
        setLive(false);
        clearInterval(pingTimer);
        if (!closed) {
          // Catch up on anything missed, then reconnect.
          retryTimer = setTimeout(() => {
            vetApi.messages(thread.id).then(setMessages).catch(() => {});
            connect();
          }, 3000);
        }
      };
    };
    connect();
    return () => {
      closed = true;
      clearInterval(pingTimer);
      clearTimeout(retryTimer);
      ws?.close();
    };
  }, [thread.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' });
  }, [messages.length]);

  async function send(e) {
    e.preventDefault();
    if (!text.trim() && !file) return;
    setSending(true);
    setError('');
    try {
      const message = file ? await vetApi.sendMedia(thread.id, file, text.trim()) : await vetApi.sendMessage(thread.id, text.trim());
      addMessage(message);
      onSent(message.body || (file ? `[${file.type.startsWith('video') ? 'video' : 'photo'}]` : ''));
      setText('');
      setFile(null);
      if (fileInput.current) fileInput.current.value = '';
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', minHeight: 480 }}>
      <div className="row-between" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
        <strong>{title}</strong>
        <span className="row small">
          <Link to={`/pets/${thread.petId}`}>Pet record</Link>
          <span className={live ? 'tag tag-ok' : 'tag'}>{live ? 'Live' : 'Offline'}</span>
        </span>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', maxHeight: 520, padding: '12px 0' }} aria-live="polite">
        {messages.length === 0 && <p className="muted">Say hello. Photos and videos you share are kept with the pet's record.</p>}
        {messages.map((m) => {
          const mine = m.senderId === myId;
          return (
            <div key={m.id} style={{ display: 'flex', justifyContent: mine ? 'flex-end' : 'flex-start', marginBottom: 8 }}>
              <div style={{
                maxWidth: '75%', padding: '8px 12px', borderRadius: 12,
                background: mine ? 'var(--primary)' : 'var(--primary-soft)', color: mine ? '#fff' : 'inherit',
              }}>
                {m.mediaUrl && m.mediaType?.startsWith('image') && (
                  <a href={fileUrl(m.mediaUrl)} target="_blank" rel="noreferrer">
                    <img src={fileUrl(m.mediaUrl)} alt="Shared" style={{ maxWidth: '100%', maxHeight: 260, borderRadius: 8, display: 'block' }} />
                  </a>
                )}
                {m.mediaUrl && m.mediaType?.startsWith('video') && (
                  <video src={fileUrl(m.mediaUrl)} controls style={{ maxWidth: '100%', maxHeight: 260, borderRadius: 8 }} />
                )}
                {m.body && <div style={{ whiteSpace: 'pre-wrap' }}>{m.body}</div>}
                <div style={{ fontSize: 11, opacity: 0.75, marginTop: 2 }}>{formatDateTime(m.createdAt)}</div>
              </div>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      {error && <p className="error">{error}</p>}
      <form onSubmit={send} className="row" style={{ borderTop: '1px solid var(--border)', paddingTop: 8 }}>
        <input className="grow" aria-label="Message" value={text} onChange={(e) => setText(e.target.value)}
          placeholder={file ? 'Add a caption (optional)' : 'Write a message'} maxLength={4000} />
        <label className="btn btn-ghost btn-sm" style={{ cursor: 'pointer' }}>
          {file ? file.name.slice(0, 18) : 'Photo/video'}
          <input ref={fileInput} type="file" accept="image/*,video/*" hidden onChange={(e) => setFile(e.target.files[0] || null)} />
        </label>
        <button className="btn" type="submit" disabled={sending || (!text.trim() && !file)}>{sending ? 'Sending…' : 'Send'}</button>
      </form>
    </div>
  );
}
