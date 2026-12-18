import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { communityApi } from '../api/community.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { formatDateTime, label } from '../utils/format.js';

// Hasan: one question with its answers, upvotes and reporting (F15).
export default function QuestionPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    communityApi.question(id).then(setQuestion).catch((err) => setError(err.message));
  }, [id]);

  const isAdmin = user.role === 'ADMIN';

  async function voteQuestion() {
    try {
      const v = await communityApi.voteQuestion(question.id);
      setQuestion((q) => ({ ...q, upvotes: v.upvotes, votedByMe: v.votedByMe }));
    } catch (err) {
      setError(err.message);
    }
  }

  async function voteAnswer(a) {
    try {
      const v = await communityApi.voteAnswer(a.id);
      setQuestion((q) => ({ ...q, answers: q.answers.map((x) => (x.id === a.id ? { ...x, upvotes: v.upvotes, votedByMe: v.votedByMe } : x)) }));
    } catch (err) {
      setError(err.message);
    }
  }

  async function report(kind, item) {
    if (!window.confirm('Report this as inappropriate? Moderators will review it.')) return;
    try {
      if (kind === 'question') await communityApi.reportQuestion(item.id);
      else await communityApi.reportAnswer(item.id);
      setMessage('Thanks, it has been reported.');
    } catch (err) {
      setError(err.message);
    }
  }

  async function postAnswer(e) {
    e.preventDefault();
    setError('');
    try {
      const created = await communityApi.answer(question.id, answer);
      setQuestion((q) => ({ ...q, answers: [...q.answers, created], answerCount: q.answerCount + 1 }));
      setAnswer('');
    } catch (err) {
      setError(err.message);
    }
  }

  async function removeQuestion() {
    if (!window.confirm('Delete this question and its answers?')) return;
    try {
      await communityApi.deleteQuestion(question.id);
      navigate('/community');
    } catch (err) {
      setError(err.message);
    }
  }

  async function removeAnswer(a) {
    if (!window.confirm('Delete this answer?')) return;
    try {
      await communityApi.deleteAnswer(a.id);
      setQuestion((q) => ({ ...q, answers: q.answers.filter((x) => x.id !== a.id) }));
    } catch (err) {
      setError(err.message);
    }
  }

  async function moderate(kind, item, hidden) {
    try {
      if (kind === 'question') {
        await communityApi.moderateQuestion(item.id, hidden);
        setQuestion((q) => ({ ...q, hidden }));
      } else {
        await communityApi.moderateAnswer(item.id, hidden);
        setQuestion((q) => ({ ...q, answers: q.answers.map((x) => (x.id === item.id ? { ...x, hidden } : x)) }));
      }
    } catch (err) {
      setError(err.message);
    }
  }

  if (!question) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  const voteButton = (item, onClick, own) => (
    <button type="button" className={item.votedByMe ? 'btn btn-sm' : 'btn btn-ghost btn-sm'} onClick={onClick} disabled={own}
      aria-pressed={item.votedByMe} title={own ? "You can't upvote your own post" : 'Upvote'}>
      ▲ {item.upvotes}
    </button>
  );

  return (
    <div style={{ maxWidth: 860 }}>
      <Link to="/community">← All questions</Link>
      {question.disclaimer && <p className="notice strong" role="note" style={{ marginTop: 12 }}>{question.disclaimer}</p>}
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}

      <div className="card" style={question.hidden ? { opacity: 0.7 } : undefined}>
        <h1 style={{ marginTop: 0 }}>{question.title} {question.hidden && <span className="tag tag-bad">Hidden</span>}</h1>
        <p style={{ whiteSpace: 'pre-wrap' }}>{question.body}</p>
        <div className="row small">
          {question.tags.map((t) => <span key={t} className="tag">#{t}</span>)}
          <span className="muted">Asked by {question.authorName} · {formatDateTime(question.createdAt)}</span>
        </div>
        <div className="row" style={{ marginTop: 8 }}>
          {voteButton(question, voteQuestion, question.authorId === user.id)}
          {question.authorId !== user.id && <button className="link-btn small" type="button" onClick={() => report('question', question)}>Report</button>}
          {(question.authorId === user.id || isAdmin) && <button className="link-btn small" type="button" onClick={removeQuestion}>Delete</button>}
          {isAdmin && <button className="link-btn small" type="button" onClick={() => moderate('question', question, !question.hidden)}>{question.hidden ? 'Unhide' : 'Hide'}</button>}
        </div>
      </div>

      <h2>{question.answers.length} answer{question.answers.length === 1 ? '' : 's'}</h2>
      {question.answers.map((a) => (
        <div key={a.id} className="card compact" style={a.hidden ? { opacity: 0.6 } : undefined}>
          <p style={{ whiteSpace: 'pre-wrap', marginTop: 0 }}>{a.body}</p>
          <div className="row small">
            {voteButton(a, () => voteAnswer(a), a.authorId === user.id)}
            <span className="muted">
              {a.authorName} {a.authorRole === 'VET' && <span className="tag tag-info">Vet</span>} {a.authorRole !== 'VET' && a.authorRole !== 'USER' && `(${label(a.authorRole)})`}
              {' '}· {formatDateTime(a.createdAt)}
            </span>
            {a.hidden && <span className="tag tag-bad">Hidden</span>}
            {a.authorId !== user.id && <button className="link-btn small" type="button" onClick={() => report('answer', a)}>Report</button>}
            {(a.authorId === user.id || isAdmin) && <button className="link-btn small" type="button" onClick={() => removeAnswer(a)}>Delete</button>}
            {isAdmin && <button className="link-btn small" type="button" onClick={() => moderate('answer', a, !a.hidden)}>{a.hidden ? 'Unhide' : 'Hide'}</button>}
          </div>
        </div>
      ))}

      <form className="card" onSubmit={postAnswer}>
        <h2>Your answer</h2>
        <textarea rows={4} value={answer} onChange={(e) => setAnswer(e.target.value)} required minLength={2} />
        <button className="btn" type="submit">Post answer</button>
      </form>
    </div>
  );
}
