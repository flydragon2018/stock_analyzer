export const FREE_ANALYSIS_LIMIT = 3

// 免费版可选模型（小模型，速度快）
export const FREE_MODELS = [
  { label: 'Qwen 2.5 3B', value: 'qwen2.5:3b' },
  { label: 'Qwen 2.5 7B (默认)', value: '' },
  { label: 'Llama 3.2 3B', value: 'llama3.2:3b' },
  { label: 'DeepSeek R1 7B', value: 'deepseek-r1:7b' },
]

// 付费版可选模型（大模型，分析更深入）
export const PAID_MODELS = [
  { label: 'Qwen 2.5 7B (默认)', value: '' },
  { label: 'Qwen 2.5 14B', value: 'qwen2.5:14b' },
  { label: 'Llama 3.1 8B', value: 'llama3.1:8b' },
  { label: 'DeepSeek V4 Flash (云端)', value: 'deepseek-v4-flash:cloud' },
  { label: 'DeepSeek V4 Pro (云端)', value: 'deepseek-v4-pro:cloud' },
  { label: 'Gemma 2 9B', value: 'gemma2:9b' },
  { label: 'Mixtral 8x7B', value: 'mixtral:8x7b' },
  { label: '自定义策略 v1 (大笨蛋)', value: 'bigbendan-v1' },
]
