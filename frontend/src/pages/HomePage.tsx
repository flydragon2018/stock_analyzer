import React from 'react'
import { Card, Row, Col, Button, Typography, Space, Divider } from 'antd'
import {
  LineChartOutlined, CrownOutlined, SafetyOutlined,
  RobotOutlined, BarChartOutlined, TeamOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

const { Title, Text, Paragraph } = Typography

const HomePage: React.FC = () => {
  const { user } = useAuth()
  const navigate = useNavigate()

  return (
    <div>
      {/* Hero Section */}
      <Card
        style={{
          textAlign: 'center',
          padding: '40px 20px',
          marginBottom: 32,
          background: 'linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%)',
          borderRadius: 16,
        }}
      >
        <Title style={{ color: '#fff', fontSize: 36, marginBottom: 16 }}>
          <RobotOutlined style={{ marginRight: 12 }} />
          AI 智能股票分析平台
        </Title>
        <Text style={{ color: 'rgba(255,255,255,0.8)', fontSize: 16, display: 'block', marginBottom: 32 }}>
          基于先进大模型技术，为投资者提供专业、深度的股票分析服务
        </Text>
        <Space size="large">
          {user ? (
            <Button
              type="primary"
              size="large"
              icon={<LineChartOutlined />}
              onClick={() => navigate('/free')}
              style={{ height: 48, padding: '0 32px', fontSize: 16 }}
            >
              开始分析
            </Button>
          ) : (
            <>
              <Button
                type="primary"
                size="large"
                onClick={() => navigate('/register')}
                style={{ height: 48, padding: '0 32px', fontSize: 16 }}
              >
                免费注册
              </Button>
              <Button
                size="large"
                onClick={() => navigate('/login')}
                style={{ height: 48, padding: '0 32px', fontSize: 16, color: '#fff', borderColor: 'rgba(255,255,255,0.5)' }}
              >
                登录
              </Button>
            </>
          )}
        </Space>
      </Card>

      {/* Features */}
      <Row gutter={[24, 24]} style={{ marginBottom: 32 }}>
        <Col xs={24} md={8}>
          <Card hoverable onClick={() => navigate('/free')}>
            <div style={{ textAlign: 'center', padding: 16 }}>
              <LineChartOutlined style={{ fontSize: 40, color: '#1677ff', marginBottom: 16 }} />
              <Title level={4}>免费技术分析</Title>
              <Text type="secondary">
                基础技术指标分析，包括趋势判断、均线系统、支撑阻力位等
              </Text>
            </div>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card hoverable onClick={() => navigate('/payment')}>
            <div style={{ textAlign: 'center', padding: 16 }}>
              <BarChartOutlined style={{ fontSize: 40, color: '#faad14', marginBottom: 16 }} />
              <Title level={4}>专业深度分析</Title>
              <Text type="secondary">
                RSI、MACD、KD、BOLL等全面技术指标 + 基本面 + 资金面分析
              </Text>
            </div>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card hoverable onClick={() => navigate('/payment')}>
            <div style={{ textAlign: 'center', padding: 16 }}>
              <RobotOutlined style={{ fontSize: 40, color: '#52c41a', marginBottom: 16 }} />
              <Title level={4}>AI 智能策略</Title>
              <Text type="secondary">
                基于大模型的智能研判，提供短中长期投资策略建议
              </Text>
            </div>
          </Card>
        </Col>
      </Row>

      {/* Pricing Summary */}
      <Card style={{ marginBottom: 32 }}>
        <Title level={4} style={{ textAlign: 'center', marginBottom: 24 }}>
          选择适合您的方案
        </Title>
        <Row gutter={24}>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center', height: '100%' }}>
              <Title level={5}>免费版</Title>
              <Title level={2} style={{ color: '#52c41a' }}>¥0</Title>
              <Divider />
              <Paragraph>
                • 3次免费分析<br />
                • 基础技术指标<br />
                • 趋势判断
              </Paragraph>
              <Button block onClick={() => navigate('/register')}>
                开始使用
              </Button>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center', height: '100%', border: '2px solid #1677ff' }}>
              <Title level={5}>月度会员</Title>
              <Title level={2} style={{ color: '#1677ff' }}>¥29.99</Title>
              <Text type="secondary">/月</Text>
              <Divider />
              <Paragraph>
                • 无限次专业分析<br />
                • 深度技术面分析<br />
                • 基本面分析<br />
                • AI策略建议
              </Paragraph>
              <Button type="primary" block onClick={() => navigate('/payment')}>
                立即订阅
              </Button>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center', height: '100%', border: '2px solid #faad14' }}>
              <Title level={5}>年度会员</Title>
              <Title level={2} style={{ color: '#faad14' }}>¥299.99</Title>
              <Text type="secondary">/年</Text>
              <Divider />
              <Paragraph>
                • 全部月度会员权益<br />
                • 节省 ~16% 费用<br />
                • 优先分析队列<br />
                • 更多高级指标
              </Paragraph>
              <Button type="primary" ghost style={{ borderColor: '#faad14', color: '#faad14' }} block onClick={() => navigate('/payment')}>
                立即订阅
              </Button>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* How it works */}
      <Card style={{ marginBottom: 32 }}>
        <Title level={4} style={{ textAlign: 'center', marginBottom: 24 }}>
          三步轻松使用
        </Title>
        <Row gutter={24}>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center' }}>
              <Title level={1} style={{ color: '#1677ff' }}>1</Title>
              <Title level={5}>注册账号</Title>
              <Text type="secondary">免费注册，即享3次免费分析</Text>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center' }}>
              <Title level={1} style={{ color: '#1677ff' }}>2</Title>
              <Title level={5}>输入股票</Title>
              <Text type="secondary">输入A股代码，选择分析类型</Text>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card style={{ textAlign: 'center' }}>
              <Title level={1} style={{ color: '#1677ff' }}>3</Title>
              <Title level={5}>获取分析</Title>
              <Text type="secondary">AI大模型智能分析，输出专业报告</Text>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* Disclaimer */}
      <Card style={{ background: '#fffbe6' }}>
        <Text type="warning">
          <SafetyOutlined style={{ marginRight: 8 }} />
          <strong>免责声明：</strong>
          本平台所有分析结果由AI大模型生成，仅供参考和学习研究，不构成任何投资建议。
          股票投资有风险，入市需谨慎。过往表现不代表未来收益。
        </Text>
      </Card>
    </div>
  )
}

export default HomePage
