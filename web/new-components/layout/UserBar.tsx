import { logout as logoutRequest } from '@/client/api/auth';
import { apiInterceptors } from '@/client/api/tools/interceptors';
import { UserInfoResponse } from '@/types/userinfo';
import { STORAGE_TOKEN_KET, STORAGE_USERINFO_KEY, STORAGE_USERINFO_VALID_TIME_KEY } from '@/utils/constants/index';
import { LogoutOutlined } from '@ant-design/icons';
import { Avatar } from 'antd';
import cls from 'classnames';
import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';

function UserBar({ onlyAvatar = false }) {
  const [userInfo, setUserInfo] = useState<UserInfoResponse>();
  const router = useRouter();
  useEffect(() => {
    try {
      const user = JSON.parse(localStorage.getItem(STORAGE_USERINFO_KEY) ?? '');
      setUserInfo(user);
    } catch {
      return undefined;
    }
  }, []);

  const logout = async () => {
    await apiInterceptors(logoutRequest(), '*');
    localStorage.removeItem(STORAGE_TOKEN_KET);
    localStorage.removeItem(STORAGE_USERINFO_KEY);
    localStorage.removeItem(STORAGE_USERINFO_VALID_TIME_KEY);
    router.replace('/login');
  };

  return (
    <div className='flex flex-1 items-center justify-center'>
      <div
        className={cls('flex items-center group w-full', {
          'justify-center': onlyAvatar,
          'justify-between': !onlyAvatar,
        })}
      >
        <span className='flex gap-2 items-center'>
          <Avatar src={userInfo?.avatar_url} className='bg-gradient-to-tr from-[#31afff] to-[#1677ff] cursor-pointer'>
            {userInfo?.nick_name || userInfo?.username || userInfo?.user_id}
          </Avatar>
          <span
            className={cls('text-sm', {
              hidden: onlyAvatar,
            })}
          >
            {userInfo?.nick_name || userInfo?.username || userInfo?.user_id}
          </span>
        </span>
        <LogoutOutlined
          onClick={logout}
          className={cls('cursor-pointer opacity-0 transition-all hover:opacity-100 group-hover:opacity-70', {
            hidden: onlyAvatar,
          })}
        />
      </div>
    </div>
  );
}

export default UserBar;
