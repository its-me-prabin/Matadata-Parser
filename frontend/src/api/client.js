import axios from 'axios';

const BASE_URL = process.env.REACT_APP_API_URL || '/api';

const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

// ── Attach JWT token to every request ────────────────────────
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Auto-refresh expired access tokens ───────────────────────
api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const originalRequest = err.config;
    if (err.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        try {
          const { data } = await axios.post(`${BASE_URL}/auth/refresh/`, { refresh });
          localStorage.setItem('access_token', data.access);
          originalRequest.headers.Authorization = `Bearer ${data.access}`;
          return api(originalRequest);
        } catch {
          localStorage.clear();
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(err);
  }
);

// ── Auth ──────────────────────────────────────────────────────
export const login = (username, password) =>
  api.post('/auth/login/', { username, password });

export const getMe = () => api.get('/auth/me/');

// ── Jobs ──────────────────────────────────────────────────────
export const listJobs = () => api.get('/jobs/');

export const uploadJob = (file, onProgress, batchSize = 'all') => {
  const form = new FormData();
  form.append('file', file);
  form.append('batch_size', batchSize);
  return api.post('/jobs/upload/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      const pct = Math.round((e.loaded * 100) / (e.total || 1));
      if (onProgress) onProgress(pct);
    },
  });
};

export const getJobStatus = (jobId) => api.get(`/jobs/${jobId}/status/`);

export const getJobDetail = (jobId) => api.get(`/jobs/${jobId}/`);

export const getJobRecords = (jobId, params = {}) =>
  api.get(`/jobs/${jobId}/records/`, { params });

export const continueJob = (jobId, batchSize) =>
  api.post(`/jobs/${jobId}/continue/`, { batch_size: batchSize || 'all' });

export const cancelJob = (jobId) =>
  api.post(`/jobs/${jobId}/cancel/`);

export const exportRecords = async (jobId, format = 'csv', params = {}) => {
  const token = localStorage.getItem('access_token');
  const queryStr = new URLSearchParams({ format, ...params }).toString();
  const url = `${BASE_URL}/jobs/${jobId}/export/?${queryStr}`;
  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error('Export failed');
  const blob = await response.blob();
  const ext = format === 'excel' ? 'xlsx' : 'csv';
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = `job_${jobId.slice(0, 8)}_records.${ext}`;
  link.click();
  URL.revokeObjectURL(link.href);
};

// ── Records ───────────────────────────────────────────────────
export const getRecord = (recordId) => api.get(`/records/${recordId}/`);

export const updateRecord = (recordId, data) =>
  api.patch(`/records/${recordId}/`, data);

export const approveRecord = (recordId, review_notes = '') =>
  api.post(`/records/${recordId}/approve/`, { review_notes });

export const rejectRecord = (recordId, review_notes = '') =>
  api.post(`/records/${recordId}/reject/`, { review_notes });

export const reprocessRecord = (recordId) =>
  api.post(`/records/${recordId}/reprocess/`);

export default api;
