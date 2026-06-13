import {
  KeyRound,
  LayoutDashboard,
  LogOut,
  RefreshCw,
  Save,
  Search,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react';
import { FormEvent, useEffect, useMemo, useState } from 'react';
import { api, clearSession, getStoredUser, getToken, saveSession } from './api';
import type { AdminUser, AuditLog, PaginationResult, Permission, Role } from './types';

type ViewKey = 'users' | 'roles' | 'audit';

const emptyUsers: PaginationResult<AdminUser> = {
  items: [],
  total_count: 0,
  total_pages: 0,
  page: 1,
  page_size: 20,
};

const emptyAudit: PaginationResult<AuditLog> = {
  items: [],
  total_count: 0,
  total_pages: 0,
  page: 1,
  page_size: 20,
};

function hasPermission(user: AdminUser | null, permission: string) {
  return Boolean(user?.is_superuser || user?.permissions?.includes(permission));
}

function LoginPage({ onLogin }: { onLogin: (user: AdminUser) => void }) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const data = await api.login(username, password);
      saveSession(data.token, data.user);
      onLogin(data.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : '登录失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="loginPage">
      <form className="loginPanel" onSubmit={submit}>
        <div className="brandMark">
          <ShieldCheck size={30} />
        </div>
        <h1>DB-GPT Admin</h1>
        <p>使用管理员账号进入权限管理后台</p>
        <label>
          用户名
          <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
        </label>
        <label>
          密码
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="默认 admin123"
            autoComplete="current-password"
          />
        </label>
        {error && <div className="errorText">{error}</div>}
        <button className="primaryButton" disabled={loading}>
          {loading ? '登录中...' : '登录'}
        </button>
      </form>
    </main>
  );
}

function Shell({
  user,
  view,
  setView,
  onLogout,
  children,
}: {
  user: AdminUser;
  view: ViewKey;
  setView: (view: ViewKey) => void;
  onLogout: () => void;
  children: React.ReactNode;
}) {
  const navItems = [
    { key: 'users' as const, label: '用户', icon: Users, permission: 'user:read' },
    { key: 'roles' as const, label: '角色权限', icon: ShieldCheck, permission: 'role:read' },
    { key: 'audit' as const, label: '审计日志', icon: LayoutDashboard, permission: 'audit:read' },
  ].filter((item) => hasPermission(user, item.permission));

  return (
    <div className="adminLayout">
      <aside className="sidebar">
        <div className="sidebarBrand">
          <ShieldCheck size={24} />
          <span>DB-GPT Admin</span>
        </div>
        <nav>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button key={item.key} className={view === item.key ? 'active' : ''} onClick={() => setView(item.key)}>
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>
      </aside>
      <section className="content">
        <header className="topbar">
          <div>
            <strong>{user.nick_name || user.username}</strong>
            <span>{user.roles?.join(', ') || user.role}</span>
          </div>
          <button className="ghostButton" onClick={onLogout}>
            <LogOut size={16} />
            退出
          </button>
        </header>
        {children}
      </section>
    </div>
  );
}

function UsersView({ roles, currentUser }: { roles: Role[]; currentUser: AdminUser }) {
  const [users, setUsers] = useState<PaginationResult<AdminUser>>(emptyUsers);
  const [keyword, setKeyword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    username: '',
    password: '',
    nick_name: '',
    email: '',
    role_codes: ['viewer'],
    is_active: true,
    is_superuser: false,
  });

  const canWrite = hasPermission(currentUser, 'user:write');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      setUsers(await api.listUsers(keyword));
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载用户失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createUser = async (event: FormEvent) => {
    event.preventDefault();
    await api.createUser(form);
    setForm({ ...form, username: '', password: '', nick_name: '', email: '' });
    await load();
  };

  const updateRoles = async (user: AdminUser, roleCode: string) => {
    await api.updateUser(user.user_id, { role_codes: [roleCode], role: roleCode });
    await load();
  };

  const toggleActive = async (user: AdminUser) => {
    await api.updateUser(user.user_id, { is_active: !user.is_active });
    await load();
  };

  const resetPassword = async (user: AdminUser) => {
    const password = window.prompt(`请输入 ${user.username} 的新密码`);
    if (!password) return;
    await api.resetPassword(user.user_id, password);
  };

  const deleteUser = async (user: AdminUser) => {
    if (!window.confirm(`确认删除用户 ${user.username}？`)) return;
    await api.deleteUser(user.user_id);
    await load();
  };

  return (
    <main className="view">
      <div className="viewHeader">
        <div>
          <h2>用户管理</h2>
          <p>管理本地账号、启用状态和角色归属。</p>
        </div>
        <div className="searchBox">
          <Search size={16} />
          <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="搜索用户" />
          <button onClick={load}>查询</button>
        </div>
      </div>

      {canWrite && (
        <form className="inlineForm" onSubmit={createUser}>
          <input
            value={form.username}
            onChange={(event) => setForm({ ...form, username: event.target.value })}
            placeholder="用户名"
            required
          />
          <input
            type="password"
            value={form.password}
            onChange={(event) => setForm({ ...form, password: event.target.value })}
            placeholder="初始密码"
            required
          />
          <input
            value={form.nick_name}
            onChange={(event) => setForm({ ...form, nick_name: event.target.value })}
            placeholder="昵称"
          />
          <select
            value={form.role_codes[0]}
            onChange={(event) => setForm({ ...form, role_codes: [event.target.value] })}
          >
            {roles.map((role) => (
              <option key={role.role_code} value={role.role_code}>
                {role.role_name}
              </option>
            ))}
          </select>
          <button className="primaryButton">
            <UserPlus size={16} />
            新增
          </button>
        </form>
      )}

      {error && <div className="errorText">{error}</div>}
      <div className="tableCard">
        <table>
          <thead>
            <tr>
              <th>用户</th>
              <th>角色</th>
              <th>状态</th>
              <th>权限数</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {users.items.map((item) => (
              <tr key={item.user_id}>
                <td>
                  <strong>{item.username}</strong>
                  <span>{item.email || item.nick_name || item.user_id}</span>
                </td>
                <td>
                  <select
                    disabled={!canWrite}
                    value={item.roles[0] || item.role}
                    onChange={(event) => updateRoles(item, event.target.value)}
                  >
                    {roles.map((role) => (
                      <option key={role.role_code} value={role.role_code}>
                        {role.role_name}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <button className={item.is_active ? 'statusOn' : 'statusOff'} disabled={!canWrite} onClick={() => toggleActive(item)}>
                    {item.is_active ? '启用' : '停用'}
                  </button>
                </td>
                <td>{item.permissions.length}</td>
                <td className="actions">
                  <button disabled={!canWrite} onClick={() => resetPassword(item)} title="重置密码">
                    <KeyRound size={16} />
                  </button>
                  <button disabled={!canWrite || item.user_id === currentUser.user_id} onClick={() => deleteUser(item)} title="删除">
                    <Trash2 size={16} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {loading && <div className="tableEmpty">加载中...</div>}
        {!loading && users.items.length === 0 && <div className="tableEmpty">暂无用户</div>}
      </div>
    </main>
  );
}

function RolesView({ roles, permissions, reload }: { roles: Role[]; permissions: Permission[]; reload: () => void }) {
  const [selected, setSelected] = useState<Role | null>(roles[0] || null);
  const [newRole, setNewRole] = useState({ role_code: '', role_name: '', description: '' });

  useEffect(() => {
    setSelected((current) => roles.find((role) => role.role_code === current?.role_code) || roles[0] || null);
  }, [roles]);

  const groupedPermissions = useMemo(() => {
    return permissions.reduce<Record<string, Permission[]>>((acc, item) => {
      acc[item.resource] = acc[item.resource] || [];
      acc[item.resource].push(item);
      return acc;
    }, {});
  }, [permissions]);

  const togglePermission = (permissionCode: string) => {
    if (!selected) return;
    const exists = selected.permissions.includes(permissionCode);
    setSelected({
      ...selected,
      permissions: exists
        ? selected.permissions.filter((item) => item !== permissionCode)
        : [...selected.permissions, permissionCode],
    });
  };

  const savePermissions = async () => {
    if (!selected) return;
    await api.setRolePermissions(selected.role_code, selected.permissions);
    await reload();
  };

  const createRole = async (event: FormEvent) => {
    event.preventDefault();
    await api.createRole({ ...newRole, permissions: [] });
    setNewRole({ role_code: '', role_name: '', description: '' });
    await reload();
  };

  return (
    <main className="view splitView">
      <section>
        <div className="viewHeader">
          <div>
            <h2>角色权限</h2>
            <p>维护后台角色，并为角色分配权限。</p>
          </div>
          <button className="ghostButton" onClick={reload}>
            <RefreshCw size={16} />
            刷新
          </button>
        </div>
        <form className="roleCreate" onSubmit={createRole}>
          <input
            value={newRole.role_code}
            onChange={(event) => setNewRole({ ...newRole, role_code: event.target.value })}
            placeholder="role_code"
            required
          />
          <input
            value={newRole.role_name}
            onChange={(event) => setNewRole({ ...newRole, role_name: event.target.value })}
            placeholder="角色名称"
            required
          />
          <button className="primaryButton">创建角色</button>
        </form>
        <div className="roleList">
          {roles.map((role) => (
            <button
              key={role.role_code}
              className={selected?.role_code === role.role_code ? 'selected' : ''}
              onClick={() => setSelected(role)}
            >
              <strong>{role.role_name}</strong>
              <span>{role.role_code}</span>
            </button>
          ))}
        </div>
      </section>
      <section className="permissionPanel">
        {selected ? (
          <>
            <div className="viewHeader">
              <div>
                <h2>{selected.role_name}</h2>
                <p>{selected.description || selected.role_code}</p>
              </div>
              <button className="primaryButton" onClick={savePermissions}>
                <Save size={16} />
                保存权限
              </button>
            </div>
            {Object.entries(groupedPermissions).map(([resource, items]) => (
              <div className="permissionGroup" key={resource}>
                <h3>{resource}</h3>
                <div>
                  {items.map((item) => (
                    <label key={item.permission_code}>
                      <input
                        type="checkbox"
                        checked={selected.permissions.includes(item.permission_code)}
                        onChange={() => togglePermission(item.permission_code)}
                      />
                      <span>{item.permission_name}</span>
                      <small>{item.permission_code}</small>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </>
        ) : (
          <div className="tableEmpty">请选择角色</div>
        )}
      </section>
    </main>
  );
}

function AuditView() {
  const [logs, setLogs] = useState<PaginationResult<AuditLog>>(emptyAudit);

  const load = async () => {
    setLogs(await api.listAuditLogs());
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <main className="view">
      <div className="viewHeader">
        <div>
          <h2>审计日志</h2>
          <p>查看用户、角色和权限相关操作记录。</p>
        </div>
        <button className="ghostButton" onClick={load}>
          <RefreshCw size={16} />
          刷新
        </button>
      </div>
      <div className="tableCard">
        <table>
          <thead>
            <tr>
              <th>时间</th>
              <th>操作者</th>
              <th>动作</th>
              <th>资源</th>
              <th>详情</th>
            </tr>
          </thead>
          <tbody>
            {logs.items.map((item) => (
              <tr key={item.id}>
                <td>{item.gmt_created ? new Date(item.gmt_created).toLocaleString() : '-'}</td>
                <td>{item.operator_user_id || '-'}</td>
                <td>{item.action}</td>
                <td>{item.resource_id || item.resource}</td>
                <td>{item.detail || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.items.length === 0 && <div className="tableEmpty">暂无审计日志</div>}
      </div>
    </main>
  );
}

function App() {
  const [user, setUser] = useState<AdminUser | null>(getStoredUser());
  const [view, setView] = useState<ViewKey>('users');
  const [roles, setRoles] = useState<Role[]>([]);
  const [permissions, setPermissions] = useState<Permission[]>([]);
  const [booting, setBooting] = useState(Boolean(getToken()));

  const logout = () => {
    clearSession();
    setUser(null);
  };

  const loadMeta = async () => {
    const [roleItems, permissionItems] = await Promise.all([api.listRoles(), api.listPermissions()]);
    setRoles(roleItems);
    setPermissions(permissionItems);
  };

  useEffect(() => {
    if (!getToken()) return;
    api
      .me()
      .then((me) => {
        saveSession(getToken() || '', me);
        setUser(me);
        return loadMeta();
      })
      .catch(logout)
      .finally(() => setBooting(false));
  }, []);

  useEffect(() => {
    if (user && hasPermission(user, 'role:read')) {
      loadMeta().catch(() => undefined);
    }
  }, [user?.user_id]);

  if (booting) {
    return <main className="loginPage">正在校验登录态...</main>;
  }

  if (!user) {
    return <LoginPage onLogin={setUser} />;
  }

  return (
    <Shell user={user} view={view} setView={setView} onLogout={logout}>
      {view === 'users' && <UsersView roles={roles} currentUser={user} />}
      {view === 'roles' && <RolesView roles={roles} permissions={permissions} reload={loadMeta} />}
      {view === 'audit' && <AuditView />}
    </Shell>
  );
}

export default App;
