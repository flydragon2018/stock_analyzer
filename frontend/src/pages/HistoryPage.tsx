import React, { useState, useEffect } from 'react'
import { Card, Table, Tag, Typography, Empty } from 'antd'
import { HistoryOutlined } from '@ant-design/icons'
import { stockAPI } from '../api/client'

const { Title } = Typography

const HistoryPage: React.FC = () => {
  const [data, setData] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    stockAPI.getHistory()
      .then(res => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const columns = [
    {
      title: '股票代码',
      dataIndex: 'stock_code',
      key: 'stock_code',
      width: 120,
    },
    {
      title: '股票名称',
      dataIndex: 'stock_name',
      key: 'stock_name',
      width: 120,
    },
    {
      title: '分析类型',
      dataIndex: 'analysis_type',
      key: 'analysis_type',
      width: 100,
      render: (type: string) => (
        type === 'paid'
          ? <Tag color="gold">专业分析</Tag>
          : <Tag color="blue">免费分析</Tag>
      ),
    },
    {
      title: '分析时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (t: string) => new Date(t).toLocaleString('zh-CN'),
    },
  ]

  return (
    <Card title={<span><HistoryOutlined style={{ marginRight: 8 }} />分析历史记录</span>}>
      <Table
        dataSource={data}
        columns={columns}
        rowKey="id"
        loading={loading}
        locale={{ emptyText: <Empty description="暂无分析记录" /> }}
        pagination={{ pageSize: 10 }}
      />
    </Card>
  )
}

export default HistoryPage
