import { useEffect, useState } from 'react';
import { communityApi, VIDEO_CATEGORIES, VIDEO_SPECIES } from '../api/community.js';
import { label } from '../utils/format.js';

// Hasan: training & care video library with search and favourites (F14).
export default function TrainingVideosPage() {
  const [filters, setFilters] = useState({ q: '', category: '', species: '' });
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [videos, setVideos] = useState([]);
  const [playing, setPlaying] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const request = favoritesOnly ? communityApi.favorites() : communityApi.videos(filters);
    request.then(setVideos).catch((err) => setError(err.message));
  }, [filters, favoritesOnly]);

  async function toggleFavorite(v) {
    try {
      const updated = v.isFavorite ? await communityApi.removeFavorite(v.id) : await communityApi.addFavorite(v.id);
      setVideos((list) => (favoritesOnly && !updated.isFavorite
        ? list.filter((x) => x.id !== v.id)
        : list.map((x) => (x.id === v.id ? updated : x))));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header"><h1>Training videos</h1></div>
      <div className="card row">
        <input className="grow" aria-label="Search" placeholder="Search videos" value={filters.q} disabled={favoritesOnly}
          onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value }))} />
        <select aria-label="Category" value={filters.category} disabled={favoritesOnly} onChange={(e) => setFilters((f) => ({ ...f, category: e.target.value }))}>
          <option value="">All topics</option>
          {VIDEO_CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
        </select>
        <select aria-label="Species" value={filters.species} disabled={favoritesOnly} onChange={(e) => setFilters((f) => ({ ...f, species: e.target.value }))}>
          <option value="">Any pet</option>
          {VIDEO_SPECIES.filter((s) => s !== 'All').map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <label className="check"><input type="checkbox" checked={favoritesOnly} onChange={(e) => setFavoritesOnly(e.target.checked)} /> My favourites</label>
      </div>
      {error && <p className="error">{error}</p>}
      {videos.length === 0 && <p className="empty">{favoritesOnly ? 'No favourites yet. Tap ☆ on a video to save it.' : 'No videos found.'}</p>}
      <div className="grid-3">
        {videos.map((v) => (
          <div key={v.id} className="card compact">
            {playing === v.id ? (
              <iframe
                title={v.title}
                src={`https://www.youtube-nocookie.com/embed/${v.youtubeId}?autoplay=1`}
                style={{ width: '100%', aspectRatio: '16 / 9', border: 0, borderRadius: 8 }}
                allow="autoplay; encrypted-media; picture-in-picture"
                allowFullScreen
              />
            ) : (
              <button type="button" onClick={() => setPlaying(v.id)} aria-label={`Play ${v.title}`}
                style={{ padding: 0, border: 0, background: 'none', cursor: 'pointer', width: '100%' }}>
                <img src={`https://i.ytimg.com/vi/${v.youtubeId}/hqdefault.jpg`} alt="" className="thumb"
                  style={{ width: '100%', aspectRatio: '16 / 9', objectFit: 'cover' }} />
              </button>
            )}
            <div className="row-between" style={{ marginTop: 6 }}>
              <strong>{v.title}</strong>
              <button className="link-btn" type="button" onClick={() => toggleFavorite(v)}
                aria-label={v.isFavorite ? 'Remove from favourites' : 'Add to favourites'} style={{ fontSize: 20 }}>
                {v.isFavorite ? '★' : '☆'}
              </button>
            </div>
            <div className="muted small">{label(v.category)} · {v.species}{v.durationMinutes && ` · ${v.durationMinutes} min`}</div>
            {v.description && <p className="small">{v.description}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
