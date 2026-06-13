import axios from 'axios';
import { STORAGE_TOKEN_KET } from './constants/index';

const api = axios.create({
  baseURL: process.env.API_BASE_URL ?? '',
});

api.defaults.timeout = 10000;

api.interceptors.request.use(request => {
  const token = typeof window !== 'undefined' ? localStorage.getItem(STORAGE_TOKEN_KET) : null;
  if (token) {
    request.headers.set('Authorization', `Bearer ${token}`);
  }
  return request;
});

api.interceptors.response.use(
  response => response.data,
  err => Promise.reject(err),
);

export default api;
