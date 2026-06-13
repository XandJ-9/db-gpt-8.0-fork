import type { AdminUser, ApiResponse, AuditLog, LoginResponse, PaginationResult, Permission, Role } from './types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5670';
const TOKEN_KEY = 'DBGPT_ADMIN_TOKEN';
const USER_KEY = 'DBGPT_ADMIN_USER';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveSession(token: string, user: AdminUser) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getStoredUser(): AdminUser | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AdminUser;
  } catch {
    return null;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
  const json = (await response.json()) as ApiResponse<T>;
  if (!response.ok || !json.success) {
    throw new Error(json.err_msg || `Request failed: ${response.status}`);
  }
  return json.data;
}

export const api = {
  login(username: string, password: string) {
    return request<LoginResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },
  me() {
    return request<AdminUser>('/api/v1/auth/me');
  },
  listUsers(keyword = '', page = 1, pageSize = 20) {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (keyword) params.set('keyword', keyword);
    return request<PaginationResult<AdminUser>>(`/api/v1/admin/users?${params}`);
  },
  createUser(payload: {
    username: string;
    password: string;
    nick_name?: string;
    email?: string;
    role_codes: string[];
    is_active: boolean;
    is_superuser: boolean;
  }) {
    return request<AdminUser>('/api/v1/admin/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  updateUser(userId: string, payload: Partial<AdminUser> & { role_codes?: string[] }) {
    return request<AdminUser>(`/api/v1/admin/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },
  deleteUser(userId: string) {
    return request<boolean>(`/api/v1/admin/users/${userId}`, {
      method: 'DELETE',
    });
  },
  resetPassword(userId: string, password: string) {
    return request<boolean>(`/api/v1/admin/users/${userId}/reset-password`, {
      method: 'POST',
      body: JSON.stringify({ password }),
    });
  },
  listRoles() {
    return request<Role[]>('/api/v1/admin/roles');
  },
  createRole(payload: { role_code: string; role_name: string; description?: string; permissions: string[] }) {
    return request<Role>('/api/v1/admin/roles', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  updateRole(roleCode: string, payload: Partial<Role>) {
    return request<Role>(`/api/v1/admin/roles/${roleCode}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },
  setRolePermissions(roleCode: string, permission_codes: string[]) {
    return request<Role>(`/api/v1/admin/roles/${roleCode}/permissions`, {
      method: 'PUT',
      body: JSON.stringify({ permission_codes }),
    });
  },
  listPermissions() {
    return request<Permission[]>('/api/v1/admin/permissions');
  },
  listAuditLogs(page = 1, pageSize = 20) {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    return request<PaginationResult<AuditLog>>(`/api/v1/admin/audit-logs?${params}`);
  },
};
