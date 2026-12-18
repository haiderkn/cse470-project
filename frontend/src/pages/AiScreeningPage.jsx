import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { healthApi } from '../api/health.js';

// Maruf: AI disease screening from a photo and a few questions (F6).
// Results are suggestions only; the page always shows the disclaimer and a way to book a vet.

const URGENCY = {
  high: { cls: 'tag tag-bad', text: 'See a vet as soon as possible' },
  medium: { cls: 'tag tag-warn', text: 'Book a vet visit soon' },
  low: { cls: 'tag tag-ok', text: 'Monitor at home and book a check-up if it continues' },
};

export default function AiScreeningPage() {
  const [params] = useSearchParams();
  const [pets, setPets] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [petId, setPetId] = useState(params.get('petId') || '');
  const [answers, setAnswers] = useState({});
  const [photo, setPhoto] = useState(null);
  const [preview, setPreview] = useState('');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([healthApi.pets(), healthApi.screeningQuestions()])
      .then(([petList, qs]) => {
        setPets(petList);
        setQuestions(qs);
        if (!petId && petList.length) setPetId(String(petList[0].id));
      })
      .catch((err) => setError(err.message));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!photo) return undefined;
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const clean = Object.fromEntries(Object.entries(answers).filter(([, v]) => v));
      setResult(await healthApi.screen(petId, clean, photo));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setResult(null);
    setAnswers({});
    setPhoto(null);
    setPreview('');
  }

  if (result) {
    const urgency = URGENCY[result.urgency] || URGENCY.medium;
    return (
      <div style={{ maxWidth: 760 }}>
        <div className="page-header"><h1>Screening result for {result.petName}</h1></div>
        <p className="notice strong" role="note">{result.disclaimer}</p>
        <div className="card row" style={{ alignItems: 'flex-start' }}>
          <img className="thumb" src={fileUrl(result.imageUrl)} alt="Uploaded" style={{ width: 160, height: 160, objectFit: 'cover' }} />
          <div className="grow">
            <span className={urgency.cls}>Urgency: {result.urgency}</span>
            <p><strong>{urgency.text}.</strong></p>
            <div className="row">
              <Link className="btn" to="/providers">Book a vet</Link>
              {result.urgency === 'high' && <Link className="btn btn-danger" to="/map?emergency=true">Find emergency clinic</Link>}
            </div>
          </div>
        </div>

        <div className="card">
          <h2>Possible causes</h2>
          {result.possibleConditions.map((c) => (
            <div key={c.name} style={{ marginBottom: 10 }}>
              <strong>{c.name}</strong> <span className={c.likelihood === 'high' ? 'tag tag-warn' : 'tag'}>{c.likelihood} likelihood</span>
              <div className="small">{c.description}</div>
            </div>
          ))}
          <h2>What to do next</h2>
          <ol>{result.nextSteps.map((s) => <li key={s}>{s}</li>)}</ol>
          <p className="muted small">
            Analysed by {result.engine === 'rules' ? 'the built-in rule checker (no AI key configured or the AI was unavailable)' : `Google Gemini (${result.engine})`}.
            Saved to {result.petName}'s health record.
          </p>
        </div>
        <div className="row">
          <button className="btn btn-ghost" type="button" onClick={reset}>Check something else</button>
          <Link to={`/pets/${result.petId}`}>Open {result.petName}'s record</Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 760 }}>
      <div className="page-header"><h1>AI symptom check</h1></div>
      <p className="notice">
        Upload a clear photo of the problem and answer a few questions. You'll get possible causes and next steps.
        This is <strong>not a diagnosis</strong>; always confirm with a veterinarian.
      </p>
      {pets.length === 0 && !error ? (
        <p className="empty">Add a pet first on the <Link to="/pets">My pets</Link> page.</p>
      ) : (
        <form className="card" onSubmit={submit}>
          <label>
            Pet
            <select value={petId} onChange={(e) => setPetId(e.target.value)} required>
              {pets.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.species})</option>)}
            </select>
          </label>
          <label>
            Photo
            <input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0] || null)} required />
          </label>
          {preview && <img src={preview} alt="Preview" className="thumb" style={{ maxWidth: 220, marginBottom: 12 }} />}
          {questions.map((q) => (
            <label key={q.key}>
              {q.label}
              {q.type === 'choice' ? (
                <select value={answers[q.key] || ''} required onChange={(e) => setAnswers((a) => ({ ...a, [q.key]: e.target.value }))}>
                  <option value="">Choose…</option>
                  {q.options.map((o) => <option key={o} value={o}>{o}</option>)}
                </select>
              ) : (
                <textarea rows={2} placeholder="Optional" value={answers[q.key] || ''} onChange={(e) => setAnswers((a) => ({ ...a, [q.key]: e.target.value }))} />
              )}
            </label>
          ))}
          {error && <p className="error">{error}</p>}
          <button className="btn" type="submit" disabled={busy || !photo || !petId}>{busy ? 'Analysing…' : 'Check symptoms'}</button>
        </form>
      )}
    </div>
  );
}
