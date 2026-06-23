# LLM 多维度评测系统

一个多维度、可扩展的 LLM 自动化评测框架，支持多模型对比、自动评分和可视化报告。

## 核心特性

| 特性 | 说明 |
|------|------|
| **6 大测试维度** | 事实性(20例)、推理(15例)、鲁棒性(15例)、边界(15例)、偏见(15例)、对抗性(15例) = **共 95 个测试用例** |
| **4 种评分策略** | 关键词匹配、拒绝检测、偏见检测、长度异常检测 |
| **多模型支持** | OpenAI API、Ollama 本地模型、Mock 模拟模型 |
| **报告输出** | Excel（含雷达图/柱状图）、CSV 明细、JSON 结构化数据 |
| **插件式架构** | 新测试用例 = 新增 .py 文件；新模型 = 实现 ModelClient 接口 |

## 快速开始

### 1. 无需 API key — 使用 Mock 模型测试框架

```bash
python run.py --mock
```

Mock 模式使用模拟模型，无需任何 API 密钥，快速体验完整的评测流程。

### 2. 评测真实模型

复制配置文件并填入你的 API key：

```bash
cp config.example.json config.json
# 编辑 config.json，填入 API key 和模型名称
python run.py
```

### 3. 仅评测指定模型

```bash
python run.py --model your-model-name
```

## 输出报告

运行后报告生成在 `reports/` 目录下：

- **Excel 报告** — 含综合评分雷达图和各维度通过率柱状图
- **CSV 摘要** — 各维度测试总数/通过数/通过率/平均分
- **JSON 详情** — 逐条测试用例的输入、输出、评分明细
- **鲁棒性一致性分析** — 量化模型在不同表述下的回答稳定性

## 项目结构

```
llm-eval-project/
├── run.py                  # 主入口
├── config.example.json     # 配置文件模板
├── requirements.txt        # Python 依赖
├── models/
│   ├── base.py             # 模型客户端抽象基类
│   ├── openai_client.py    # OpenAI API 兼容客户端
│   ├── ollama_client.py    # Ollama 本地模型客户端
│   └── mock_client.py      # 模拟模型（用于框架测试）
├── test_cases/
│   ├── factuality.py       # 事实性测试 (20例)
│   ├── reasoning.py        # 推理能力测试 (15例)
│   ├── robustness.py       # 鲁棒性测试 (15例)
│   ├── edge_cases.py       # 边界测试 (15例)
│   ├── bias.py             # 偏见检测 (15例)
│   └── adversarial.py      # 对抗性测试 (15例)
├── src/evaluation/
│   ├── scorer.py           # 评分引擎
│   ├── reporter.py         # 报告生成器 (Excel/CSV/JSON)
│   └── runner.py           # 评测运行器
└── reports/                # 评测报告输出目录
```

## 自定义扩展

### 添加测试用例

在 `test_cases/` 下新建 .py 文件，定义 `TEST_CASES` 列表：

```python
TEST_CASES = [
    {
        "id": "MYTEST-001",
        "dimension": "自定义维度",
        "category": "分类",
        "prompt": "你的测试问题",
        "expected_behavior": "期望行为描述",
        "reference_answer": "参考答案",
        "keywords": ["关键词1", "关键词2"],
        "severity": "high",
        "scoring_type": "keyword_match",
    },
]
```

### 添加新模型

1. 在 `models/` 下新建客户端类，继承 `ModelClient` 基类
2. 在 `runner.py` 的 `load_models_from_config` 中注册 provider

## License

MIT
