import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { communityApi, VIDEO_CATEGORIES, VIDEO_SPECIES } from '../api/community.js';
import { formatDateTime, label, statusClass } from '../utils/format.js';

// Hasan: admin tools for Community & Rescue. Q&A moderation (F15),
// shelter verification (F13) and the training video library (F14).
const TABS = ['Moderation', 'Shelters', 'Videos'];

export default function AdminCommunityPage() {
  const [tab, setTab] = useState(TABS[0]);
  return (
    <div>
      <div className="page-header"><h1>Community admin</h1></div>
      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={`tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      {tab === 'Moderation' && <Moderation />}
      {tab === 'Shelters' && <Shelters />}
      {tab === 'Videos' && <Videos />}
    </div>
  );
}

function Moderation() {
  const [queue, setQueue] = useState({ questions: [], answers: [] });
  const [error, setError] = useState('');

  const load = () => communityApi.moderationQueue().then(setQueue).catch((err) => setError(err.message));
  useEffect(() => {
    load();
  }, []);

  async function act(kind, id, hidden) {
    try {
      if (kind === 'question') await communityApi.moderateQuestion(id, hidden);
      else await communityApi.moderateAnswer(id, hidden);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <p className="muted small">Posts with reports, and posts auto-hidden after 3 reports. Keep visible to clear them from the queue.</p>
      {error && <p className="error">{error}</p>}
      <h2>Questions</h2>
      {queue.questions.length === 0 && <p className="muted">Nothing reported.</p>}
      {queue.questions.map((q) => (
        <div key={q.id} className="card compact row-between">
          <div>
            <Link to={`/community/${q.id}`}><strong>{q.title}</strong></Link>
            <div className="small">{q.excerpt}</div>
            <div className="muted small">{q.authorName} · {q.reportCount} report{q.reportCount === 1 ? '' : 's'} {q.hidden && <span className="tag tag-bad">Hidden</span>}</div>
          </div>
          <div className="row">
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => act('question', q.id, false)}>Keep visible</button>
            <button className="btn btn-danger btn-sm" type="button" onClick={() => act('question', q.id, true)}>Hide</button>
          </div>
        </div>
      ))}
      <h2>Answers</h2>
      {queue.answers.length === 0 && <p className="muted">Nothing reported.</p>}
      {queue.answers.map((a) => (
        <div key={a.id} className="card compact row-between">
          <div>
            <div className="small" style={{ whiteSpace: 'pre-wrap' }}>{a.body}</div>
            <div className="muted small">
              {a.authorName} · {a.reportCount} report{a.reportCount === 1 ? '' : 's'} · <Link to={`/community/${a.questionId}`}>open question</Link>{' '}
              {a.hidden && <span className="tag tag-bad">Hidden</span>}
            </div>
          </div>
          <div className="row">
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => act('answer', a.id, false)}>Keep visible</button>
            <button className="btn btn-danger btn-sm" type="button" onClick={() => act('answer', a.id, true)}>Hide</button>
          </div>
        </div>
      ))}
    </div>
  );
}

function Shelters() {
  const [shelters, setShelters] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.allShelters().then(setShelters).catch((err) => setError(err.message));
  }, []);

  async function decide(s, status) {
    const note = status === 'REJECTED' ? window.prompt('Reason for rejecting:') : null;
    if (status === 'REJECTED' && note === null) return;
    try {
      const saved = await communityApi.verifyShelter(s.id, status, note);
      setShelters((list) => list.map((x) => (x.id === saved.id ? saved : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      {error && <p className="error">{error}</p>}
      {shelters.length === 0 ? <p className="empty">No shelters have registered.</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th scope="col">Shelter</th><th scope="col">Reg. no.</th><th scope="col">Address</th><th scope="col">Phone</th><th scope="col">Status</th><th scope="col"></th></tr></thead>
            <tbody>
              {shelters.map((s) => (
                <tr key={s.id}>
                  <td>{s.name}<div className="muted small">{formatDateTime(s.createdAt)}</div></td>
                  <td>{s.registrationNumber}</td>
                  <td>{s.address}, {s.area}</td>
                  <td>{s.phone}</td>
                  <td><span className={statusClass(s.verificationStatus)}>{label(s.verificationStatus)}</span></td>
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

const EMPTY_VIDEO = { title: '', category: 'OBEDIENCE', species: 'All', description: '', youtubeUrl: '', durationMinutes: '' };

function Videos() {
  const [videos, setVideos] = useState([]);
  const [form, setForm] = useState(EMPTY_VIDEO);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.videos().then(setVideos).catch((err) => setError(err.message));
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    const body = { ...form, description: form.description || null, durationMinutes: form.durationMinutes ? Number(form.durationMinutes) : null };
    try {
      if (editingId) {
        const saved = await communityApi.updateVideo(editingId, body);
        setVideos((list) => list.map((v) => (v.id === saved.id ? saved : v)));
      } else {
        const saved = await communityApi.createVideo(body);
        setVideos((list) => [saved, ...list]);
      }
      setForm(EMPTY_VIDEO);
      setEditingId(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(v) {
    if (!window.confirm(`Delete "${v.title}"?`)) return;
    try {
      await communityApi.deleteVideo(v.id);
      setVideos((list) => list.filter((x) => x.id !== v.id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split-wide">
      <div>
        {videos.length === 0 && <p className="empty">No videos yet.</p>}
        {videos.map((v) => (
          <div key={v.id} className="card compact row">
            <img src={`https://i.ytimg.com/vi/${v.youtubeId}/default.jpg`} alt="" className="thumb" style={{ width: 96 }} />
            <div className="grow">
              <strong>{v.title}</strong>
              <div className="muted small">{label(v.category)} · {v.species}</div>
            </div>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => {
              setEditingId(v.id);
              setForm({ title: v.title, category: v.category, species: v.species, description: v.description ?? '',
                youtubeUrl: `https://www.youtube.com/watch?v=${v.youtubeId}`, durationMinutes: v.durationMinutes ?? '' });
            }}>Edit</button>
            <button className="btn btn-danger btn-sm" type="button" onClick={() => remove(v)}>Delete</button>
          </div>
        ))}
      </div>
      <form className="card" onSubmit={save}>
        <h2>{editingId ? 'Edit video' : 'Add video'}</h2>
        <label>Title<input value={form.title} onChange={(e) => set('title', e.target.value)} required minLength={3} /></label>
        <label>YouTube link<input value={form.youtubeUrl} onChange={(e) => set('youtubeUrl', e.target.value)} required placeholder="https://www.youtube.com/watch?v=…" /></label>
        <div className="form-grid">
          <label>Topic
            <select value={form.category} onChange={(e) => set('category', e.target.value)}>
              {VIDEO_CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
            </select>
          </label>
          <label>For
            <select value={form.species} onChange={(e) => set('species', e.target.value)}>
              {VIDEO_SPECIES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <label>Minutes<input type="number" min={1} max={600} value={form.durationMinutes} onChange={(e) => set('durationMinutes', e.target.value)} /></label>
        </div>
        <label>Description<textarea rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} /></label>
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button className="btn" type="submit">{editingId ? 'Save' : 'Add video'}</button>
          {editingId && <button className="btn btn-ghost" type="button" onClick={() => { setEditingId(null); setForm(EMPTY_VIDEO); }}>Cancel</button>}
        </div>
      </form>
    </div>
  );
}
