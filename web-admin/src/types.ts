export type ApiResponse<T> = {
  success: boolean;
  err_code?: string | null;
  err_msg?: string | null;
  data: T;
};

export type PaginationResult<T> = {
  items: T[];
  total_count: number;
  total_pages: number;
  page: number;
  page_size: number;
};

export type AdminUser = {
  user_id: string;
  username: string;
  user_no?: string;
  user_channel: string;
  role: string;
  nick_name?: string;
  real_name?: string;
  email?: string;
  avatar_url?: string;
  is_active: boolean;
  is_superuser: boolean;
  roles: string[];
  permissions: string[];
};

export type LoginResponse = {
  token: string;
  token_type: string;
  expires_at: number;
  user: AdminUser;
};

export type Role = {
  role_code: string;
  role_name: string;
  description?: string;
  is_builtin: boolean;
  permissions: string[];
};

export type Permission = {
  permission_code: string;
  permission_name: string;
  resource: string;
  action: string;
  description?: string;
  is_builtin: boolean;
};

export type AuditLog = {
  id: number;
  operator_user_id?: string;
  action: string;
  resource: string;
  resource_id?: string;
  detail?: string;
  ip?: string;
  user_agent?: string;
  gmt_created?: string;
};
