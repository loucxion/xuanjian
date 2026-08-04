# 玄鉴 (XuanJian) —— 易错反馈 Agent

> 基于标签错误率的反馈驱动练习增强系统：识别薄弱点 → 精准抽题 → 强化至 85% 正确率。

---

## 🎯 核心理念

**以标签为单位的反馈闭环。**

不是简单刷题，而是：收集答题 → 统计标签错误率 → 按"高错误×高相关"抽题 → 达到 85% 后通过。

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ 用户答题  │───▶│ 标签统计  │───▶│ 优先级抽题 │───▶│ 下一轮练习 │
└──────────┘    └──────────┘    └──────────┘    └──────────┘
                     │                               │
                     ▼                               ▼
              ┌──────────┐                   ┌──────────┐
              │ 饼图可视化 │                   │ 85% 判定  │
              └──────────┘                   └──────────┘
```

---

## 📊 核心算法

### 贝叶斯平滑错误率

```python
if attempts >= min_samples:
    error_rate = errors / attempts
else:
    smoothed = (errors + α × prior) / (attempts + α)
```

### 抽题优先级

```
priority = relevance × easy_score / √(attempts + 1)
```

- `relevance`: 题目标签与目标标签的 Jaccard 重叠度
- `easy_score`: 题目标签中的最高错误率
- `attempts`: 衰减因子，避免短期重复

---

## 📂 项目结构

```
src/feedback_agent/
├── main.py                       # FastAPI 入口
├── core/
│   ├── config.py                 # 85%阈值/平滑参数/时长上限
│   └── models.py                 # 5 张 ORM 表
├── api/
│   ├── schemas.py                # Pydantic 请求/响应
│   └── routes.py                 # 3 个 API 端点
└── services/
    ├── stats_service.py          # 标签统计 + 贝叶斯平滑 + 通过判定
    ├── selection_service.py      # 优先级抽题算法
    └── reporting_service.py      # 饼图数据 + 推荐标签
```

---

## 🔧 技术栈

| 层级 | 技术 |
|------|------|
| 语言 | Python 3.11 |
| Web 框架 | FastAPI + Pydantic v2 |
| 数据库 | SQLite（MVP）/ PostgreSQL |
| 可视化 | 输出饼图 JSON 数据（前端渲染） |
| 测试 | pytest + pytest-asyncio |

---

## 🚀 快速开始

```bash
pip install -r requirements.txt
cd src && uvicorn feedback_agent.main:app --reload --port 8000
```

---

## 📡 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/rounds` | 提交一轮答题结果 → 返回易错分析+推荐标签 |
| `GET` | `/api/v1/questions` | 按标签+优先级筛选下一轮题目 |
| `POST` | `/api/v1/telemetry/round-summary` | 上报轮次摘要数据 |
| `GET` | `/health` | 健康检查 |

---

## 📝 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `target_accuracy` | 0.85 | 目标正确率 |
| `smoothing_alpha` | 1.0 | 贝叶斯平滑强度 |
| `smoothing_min_samples` | 3 | 最小样本阈值 |
| `global_error_prior` | 0.2 | 全局先验错误率 |
| `max_combined_tags` | 3 | 跨标签合并上限 |
| `max_practice_duration` | 5400s | 1.5 小时上限 |

---

## 🧪 运行测试

```bash
pytest tests/ -v
```

---

## 📄 相关设计文档

- [易错反馈 Agent 设计说明](https://github.com/loucxion/jiaodian/blob/main/docs/feedback-agent-easy-error-design.md)
- [易错反馈 Agent 架构与技术选型](https://github.com/loucxion/jiaodian/blob/main/docs/feedback-agent-architecture-and-tech-stack.md)

---

## 📝 License

MIT
