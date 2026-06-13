import { UserInfoResponse } from '@/types/userinfo';
import { GET, POST } from '..';

export type LoginParams = {
  username: string;
  password: string;
};

export type LoginResponse = {
  token: string;
  token_type: 'bearer';
  expires_at: number;
  user: UserInfoResponse;
};

export const login = (data: LoginParams) => {
  return POST<LoginParams, LoginResponse>('/api/v1/auth/login', data);
};

export const getCurrentUser = () => {
  return GET<null, UserInfoResponse>('/api/v1/auth/me');
};

export const logout = () => {
  return POST<undefined, boolean>('/api/v1/auth/logout');
};
