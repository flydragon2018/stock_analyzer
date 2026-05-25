import React, { useState, useEffect } from 'react'
import {
  Card, Row, Col, Button, Typography, message, Modal, Form, Input,
  Descriptions, Tag, List, Divider, Space, Steps, QRCode,
} from 'antd'
import {
  CrownOutlined, CheckCircleOutlined, CreditCardOutlined,
  SafetyOutlined, ThunderboltOutlined, StarOutlined,
 AlipayCircleFilled, WechatFilled,
} from '@ant-design/icons'
import { paymentAPI } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate } from 'react-router-dom'

const { Title, Text, Paragraph } = Typography

const PaymentPage: React.FC = () => {
  const { user, refreshUser } = useAuth()
  const navigate = useNavigate()
  const [plans, setPlans] = useState<any>(null)
  const [paymentModal, setPaymentModal] = useState(false)
  const [qrModal, setQrModal] = useState(false)
  const [selectedPlan, setSelectedPlan] = useState<string>('monthly')
  const [payMethod, setPayMethod] = useState<string>('card')
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()
  const [paymentHistory, setPaymentHistory] = useState<any[]>([])
  const [currentOrder, setCurrentOrder] = useState<any>(null)
  const [qrPaid, setQrPaid] = useState(false)

  useEffect(() => {
    paymentAPI.getPlans().then(res => setPlans(res.data))
    paymentAPI.getHistory().then(res => setPaymentHistory(res.data)).catch(() => {})
  }, [])

  const handleCardPay = async () => {
    try {
      const values = await form.validateFields()
      setLoading(true)
      await paymentAPI.subscribe({
        plan_type: plan,
        payment_method: 'card',
        card_number: values.card_number,
        card_holder: values.card_holder,
        expiry_date: values.expiry_date,
        cvv: values.cvv,
      })
      message.success('银行卡支付成功！欢迎成为付费会员 🎉')
      setPaymentModal(false)
      await refreshUser()
      paymentAPI.getHistory().then(res => setPaymentHistory(res.data)).catch(() => {})
    } catch (err: any) {
      if (err.errorFields) return
      message.error(err.response?.data?.detail || '支付失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const handleQrPay = async (plan: string, method: 'alipay' | 'wechat') => {
    try {
      const res = await paymentAPI.createOrder({
        plan_type: plan,
        payment_method: method,
      })
      setCurrentOrder({ ...res.data, method })
      setQrModal(true)
      setQrPaid(false)

      const orderId = res.data.order_id
      const isSimulated = !res.data.payment_method || res.data.payment_method === 'simulated'

      if (isSimulated) {
        // Simulated payment: auto-complete after 8 seconds
        setTimeout(async () => {
          setQrPaid(true)
          message.success(`${method === 'alipay' ? '支付宝' : '微信'}支付成功！欢迎成为付费会员 🎉`)
          try {
            await paymentAPI.subscribe({
              plan_type: plan,
              payment_method: method,
            })
          } catch {}
          setTimeout(async () => {
            setQrModal(false)
            await refreshUser()
            paymentAPI.getHistory().then(res => setPaymentHistory(res.data)).catch(() => {})
          }, 1500)
        }, 8000)
      } else {
        // Real payment: poll status endpoint
        const pollTimer = setInterval(async () => {
          try {
            const statusRes = await paymentAPI.getOrderStatus(orderId)
            if (statusRes.data.status === 'completed') {
              clearInterval(pollTimer)
              setQrPaid(true)
              message.success(`${method === 'alipay' ? '支付宝' : '微信'}支付成功！欢迎成为付费会员 🎉`)
              setTimeout(async () => {
                setQrModal(false)
                await refreshUser()
                paymentAPI.getHistory().then(res => setPaymentHistory(res.data)).catch(() => {})
              }, 1500)
            }
          } catch {}
        }, 2000)
        // Store timer ref for cleanup on unmount
        ;(window as any).__pollTimer = pollTimer
      }
    } catch (err: any) {
      message.error(err.response?.data?.detail || '创建订单失败')
    }
  }

  const openPayment = (plan: string, method: string) => {
    setSelectedPlan(plan)
    setPayMethod(method)
    if (method === 'card') {
      setPaymentModal(true)
    } else {
      handleQrPay(plan, method as 'alipay' | 'wechat')
    }
  }

  if (user?.is_paid) {
    return (
      <div>
        <Card style={{ textAlign: 'center', padding: 40, background: '#f6ffed' }}>
          <CheckCircleOutlined style={{ fontSize: 64, color: '#52c41a', marginBottom: 16 }} />
          <Title level={3}>您已经是付费会员 🎉</Title>
          {user.paid_until && (
            <Text type="secondary" style={{ display: 'block', marginBottom: 24 }}>
              会员有效期至：{new Date(user.paid_until).toLocaleDateString('zh-CN')}
            </Text>
          )}
          <Space size="large">
            <Button type="primary" size="large" onClick={() => navigate('/paid')}>
              开始专业分析
            </Button>
          </Space>
        </Card>

        {paymentHistory.length > 0 && (
          <Card title="历史交易记录" style={{ marginTop: 24 }}>
            <List
              dataSource={paymentHistory}
              renderItem={(item: any) => (
                <List.Item>
                  <Descriptions size="small" column={4}>
                    <Descriptions.Item label="交易号">{item.transaction_id}</Descriptions.Item>
                    <Descriptions.Item label="方案">{item.plan_type === 'monthly' ? '月付' : '年付'}</Descriptions.Item>
                    <Descriptions.Item label="金额">¥{(item.amount_cents / 100).toFixed(2)}</Descriptions.Item>
                    <Descriptions.Item label="状态">
                      <Tag color={item.status === 'completed' ? 'green' : 'default'}>
                        {item.status === 'completed' ? '已完成' : item.status}
                      </Tag>
                    </Descriptions.Item>
                  </Descriptions>
                </List.Item>
              )}
            />
          </Card>
        )}
      </div>
    )
  }

  const planPrice = (type: string) => {
    if (!plans) return '---'
    return `¥${(plans[type].cents / 100).toFixed(2)}`
  }

  return (
    <div>
      {/* Header */}
      <Card style={{ textAlign: 'center', marginBottom: 32, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
        <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>
          <CrownOutlined style={{ marginRight: 8 }} />
          升级会员，解锁全部功能
        </Title>
        <Text style={{ color: 'rgba(255,255,255,0.85)' }}>
          无限次专业股票分析 · 深度技术面 + 基本面 · AI智能策略研判
        </Text>
      </Card>

      {/* Plans */}
      <Row gutter={24} style={{ marginBottom: 32 }}>
        {/* Monthly */}
        <Col xs={24} md={12}>
          <Card style={{ borderRadius: 12, height: '100%' }}>
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <Title level={3}>月度会员</Title>
              <Title level={1} style={{ color: '#1677ff', margin: '16px 0' }}>
                {planPrice('monthly')}
                <small style={{ fontSize: 14, color: '#999' }}>/月</small>
              </Title>
              <Divider />
              <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', fontSize: 15 }}>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />专业技术面分析</li>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />基本面深度剖析</li>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />AI智能策略建议</li>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />无限次使用</li>
              </ul>
              <Divider />
              <Text strong style={{ display: 'block', marginBottom: 12 }}>选择支付方式</Text>
              <Space direction="vertical" style={{ width: '100%' }}>
                <Button
                  type="primary"
                  size="large"
                  block
                  icon={<CreditCardOutlined />}
                  onClick={() => openPayment('monthly', 'card')}
                >
                  银行卡支付 {planPrice('monthly')}
                </Button>
                <Button
                  size="large"
                  block
                  style={{ background: '#1677ff', color: '#fff', borderColor: '#1677ff' }}
                  icon={<AlipayCircleFilled />}
                  onClick={() => openPayment('monthly', 'alipay')}
                >
                  支付宝 {planPrice('monthly')}
                </Button>
                <Button
                  size="large"
                  block
                  style={{ background: '#07c160', color: '#fff', borderColor: '#07c160' }}
                  icon={<WechatFilled />}
                  onClick={() => openPayment('monthly', 'wechat')}
                >
                  微信支付 {planPrice('monthly')}
                </Button>
              </Space>
            </div>
          </Card>
        </Col>

        {/* Yearly */}
        <Col xs={24} md={12}>
          <Card style={{ borderRadius: 12, height: '100%', border: '2px solid #faad14' }}>
            <Tag color="gold" style={{ position: 'absolute', top: 12, right: 12 }}>推荐</Tag>
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <Title level={3}>年度会员</Title>
              <Title level={1} style={{ color: '#faad14', margin: '16px 0' }}>
                {planPrice('yearly')}
                <small style={{ fontSize: 14, color: '#999' }}>/年</small>
              </Title>
              <Text type="success" strong>
                平均仅 ¥{plans ? (plans.yearly.cents / 100 / 12).toFixed(2) : '--'}/月
              </Text>
              <Divider />
              <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', fontSize: 15 }}>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />全部月度会员权益</li>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />节省 {plans ? Math.round((1 - plans.yearly.cents / (plans.monthly.cents * 12)) * 100) : 0}% 费用</li>
                <li style={{ margin: '12px 0' }}><CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />优先分析队列</li>
                <li style={{ margin: '12px 0' }}><StarOutlined style={{ color: '#faad14', marginRight: 8 }} />专属会员标识</li>
              </ul>
              <Divider />
              <Text strong style={{ display: 'block', marginBottom: 12 }}>选择支付方式</Text>
              <Space direction="vertical" style={{ width: '100%' }}>
                <Button
                  type="primary"
                  size="large"
                  block
                  icon={<CreditCardOutlined />}
                  onClick={() => openPayment('yearly', 'card')}
                >
                  银行卡支付 {planPrice('yearly')}
                </Button>
                <Button
                  size="large"
                  block
                  style={{ background: '#1677ff', color: '#fff', borderColor: '#1677ff' }}
                  icon={<AlipayCircleFilled />}
                  onClick={() => openPayment('yearly', 'alipay')}
                >
                  支付宝 {planPrice('yearly')}
                </Button>
                <Button
                  size="large"
                  block
                  style={{ background: '#07c160', color: '#fff', borderColor: '#07c160' }}
                  icon={<WechatFilled />}
                  onClick={() => openPayment('yearly', 'wechat')}
                >
                  微信支付 {planPrice('yearly')}
                </Button>
              </Space>
            </div>
          </Card>
        </Col>
      </Row>

      {/* Security Note */}
      <Card style={{ background: '#f6f8fa' }}>
        <Space align="start" size={16}>
          <SafetyOutlined style={{ fontSize: 24, color: '#52c41a' }} />
          <div>
            <Text strong>安全支付保障</Text>
            <br />
            <Text type="secondary">
              本系统为演示项目，银行卡输入任意测试卡号即可完成模拟支付；支付宝/微信支付模拟扫码后自动完成。
            </Text>
          </div>
        </Space>
      </Card>

      {/* Card Payment Modal */}
      <Modal
        title={
          <span>
            <CreditCardOutlined style={{ marginRight: 8 }} />
            银行卡支付 - {selectedPlan === 'monthly' ? '月度会员' : '年度会员'}
          </span>
        }
        open={paymentModal}
        onCancel={() => setPaymentModal(false)}
        onOk={handleCardPay}
        confirmLoading={loading}
        okText="确认支付"
        cancelText="取消"
        width={480}
      >
        <Descriptions column={1} style={{ marginBottom: 24 }}>
          <Descriptions.Item label="会员方案">
            {selectedPlan === 'monthly' ? '月度会员' : '年度会员'}
          </Descriptions.Item>
          <Descriptions.Item label="金额">{planPrice(selectedPlan)}</Descriptions.Item>
        </Descriptions>

        <Form form={form} layout="vertical">
          <Form.Item
            name="card_number"
            label="卡号"
            rules={[{ required: true, message: '请输入卡号' }]}
          >
            <Input placeholder="输入任意测试卡号，如 4242424242424242" maxLength={19} />
          </Form.Item>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                name="card_holder"
                label="持卡人姓名"
                rules={[{ required: true, message: '请输入持卡人姓名' }]}
              >
                <Input placeholder="持卡人姓名" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item
                name="expiry_date"
                label="有效期"
                rules={[{ required: true, message: '请输入有效期' }]}
              >
                <Input placeholder="MM/YY" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item
                name="cvv"
                label="CVV"
                rules={[{ required: true, message: '请输入CVV' }]}
              >
                <Input placeholder="123" maxLength={4} />
              </Form.Item>
            </Col>
          </Row>
        </Form>

        <Text type="secondary" style={{ fontSize: 12 }}>
          🔒 本系统为演示项目，输入任意卡号即可完成模拟支付
        </Text>
      </Modal>

      {/* QR Code Modal (Alipay / WeChat) */}
      <Modal
        title={
          <span>
            {currentOrder?.method === 'alipay' ? <AlipayCircleFilled style={{ color: '#1677ff' }} /> : <WechatFilled style={{ color: '#07c160' }} />}
            {' '}{currentOrder?.method === 'alipay' ? '支付宝' : '微信'}扫码支付
          </span>
        }
        open={qrModal}
        onCancel={() => setQrModal(false)}
        footer={null}
        width={400}
        closable={!qrPaid}
      >
        <div style={{ textAlign: 'center', padding: '20px 0' }}>
          <Descriptions column={1} style={{ marginBottom: 24 }}>
            <Descriptions.Item label="订单号">
              <Text copyable>{currentOrder?.order_id}</Text>
            </Descriptions.Item>
            <Descriptions.Item label="会员方案">
              {selectedPlan === 'monthly' ? '月度会员' : '年度会员'}
            </Descriptions.Item>
            <Descriptions.Item label="金额">
              <Text strong style={{ fontSize: 24, color: '#ff4d4f' }}>
                {currentOrder?.amount_display}
              </Text>
            </Descriptions.Item>
          </Descriptions>

          <Divider />

          {qrPaid ? (
            <div style={{ padding: 40 }}>
              <CheckCircleOutlined style={{ fontSize: 64, color: '#52c41a', marginBottom: 16 }} />
              <br />
              <Title level={4}>支付成功！</Title>
              <Text type="secondary">欢迎成为付费会员</Text>
            </div>
          ) : (
            <>
              <div style={{
                background: '#fff',
                display: 'inline-block',
                padding: 16,
                borderRadius: 8,
                border: '2px solid #f0f0f0',
                marginBottom: 16,
              }}>
                <QRCode
                  value={currentOrder?.qr_content || 'simulated://payment'}
                  size={200}
                  icon={currentOrder?.method === 'alipay'
                    ? 'https://gw.alipayobjects.com/zos/bmw-prod/8e70c9ce-4c16-4a3e-9efb-1b19e2e43bca.svg'
                    : undefined
                  }
                  iconSize={40}
                />
              </div>
              <br />
              <Text type="secondary">
                请使用{currentOrder?.method === 'alipay' ? '支付宝' : '微信'}扫码完成支付
              </Text>
              <br />
              <Text type="warning" style={{ fontSize: 12 }}>
                模拟支付：8秒后自动完成
              </Text>
              <Divider />
              <Steps
                current={0}
                size="small"
                items={[
                  { title: '创建订单' },
                  { title: '扫码支付' },
                  { title: '支付完成' },
                ]}
              />
            </>
          )}
        </div>
      </Modal>
    </div>
  )
}

export default PaymentPage
