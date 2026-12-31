// Haider: API calls for Vet Consultation (F1-F5).
import { api, apiUpload, query } from './client.js';

export const PROVIDER_TYPES = [
  { value: 'VET', label: 'Veterinarian' },
  { value: 'GROOMER', label: 'Groomer' },
];

export const SERVICE_TYPES = [
  { value: 'CHECKUP', label: 'Check-up' },
  { value: 'VACCINATION', label: 'Vaccination' },
  { value: 'BATHING', label: 'Bathing' },
  { value: 'HAIRCUT', label: 'Haircut' },
  { value: 'HOME_VISIT', label: 'Home visit' },
  { value: 'ONLINE', label: 'Online video consultation' },
];

// Appointments can't be cancelled or rescheduled within this many hours of the start.
export const CHANGE_CUTOFF_HOURS = 2;

export function labelOf(list, value) {
  return list.find((item) => item.value === value)?.label ?? value;
}

export const vetApi = {
  // ---- Clinics (F4) ----
  searchClinics: (filters = {}) => api(`/api/clinics${query(filters)}`),
  myClinics: () => api('/api/clinics/mine'),
  createClinic: (body) => api('/api/clinics', { method: 'POST', body }),
  updateClinic: (id, body) => api(`/api/clinics/${id}`, { method: 'PUT', body }),

  // ---- Providers (F1, F4) ----
  searchProviders: (filters = {}) => api(`/api/providers${query(filters)}`),
  getProvider: (id) => api(`/api/providers/${id}`),
  getSlots: (providerId, packageId, from, days = 7) =>
    api(`/api/providers/${providerId}/slots${query({ packageId, from, days })}`),
  myProvider: () => api('/api/providers/me'),
  saveMyProvider: (body) => api('/api/providers/me', { method: 'PUT', body }),
  getAvailability: () => api('/api/providers/me/availability'),
  saveAvailability: (rules) => api('/api/providers/me/availability', { method: 'PUT', body: rules }),
  createPackage: (body) => api('/api/providers/me/packages', { method: 'POST', body }),
  updatePackage: (id, body) => api(`/api/providers/me/packages/${id}`, { method: 'PUT', body }),
  deletePackage: (id) => api(`/api/providers/me/packages/${id}`, { method: 'DELETE' }),
  practiceAppointments: () => api('/api/providers/me/appointments'),

  // ---- Appointments (F1) ----
  book: (body) => api('/api/appointments', { method: 'POST', body }),
  myAppointments: () => api('/api/appointments/me'),
  reschedule: (id, start) => api(`/api/appointments/${id}/reschedule`, { method: 'PATCH', body: { start } }),
  cancel: (id) => api(`/api/appointments/${id}/cancel`, { method: 'POST' }),
  complete: (id) => api(`/api/appointments/${id}/complete`, { method: 'POST' }),

  // ---- Video consultation (F2) ----
  iceServers: () => api('/api/consultations/ice-servers'),
  room: (appointmentId) => api(`/api/consultations/${appointmentId}`),
  saveNotes: (appointmentId, notes) => api(`/api/consultations/${appointmentId}/notes`, { method: 'PUT', body: { notes } }),

  // ---- Chat (F3) ----
  threads: (petId) => api(`/api/chats${query({ petId })}`),
  openThread: (providerId, petId) => api('/api/chats', { method: 'POST', body: { providerId, petId } }),
  messages: (threadId, afterId) => api(`/api/chats/${threadId}/messages${query({ afterId })}`),
  sendMessage: (threadId, body) => api(`/api/chats/${threadId}/messages`, { method: 'POST', body: { body } }),
  sendMedia: (threadId, file, caption) => {
    const form = new FormData();
    form.append('file', file);
    if (caption) form.append('caption', caption);
    return apiUpload(`/api/chats/${threadId}/media`, form);
  },

  // ---- Reviews (F5) ----
  reviews: (targetType, targetId) => api(`/api/reviews${query({ targetType, targetId })}`),
  canReview: (targetType, targetId) => api(`/api/reviews/eligibility${query({ targetType, targetId })}`),
  createReview: (body) => api('/api/reviews', { method: 'POST', body }),

  // ---- Admin ----
  allClinics: () => api('/api/clinics/admin/all'),
  verifyClinic: (id, status, note) => api(`/api/clinics/${id}/verification`, { method: 'PUT', body: { status, note } }),
  allProviders: () => api('/api/providers/admin/all'),
  verifyProvider: (id, status, note) => api(`/api/providers/${id}/verification`, { method: 'PUT', body: { status, note } }),
};
