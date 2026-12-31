import { useEffect, useState } from 'react';
import { vetApi } from '../api/vet.js';
import { formatDate } from '../utils/format.js';

// Haider: reviews & ratings (F5) for a provider or a shop.
// Also used on Nazmus's shop page: <ReviewsSection targetType="SHOP" targetId={id} />.
export default function ReviewsSection({ targetType, targetId }) {
  const [data, setData] = useState({ average: null, count: 0, reviews: [] });
  const [eligibility, setEligibility] = useState(null);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    load();
  }, [targetType, targetId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function load() {
    try {
      const [list, check] = await Promise.all([
        vetApi.reviews(targetType, targetId),
        vetApi.canReview(targetType, targetId),
      ]);
      setData(list);
      setEligibility(check);
    } catch (err) {
      setError(err.message);
    }
  }

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      await vetApi.createReview({ targetType, targetId: Number(targetId), rating: Number(rating), comment });
      setComment('');
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="card">
      <h2>
        Reviews {data.average != null && <span>· ★ {data.average.toFixed(1)}</span>}{' '}
        <span className="muted small">({data.count})</span>
      </h2>
      {error && <p className="error">{error}</p>}

      {eligibility?.canReview ? (
        <form onSubmit={submit} className="stack" style={{ marginBottom: 16 }}>
          <div className="row">
            <label className="field" style={{ margin: 0 }}>
              Your rating
              <select value={rating} onChange={(e) => setRating(e.target.value)}>
                {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{'★'.repeat(n)} ({n})</option>)}
              </select>
            </label>
          </div>
          <label className="field" style={{ margin: 0 }}>
            Comment (optional)
            <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={2} maxLength={2000} />
          </label>
          <div><button className="btn" type="submit">Post review</button></div>
        </form>
      ) : (
        eligibility?.reason && <p className="muted small">{eligibility.reason}.</p>
      )}

      {data.reviews.length === 0 ? (
        <p className="muted">No reviews yet.</p>
      ) : (
        data.reviews.map((r) => (
          <div key={r.id} style={{ padding: '10px 0', borderTop: '1px solid var(--border)' }}>
            <div className="row-between">
              <strong>{r.authorName}</strong>
              <span className="muted small">{formatDate(r.createdAt)}</span>
            </div>
            <div aria-label={`${r.rating} out of 5`}>{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</div>
            {r.comment && <p style={{ margin: '4px 0 0' }}>{r.comment}</p>}
          </div>
        ))
      )}
    </section>
  );
}
