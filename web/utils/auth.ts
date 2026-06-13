import { STORAGE_TOKEN_KET } from './constants/index';

export function getAuthHeaders(): Record<string, string> {
  if (typeof window === 'undefined') {
    return {};
  }
  const token = localStorage.getItem(STORAGE_TOKEN_KET);
  return token ? { Authorization: `Bearer ${token}` } : {};
}
