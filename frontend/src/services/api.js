import axios from 'axios';

// Use explicit VITE_API_URL when provided; otherwise use relative paths so
// Vite dev proxy (port 5173 -> 127.0.0.1:8000) and unified FastAPI production (port 8000) both work seamlessly.
const API_BASE_URL = import.meta.env.VITE_API_URL ?? '';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 25000,
});

// Request interceptor to automatically add JWT Bearer token if logged in
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('sff_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for unified error formatting
api.interceptors.response.use(
  (response) => response,
  (error) => {
    return Promise.reject(error);
  }
);

export default api;
