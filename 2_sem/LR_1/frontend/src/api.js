/**
 * API клиент для взаимодействия с backend.
 * Использует axios для HTTP запросов.
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Создаём axios инстанс
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Добавляем interceptor для автоматической подстановки токена
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Обработка ошибок авторизации
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Токен истёк или неверен
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// === Auth API ===

export const authAPI = {
  register: (email, password) =>
    api.post('/api/auth/register', { email, password }),

  login: (email, password) =>
    api.post('/api/auth/login', null, {
      params: { username: email, password },
    }),

  loginForm: (formData) =>
    api.post('/api/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),

  refreshToken: (refreshToken) =>
    api.post('/api/auth/refresh', { refresh_token: refreshToken }),

  getCurrentUser: () => api.get('/api/auth/me'),
};

// === Chats API ===

export const chatsAPI = {
  getList: () => api.get('/api/chats'),
  create: (title) => api.post('/api/chats', { title }),
  getById: (chatId) => api.get(`/api/chats/${chatId}`),
  delete: (chatId) => api.delete(`/api/chats/${chatId}`),
};

// === Messages API ===

export const messagesAPI = {
  getList: (chatId, limit = 50, offset = 0) =>
    api.get(`/api/chats/${chatId}/messages`, { params: { limit, offset } }),
  send: (chatId, content, documentIds = []) =>
    api.post(`/api/chats/${chatId}/messages`, {
      content,
      document_ids: documentIds,
    }),
  getById: (chatId, messageId) =>
    api.get(`/api/chats/${chatId}/messages/${messageId}`),
};

// === Documents API ===

export const documentsAPI = {
  getList: (chatId) => api.get(`/api/chats/${chatId}/documents`),
  upload: (chatId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/api/chats/${chatId}/documents`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  getById: (chatId, documentId) =>
    api.get(`/api/chats/${chatId}/documents/${documentId}`),
  delete: (chatId, documentId) =>
    api.delete(`/api/chats/${chatId}/documents/${documentId}`),
};

// === Tasks API ===

export const tasksAPI = {
  getStatus: (taskId) => api.get(`/api/tasks/${taskId}`),
  poll: (taskId) => api.get(`/api/tasks/${taskId}/poll`),
};

export default api;
