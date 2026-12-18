// Maruf: API calls for Pet Health (F6-F10).
import { api, apiUpload, downloadFile, query } from './client.js';

export const RECORD_TYPES = ['VISIT', 'VACCINATION', 'ALLERGY', 'PRESCRIPTION', 'TREATMENT', 'SCREENING', 'NOTE'];
export const TASK_TYPES = ['VACCINATION', 'MEDICATION', 'GROOMING', 'CHECKUP', 'OTHER'];
export const REPEATS = ['NONE', 'DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY'];
export const SEXES = ['MALE', 'FEMALE', 'UNKNOWN'];

export const healthApi = {
  // ---- Owner profile (F9) ----
  myProfile: () => api('/api/users/me'),
  saveProfile: (body) => api('/api/users/me', { method: 'PUT', body }),

  // ---- Pets (F9) ----
  pets: () => api('/api/pets'),
  pet: (id) => api(`/api/pets/${id}`),
  createPet: (body) => api('/api/pets', { method: 'POST', body }),
  updatePet: (id, body) => api(`/api/pets/${id}`, { method: 'PUT', body }),
  deletePet: (id) => api(`/api/pets/${id}`, { method: 'DELETE' }),
  uploadPetPhoto: (id, file) => {
    const form = new FormData();
    form.append('file', file);
    return apiUpload(`/api/pets/${id}/photo`, form);
  },

  // ---- Health records (F10) ----
  records: (petId, type) => api(`/api/health-records${query({ petId, type })}`),
  createRecord: (body) => api('/api/health-records', { method: 'POST', body }),
  deleteRecord: (id) => api(`/api/health-records/${id}`, { method: 'DELETE' }),

  // ---- Care plan & reminders (F8) ----
  tasks: (petId, includeDone = true) => api(`/api/care-tasks${query({ petId, includeDone: includeDone ? 'true' : 'false' })}`),
  dueTasks: () => api('/api/care-tasks/due'),
  createTask: (body) => api('/api/care-tasks', { method: 'POST', body }),
  updateTask: (id, body) => api(`/api/care-tasks/${id}`, { method: 'PUT', body }),
  completeTask: (id) => api(`/api/care-tasks/${id}/complete`, { method: 'POST' }),
  deleteTask: (id) => api(`/api/care-tasks/${id}`, { method: 'DELETE' }),

  // ---- E-prescriptions (F7) ----
  prescriptions: (petId) => api(`/api/prescriptions${query({ petId })}`),
  prescription: (id) => api(`/api/prescriptions/${id}`),
  createPrescription: (body) => api('/api/prescriptions', { method: 'POST', body }),
  downloadPrescription: (id) => downloadFile(`/api/prescriptions/${id}/pdf`, `prescription-${id}.pdf`),

  // ---- AI screening (F6) ----
  screeningQuestions: () => api('/api/screenings/questions'),
  screenings: (petId) => api(`/api/screenings${query({ petId })}`),
  screening: (id) => api(`/api/screenings/${id}`),
  screen: (petId, answers, photo) => {
    const form = new FormData();
    form.append('petId', petId);
    form.append('answers', JSON.stringify(answers));
    form.append('photo', photo);
    return apiUpload('/api/screenings', form);
  },
};
