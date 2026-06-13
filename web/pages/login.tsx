import { login } from '@/client/api/auth';
import { apiInterceptors } from '@/client/api/tools/interceptors';
import { STORAGE_TOKEN_KET, STORAGE_USERINFO_KEY, STORAGE_USERINFO_VALID_TIME_KEY } from '@/utils/constants/index';
import { LockOutlined, UserOutlined } from '@ant-design/icons';
import { Button, Card, Form, Input, Typography } from 'antd';
import Head from 'next/head';
import { useRouter } from 'next/router';

type LoginForm = {
  username: string;
  password: string;
};

function LoginPage() {
  const router = useRouter();
  const [form] = Form.useForm<LoginForm>();

  const handleSubmit = async (values: LoginForm) => {
    const [err, data] = await apiInterceptors(login(values));
    if (err || !data) {
      return;
    }
    localStorage.setItem(STORAGE_TOKEN_KET, data.token);
    localStorage.setItem(STORAGE_USERINFO_KEY, JSON.stringify(data.user));
    localStorage.setItem(STORAGE_USERINFO_VALID_TIME_KEY, Date.now().toString());
    const redirect = typeof router.query.redirect === 'string' ? router.query.redirect : '/';
    router.replace(redirect);
  };

  return (
    <>
      <Head>
        <title>Login | DB-GPT</title>
      </Head>
      <main className='min-h-screen flex items-center justify-center bg-[#f6f8fb] px-4'>
        <Card className='w-full max-w-[380px] shadow-sm' bordered={false}>
          <div className='mb-8 text-center'>
            <Typography.Title level={3} className='!mb-2'>
              DB-GPT
            </Typography.Title>
            <Typography.Text type='secondary'>登录后继续使用工作台</Typography.Text>
          </div>
          <Form
            form={form}
            layout='vertical'
            requiredMark={false}
            initialValues={{ username: 'admin' }}
            onFinish={handleSubmit}
          >
            <Form.Item name='username' label='用户名' rules={[{ required: true, message: '请输入用户名' }]}>
              <Input prefix={<UserOutlined />} placeholder='admin' size='large' autoComplete='username' />
            </Form.Item>
            <Form.Item name='password' label='密码' rules={[{ required: true, message: '请输入密码' }]}>
              <Input.Password
                prefix={<LockOutlined />}
                placeholder='默认密码 admin123'
                size='large'
                autoComplete='current-password'
              />
            </Form.Item>
            <Button type='primary' htmlType='submit' size='large' block>
              登录
            </Button>
          </Form>
        </Card>
      </main>
    </>
  );
}

export default LoginPage;
