// Hasan: API calls for Community & Rescue (F11-F15).
import { api, apiUpload, query } from './client.js';

export const VIDEO_CATEGORIES = ['OBEDIENCE', 'TOILET_TRAINING', 'FEEDING', 'GROOMING', 'BEHAVIOUR', 'HEALTH_CARE'];
export const VIDEO_SPECIES = ['All', 'Dog', 'Cat', 'Bird', 'Rabbit'];

// Dhaka city centre, used when the browser can't share a location.
export const DEFAULT_CENTER = { lat: 23.8103, lng: 90.4125 };

/** Ask the browser for the current position; resolves to null if refused. */
export function currentPosition() {
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      resolve(null);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => resolve(null),
      { timeout: 8000 },
    );
  });
}

export const communityApi = {
  // ---- Nearby vets & emergency (F11) ----
  nearbyClinics: (filters) => api(`/api/map/clinics${query(filters)}`),

  // ---- Lost & found (F12) ----
  lostFound: (filters = {}) => api(`/api/lost-found${query(filters)}`),
  myReports: () => api('/api/lost-found/mine'),
  report: (id) => api(`/api/lost-found/${id}`),
  matches: (id) => api(`/api/lost-found/${id}/matches`),
  resolveReport: (id) => api(`/api/lost-found/${id}/resolve`, { method: 'POST' }),
  createReport: (fields, photo) => {
    const form = new FormData();
    Object.entries(fields).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) form.append(key, value);
    });
    form.append('photo', photo);
    return apiUpload('/api/lost-found', form);
  },

  // ---- Shelters & adoption (F13) ----
  myShelter: () => api('/api/shelters/me'),
  saveShelter: (body) => api('/api/shelters/me', { method: 'PUT', body }),
  allShelters: () => api('/api/shelters/admin/all'),
  verifyShelter: (id, status, note) => api(`/api/shelters/${id}/verification`, { method: 'PUT', body: { status, note } }),
  listings: (filters = {}) => api(`/api/adoptions${query(filters)}`),
  listing: (id) => api(`/api/adoptions/${id}`),
  myListings: () => api('/api/adoptions/mine'),
  createListing: (body) => api('/api/adoptions', { method: 'POST', body }),
  closeListing: (id) => api(`/api/adoptions/${id}`, { method: 'DELETE' }),
  uploadListingPhoto: (petId, file) => {
    const form = new FormData();
    form.append('file', file);
    return apiUpload(`/api/pets/${petId}/photo`, form);
  },
  apply: (listingId, body) => api(`/api/adoptions/${listingId}/applications`, { method: 'POST', body }),
  listingApplications: (listingId) => api(`/api/adoptions/${listingId}/applications`),
  myApplications: () => api('/api/adoptions/applications/me'),
  scheduleMeeting: (id, meetingAt, note) => api(`/api/adoptions/applications/${id}/meeting`, { method: 'PUT', body: { meetingAt, note } }),
  decide: (id, approve, note) => api(`/api/adoptions/applications/${id}/decision`, { method: 'PUT', body: { approve, note } }),

  // ---- Training videos (F14) ----
  videos: (filters = {}) => api(`/api/training-videos${query(filters)}`),
  favorites: () => api('/api/training-videos/favorites'),
  addFavorite: (id) => api(`/api/training-videos/${id}/favorite`, { method: 'POST' }),
  removeFavorite: (id) => api(`/api/training-videos/${id}/favorite`, { method: 'DELETE' }),
  createVideo: (body) => api('/api/training-videos', { method: 'POST', body }),
  updateVideo: (id, body) => api(`/api/training-videos/${id}`, { method: 'PUT', body }),
  deleteVideo: (id) => api(`/api/training-videos/${id}`, { method: 'DELETE' }),

  // ---- Community Q&A (F15) ----
  questions: (filters = {}) => api(`/api/community/questions${query(filters)}`),
  question: (id) => api(`/api/community/questions/${id}`),
  ask: (body) => api('/api/community/questions', { method: 'POST', body }),
  deleteQuestion: (id) => api(`/api/community/questions/${id}`, { method: 'DELETE' }),
  voteQuestion: (id) => api(`/api/community/questions/${id}/vote`, { method: 'POST' }),
  reportQuestion: (id) => api(`/api/community/questions/${id}/report`, { method: 'POST' }),
  answer: (questionId, body) => api(`/api/community/questions/${questionId}/answers`, { method: 'POST', body: { body } }),
  deleteAnswer: (id) => api(`/api/community/answers/${id}`, { method: 'DELETE' }),
  voteAnswer: (id) => api(`/api/community/answers/${id}/vote`, { method: 'POST' }),
  reportAnswer: (id) => api(`/api/community/answers/${id}/report`, { method: 'POST' }),
  moderationQueue: () => api('/api/community/moderation'),
  moderateQuestion: (id, hidden) => api(`/api/community/questions/${id}/moderation`, { method: 'PUT', body: { hidden } }),
  moderateAnswer: (id, hidden) => api(`/api/community/answers/${id}/moderation`, { method: 'PUT', body: { hidden } }),
};
