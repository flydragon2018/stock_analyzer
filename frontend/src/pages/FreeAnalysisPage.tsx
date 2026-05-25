import React, { useState } from 'react'
import {
  Card, Form, Input, Button, Typography, message, Statistic, Row, Col,
  Tag, Divider, Alert, Space, Segmented, Descriptions, Select,
} from 'antd'
import {
  LineChartOutlined, StockOutlined, BulbOutlined,
  WarningOutlined, ThunderboltOutlined,
  DollarOutlined, BankOutlined, RobotOutlined,
} from '@ant-design/icons'
import { stockAPI } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate } from 'react-router-dom'
import { FREE_ANALYSIS_LIMIT, FREE_MODELS } from '../config'

const { Title, Text } = Typography

const CN_STOCKS = [
  { code: '600519', name: '贵州茅台' },
  { code: '000858', name: '五粮液' },
  { code: '601318', name: '中国平安' },
  { code: '600036', name: '招商银行' },
  { code: '000333', name: '美的集团' },
  { code: '300750', name: '宁德时代' },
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
]

const FreeAnalysisPage: React.FC = () => {
  const { user, refreshUser } = useAuth()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<string | null>(null)
  const [stockData, setStockData] = useState<any>(null)
  const [market, setMarket] = useState<string>('cn')
  const [model, setModel] = useState<string>('')
  const [form] = Form.useForm()

  const remaining = Math.max(0, FREE_ANALYSIS_LIMIT - (user?.free_analysis_count || 0))

  const onFinish = async (values: { stock_code: string; stock_name: string }) => {
    setLoading(true)
    setResult(null)
    setStockData(null)
    try {
      const res = await stockAPI.freeAnalyze({
        stock_code: values.stock_code,
        stock_name: values.stock_name,
        market,
        model: model || undefined,
      })
      setResult(res.data.analysis)
      setStockData(res.data.stock_data)
      await refreshUser()
      message.success('分析完成！')
    } catch (err: any) {
      if (err.response?.status === 403) {
        message.error('免费次数已用完，请升级会员')
        navigate('/payment')
      } else {
        message.error(err.response?.data?.detail || '分析失败，请重试')
      }
    } finally {
      setLoading(false)
    }
  }

  const popularStocks = market === 'cn' ? CN_STOCKS : US_STOCKS

  return (
    <div>
      <Card style={{ marginBottom: 24 }}>
        <Row gutter={24} align="middle">
          <Col xs={24} md={16}>
            <Title level={4}>
              <LineChartOutlined style={{ marginRight: 8 }} />
              免费股票分析
            </Title>
            <Text type="secondary">
              支持 A股 和 美股，基于实时行情 + 大模型智能分析。每位用户限 {FREE_ANALYSIS_LIMIT} 次免费分析。
            </Text>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" style={{ textAlign: 'center', background: '#f6ffed' }}>
              <Statistic
                title="剩余免费次数"
                value={remaining}
                suffix={`/ ${FREE_ANALYSIS_LIMIT}`}
                valueStyle={{ color: remaining > 0 ? '#52c41a' : '#ff4d4f' }}
                prefix={<ThunderboltOutlined />}
              />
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
                options={FREE_MODELS}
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
                  color={market === 'us' ? 'blue' : 'green'}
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
                icon={<StockOutlined />}
                disabled={remaining <= 0}
              >
                {remaining <= 0 ? '次数已用完' : loading ? '分析中...' : `开始${market === 'us' ? '美股' : 'A股'}分析`}
              </Button>
            </Form>
          </Card>

          {remaining <= 0 && (
            <Alert
              style={{ marginTop: 16 }}
              type="warning"
              showIcon
              message="免费次数已用完"
              description={
                <span>
                  您已用完免费分析次数。
                  <Button type="link" onClick={() => navigate('/payment')} style={{ padding: 0 }}>
                    升级会员
                  </Button>
                  获取无限次专业分析。
                </span>
              }
            />
          )}
        </Col>

        <Col xs={24} md={16}>
          {stockData && (
            <Card size="small" style={{ marginBottom: 16, background: '#fafafa' }}>
              <Descriptions size="small" column={2}>
                <Descriptions.Item label={(market === 'us' ? <DollarOutlined /> : <BankOutlined />)}>
                  <Text strong style={{ fontSize: 18 }}>
                    {stockData.current_price?.toFixed?.(2) ?? 'N/A'}
                    {stockData.change != null && (
                      <Text style={{ color: stockData.change >= 0 ? '#52c41a' : '#ff4d4f', marginLeft: 8, fontSize: 14 }}>
                        {stockData.change >= 0 ? '+' : ''}{stockData.change?.toFixed?.(2)} ({stockData.change_pct?.toFixed?.(2)}%)
                      </Text>
                    )}
                  </Text>
                </Descriptions.Item>
                <Descriptions.Item label="来源">{stockData.source}</Descriptions.Item>
                <Descriptions.Item label="RSI(14)">{stockData.rsi_14}</Descriptions.Item>
                <Descriptions.Item label="MA5">{stockData.ma5}</Descriptions.Item>
                <Descriptions.Item label="市盈率(PE)">{stockData.pe_ratio ?? 'N/A'}</Descriptions.Item>
                <Descriptions.Item label="成交量">{stockData.volume?.toLocaleString?.() ?? 'N/A'}</Descriptions.Item>
              </Descriptions>
            </Card>
          )}

          <Card
            title={
              <span>
                <BulbOutlined style={{ marginRight: 8 }} />
                分析结果
              </span>
            }
            style={{ minHeight: 400 }}
          >
            {result ? (
              <div style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit', lineHeight: 1.8 }}>
                {result}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '60px 0', color: '#999' }}>
                <LineChartOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                <br />
                <Text type="secondary">选择市场，输入股票信息，开始免费分析</Text>
              </div>
            )}
          </Card>
        </Col>
      </Row>

      <Divider />

      <Alert
        message="免责声明"
        description="以上分析结果由AI大模型生成，基于实时市场数据，仅供参考和学习研究，不构成任何投资建议。股票投资有风险，请谨慎决策。"
        type="info"
        showIcon
        icon={<WarningOutlined />}
      />
    </div>
  )
}

export default FreeAnalysisPage
