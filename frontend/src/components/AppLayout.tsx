import React from 'react'
import { Layout, Menu, Button, Badge, Dropdown, Typography } from 'antd'
import {
  LineChartOutlined,
  CrownOutlined,
  CreditCardOutlined,
  HistoryOutlined,
  UserOutlined,
  LogoutOutlined,
  SafetyOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

const { Header, Content, Footer } = Layout
const { Text } = Typography

const AppLayout: React.FC = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    {
      key: '/free',
      icon: <LineChartOutlined />,
      label: '免费分析',
    },
    ...(user?.is_paid
      ? [
          {
            key: '/paid',
            icon: <CrownOutlined />,
            label: (
              <Badge dot offset={[4, 0]}>
                <span>专业分析</span>
              </Badge>
            ),
          },
        ]
      : [
          {
            key: '/payment',
            icon: <CreditCardOutlined />,
            label: '升级会员',
          },
        ]),
  ]

  const userMenuItems = [
    {
      key: 'user',
      label: (
        <div style={{ padding: '4px 0' }}>
          <Text strong>{user?.username}</Text>
          <br />
          <Text type="secondary" style={{ fontSize: 12 }}>
            {user?.email}
          </Text>
          <br />
          <Text type="secondary" style={{ fontSize: 12 }}>
            {user?.is_paid ? '✅ 付费会员' : '⬜ 免费用户'}
          </Text>
        </div>
      ),
      disabled: true,
    },
    { type: 'divider' as const },
    {
      key: 'history',
      icon: <HistoryOutlined />,
      label: '分析历史',
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      danger: true,
    },
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          background: '#fff',
          borderBottom: '1px solid #f0f0f0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 24px',
          position: 'sticky',
          top: 0,
          zIndex: 100,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 32 }}>
          <div
            style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8 }}
            onClick={() => navigate('/')}
          >
            <SafetyOutlined style={{ fontSize: 24, color: '#1677ff' }} />
            <Text strong style={{ fontSize: 18, whiteSpace: 'nowrap' }}>
              AI 股票分析
            </Text>
          </div>
          <Menu
            mode="horizontal"
            selectedKeys={[location.pathname]}
            items={menuItems}
            onClick={({ key }) => navigate(key)}
            style={{ border: 'none', flex: 1, minWidth: 200 }}
          />
        </div>
        <Dropdown menu={{ items: userMenuItems, onClick: ({ key }) => {
          if (key === 'logout') {
            logout()
            navigate('/login')
          } else if (key === 'history') {
            navigate('/history')
          }
        }}}>
          <Button type="text" icon={<UserOutlined />} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
            {user?.username}
          </Button>
        </Dropdown>
      </Header>
      <Content style={{ padding: '24px', maxWidth: 1200, width: '100%', margin: '0 auto' }}>
        <Outlet />
      </Content>
      <Footer style={{ textAlign: 'center', color: '#999', fontSize: 12 }}>
        AI 股票分析系统 &copy; {new Date().getFullYear()} — 所有分析结果仅供参考，不构成投资建议
      </Footer>
    </Layout>
  )
}

export default AppLayout
