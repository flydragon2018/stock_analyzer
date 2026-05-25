import React, { useState } from 'react'
import {
  Card, Form, Input, Button, Typography, message, Row, Col,
  Tag, Divider, Alert, Space, Spin, Statistic, Segmented, Descriptions, Select,
} from 'antd'
import {
  CrownOutlined, StockOutlined, FundOutlined,
  WarningOutlined, ThunderboltOutlined, StarOutlined,
  DollarOutlined, BankOutlined, RobotOutlined,
} from '@ant-design/icons'
import { stockAPI } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate } from 'react-router-dom'
import { PAID_MODELS } from '../config'

const { Title, Text } = Typography

const CN_STOCKS = [
  { code: '600519', name: '贵州茅台' },
  { code: '000858', name: '五粮液' },
  { code: '601318', name: '中国平安' },
  { code: '600036', name: '招商银行' },
  { code: '000333', name: '美的集团' },
  { code: '300750', name: '宁德时代' },
  { code: '002415', name: '海康威视' },
  { code: '000002', name: '万科A' },
]

const US_STOCKS = [
  { code: 'AAPL', name: 'Apple' },
  { code: 'MSFT', name: 'Microsoft' },
  { code: 'GOOGL', name: 'Alphabet' },
  { code: 'AMZN', name: 'Amazon' },
  { code: 'NVDA', name: 'NVIDIA' },
  { code: 'TSLA', name: 'Tesla' },
  { code: 'META', name: 'Meta' },
  { code: 'JPM', name: 'JPMorgan' },
  { code: 'V', name: 'Visa' },
  { code: 'WMT', name: 'Walmart' },
]

const PaidAnalysisPage: React.FC = () => {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<string | null>(null)
  const [stockData, setStockData] = useState<any>(null)
  const [market, setMarket] = useState<string>('cn')
  const [model, setModel] = useState<string>('')
  const [form] = Form.useForm()

  if (!user?.is_paid) {
    return (
      <Card style={{ textAlign: 'center', padding: 60 }}>
        <CrownOutlined style={{ fontSize: 64, color: '#faad14', marginBottom: 24 }} />
        <Title level={4}>需要付费会员才能使用专业分析</Title>
        <Text type="secondary" style={{ display: 'block', marginBottom: 24 }}>
          升级会员后，您可以获得 A股 + 美股 深度技术面、基本面分析和AI智能研判
        </Text>
        <Button type="primary" size="large" icon={<StarOutlined />} onClick={() => navigate('/payment')}>
          升级会员
        </Button>
      </Card>
    )
  }

  const onFinish = async (values: { stock_code: string; stock_name: string }) => {
    setLoading(true)
    setResult(null)
    setStockData(null)
    try {
      const res = await stockAPI.paidAnalyze({
        stock_code: values.stock_code,
        stock_name: values.stock_name,
        market,
        model: model || undefined,
      })
      setResult(res.data.analysis)
      setStockData(res.data.stock_data)
      message.success('专业分析完成！')
    } catch (err: any) {
      message.error(err.response?.data?.detail || '分析失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const popularStocks = market === 'us' ? US_STOCKS : CN_STOCKS

  return (
    <div>
      <Card
        style={{ marginBottom: 24, background: 'linear-gradient(135deg, #fff7e6 0%, #fffbe6 100%)' }}
      >
        <Row gutter={24} align="middle">
          <Col xs={24} md={16}>
            <Title level={4} style={{ color: '#faad14' }}>
              <CrownOutlined style={{ marginRight: 8 }} />
              专业版股票分析
            </Title>
            <Text type="secondary">
              深度技术面 + 基本面 + 市场情绪 + AI策略，支持 A股 / 美股，无限次使用。
            </Text>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" style={{ textAlign: 'center', background: '#fff7e6' }}>
              <Statistic title="会员状态" value="已激活" valueStyle={{ color: '#52c41a' }} prefix={<ThunderboltOutlined />} />
              {user?.paid_until && (
                <Text type="secondary" style={{ fontSize: 12 }}>
                  有效期至 {new Date(user.paid_until).toLocaleDateString('zh-CN')}
                </Text>
              )}
            </Card>
          </Col>
        </Row>
      </Card>

      <Row gutter={24}>
        <Col xs={24} md={8}>
          <Card style={{ marginBottom: 16 }}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Text strong>选择市场</Text>
              <Segmented
                value={market}
                onChange={(val) => {
                  setMarket(val as string)
                  form.resetFields()
                }}
                options={[
                  { label: <span><BankOutlined /> A股</span>, value: 'cn' },
                  { label: <span><DollarOutlined /> 美股</span>, value: 'us' },
                ]}
                block
                size="large"
              />
            </Space>
          </Card>

          <Card style={{ marginBottom: 16 }}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Text strong><RobotOutlined style={{ marginRight: 6 }} />选择分析模型</Text>
              <Select
                value={model}
                onChange={setModel}
                options={PAID_MODELS}
                style={{ width: '100%' }}
                size="large"
              />
            </Space>
          </Card>

          <Card title="热门股票" size="small" style={{ marginBottom: 16 }}>
            <Space wrap>
              {popularStocks.map((s) => (
                <Tag
                  key={s.code}
                  color={market === 'us' ? 'blue' : 'gold'}
                  style={{ cursor: 'pointer', padding: '4px 12px' }}
                  onClick={() => {
                    form.setFieldsValue({ stock_code: s.code, stock_name: s.name })
                  }}
                >
                  {s.name} ({s.code})
                </Tag>
              ))}
            </Space>
          </Card>

          <Card>
            <Form form={form} layout="vertical" onFinish={onFinish}>
              <Form.Item
                name="stock_code"
                label="股票代码"
                rules={[{ required: true, message: '请输入股票代码' }]}
              >
                <Input placeholder={market === 'us' ? '例如: AAPL' : '例如: 600519'} maxLength={10} />
              </Form.Item>
              <Form.Item
                name="stock_name"
                label="股票名称"
                rules={[{ required: true, message: '请输入股票名称' }]}
              >
                <Input placeholder={market === 'us' ? '例如: Apple' : '例如: 贵州茅台'} />
              </Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                block
                size="large"
                icon={<FundOutlined />}
                style={{ background: '#faad14', borderColor: '#faad14' }}
              >
                {loading ? '分析中...' : `开始${market === 'us' ? '美股' : 'A股'}专业分析`}
              </Button>
            </Form>
          </Card>
        </Col>

        <Col xs={24} md={16}>
          {stockData && (
            <Card size="small" style={{ marginBottom: 16, background: '#fffbe6' }}>
              <Descriptions size="small" column={3}>
                <Descriptions.Item label={(market === 'us' ? <DollarOutlined /> : <BankOutlined />) + ' 现价'}>
                  <Text strong style={{ fontSize: 20 }}>
                    ${stockData.current_price?.toFixed?.(2) ?? 'N/A'}
                    {stockData.change != null && (
                      <Text style={{ color: stockData.change >= 0 ? '#52c41a' : '#ff4d4f', marginLeft: 8, fontSize: 14 }}>
                        {stockData.change >= 0 ? '+' : ''}{stockData.change?.toFixed?.(2)}
                      </Text>
                    )}
                  </Text>
                </Descriptions.Item>
                <Descriptions.Item label="RSI(14)">{stockData.rsi_14 ?? 'N/A'}</Descriptions.Item>
                <Descriptions.Item label="MA5">{stockData.ma5 ?? 'N/A'}</Descriptions.Item>
                <Descriptions.Item label="PE">{stockData.pe_ratio ?? 'N/A'}</Descriptions.Item>
                <Descriptions.Item label="成交量">{stockData.volume?.toLocaleString?.() ?? 'N/A'}</Descriptions.Item>
                <Descriptions.Item label="数据源">{stockData.source ?? 'N/A'}</Descriptions.Item>
              </Descriptions>
            </Card>
          )}

          <Card
            title={
              <span>
                <CrownOutlined style={{ marginRight: 8, color: '#faad14' }} />
                专业分析报告
              </span>
            }
            style={{ minHeight: 500 }}
          >
            {loading ? (
              <div style={{ textAlign: 'center', padding: 60 }}>
                <Spin size="large" />
                <br />
                <Text type="secondary" style={{ marginTop: 16, display: 'block' }}>
                  AI正在深度分析，请稍候...
                </Text>
              </div>
            ) : result ? (
              <div style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit', lineHeight: 2 }}>
                {result}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '60px 0', color: '#999' }}>
                <FundOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                <br />
                <Text type="secondary">选择市场，输入股票信息，获取AI深度专业分析报告</Text>
              </div>
            )}
          </Card>
        </Col>
      </Row>

      <Divider />

      <Alert
        message="免责声明"
        description="以上深度分析报告由AI大模型生成，基于实时市场数据，仅供参考和学习研究，不构成任何投资建议。股票投资有风险，请谨慎决策，自负盈亏。"
        type="warning"
        showIcon
        icon={<WarningOutlined />}
      />
    </div>
  )
}

export default PaidAnalysisPage
