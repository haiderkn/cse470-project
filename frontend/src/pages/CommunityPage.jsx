import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { communityApi } from '../api/community.js';
import { formatDateTime } from '../utils/format.js';

// Hasan: community Q&A list, search, tags and asking a question (F15).
export default function CommunityPage() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState({ q: '', tag: '', sort: 'new' });
  const [questions, setQuestions] = useState([]);
  const [asking, setAsking] = useState(false);
  const [form, setForm] = useState({ title: '', body: '', tags: '' });
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.questions(filters).then(setQuestions).catch((err) => setError(err.message));
  }, [filters]);

  async function ask(e) {
    e.preventDefault();
    setError('');
    try {
      const tags = form.tags.split(',').map((t) => t.trim().toLowerCase()).filter(Boolean).slice(0, 5);
      const created = await communityApi.ask({ title: form.title, body: form.body, tags });
      navigate(`/community/${created.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Community Q&amp;A</h1>
        <button className="btn" type="button" onClick={() => setAsking((v) => !v)}>{asking ? 'Close' : 'Ask a question'}</button>
      </div>

      {asking && (
        <form className="card" onSubmit={ask}>
          <label>Title<input value={form.title} onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))} required minLength={8}
            placeholder="e.g. How do I stop my puppy biting?" /></label>
          <label>Details<textarea rows={4} value={form.body} onChange={(e) => setForm((f) => ({ ...f, body: e.target.value }))} required minLength={10} /></label>
          <label>Tags (comma separated, up to 5)<input value={form.tags} onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))} placeholder="puppy, training" /></label>
          <p className="muted small">Health questions get a reminder that community answers aren't veterinary advice.</p>
          <button className="btn" type="submit">Post question</button>
        </form>
      )}

      <div className="card row">
        <input className="grow" aria-label="Search" placeholder="Search questions" value={filters.q} onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value }))} />
        <select aria-label="Sort" value={filters.sort} onChange={(e) => setFilters((f) => ({ ...f, sort: e.target.value }))}>
          <option value="new">Newest</option>
          <option value="top">Most upvoted</option>
        </select>
        {filters.tag && <button className="btn btn-ghost btn-sm" type="button" onClick={() => setFilters((f) => ({ ...f, tag: '' }))}>#{filters.tag} ✕</button>}
      </div>
      {error && <p className="error">{error}</p>}
      {questions.length === 0 && <p className="empty">No questions yet. Be the first to ask!</p>}
      {questions.map((q) => (
        <div key={q.id} className="card compact row" style={q.hidden ? { opacity: 0.6 } : undefined}>
          <div style={{ textAlign: 'center', minWidth: 56 }}>
            <div><strong>{q.upvotes}</strong></div><div className="muted small">votes</div>
          </div>
          <div style={{ textAlign: 'center', minWidth: 56 }}>
            <div><strong>{q.answerCount}</strong></div><div className="muted small">answers</div>
          </div>
          <div className="grow">
            <Link to={`/community/${q.id}`}><strong>{q.title}</strong></Link>
            {q.isMedical && <span className="tag tag-warn" style={{ marginLeft: 6 }}>Health</span>}
            {q.hidden && <span className="tag tag-bad" style={{ marginLeft: 6 }}>Hidden</span>}
            <div className="small">{q.excerpt}</div>
            <div className="row small">
              {q.tags.map((t) => (
                <button key={t} className="tag" type="button" style={{ border: 0, cursor: 'pointer' }} onClick={() => setFilters((f) => ({ ...f, tag: t }))}>#{t}</button>
              ))}
              <span className="muted">{q.authorName} · {formatDateTime(q.createdAt)}</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
