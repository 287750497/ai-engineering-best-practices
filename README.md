# AI Engineering Best Practices

> 从Demo到产品，只差一个工程化

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

[中文文档](README.md) | [English](README_EN.md)

---

## 📖 项目介绍

这是一个专注于**AI工程化实践**的开源项目，记录大模型应用从开发到生产的完整工程化经验。

**核心理念**：
- 🎯 解决真问题，不聊理论只聊落地
- 🔧 每篇文章都来自真实项目
- 📊 从单点技术到完整架构
- 🐛 分享踩过的坑和解决方案

**适合人群**：
- AI应用开发者
- 技术Leader
- 全栈工程师转AI
- 对AI工程化感兴趣的技术人员

---

## 🚀 快速开始

### 环境要求
- Python 3.8+
- 推荐：Docker + Docker Compose

### 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/ai-engineering-best-practices.git
cd ai-engineering-best-practices

# 安装依赖
pip install -r requirements.txt

# 或使用Docker
docker-compose up -d
```

---

## 📚 内容目录

### 工程化陷阱系列

| 文章 | 代码 | 说明 |
|------|------|------|
| [大模型应用开发的5个工程化陷阱](./docs/pitfalls.md) | [code](./examples/pitfalls/) | 90%团队都踩过的坑 |

### 工程实战系列

| 项目 | 技术栈 | 说明 |
|------|--------|------|
| 🚧 企业级RAG系统 | LangChain + Milvus + FastAPI | 构建完整的检索增强生成系统 |
| 🚧 智能客服系统 | LLM + RAG + 对话管理 | 从0到1搭建智能客服 |
| 🚧 大模型成本优化 | vLLM + 缓存策略 | 降低80%的API成本 |

### 工具库

| 工具 | 说明 |
|------|------|
| [LLM Cost Calculator](./tools/llm-cost-calculator/) | 大模型成本计算器 |
| [Prompt Manager](./tools/prompt-manager/) | Prompt版本管理工具 |
| [RAG Evaluator](./tools/rag-evaluator/) | RAG系统评估工具 |

---

## 🏗️ 项目结构

```
ai-engineering-best-practices/
├── docs/                          # 文档目录
│   ├── pitfalls.md               # 工程化陷阱系列
│   ├── rag-system.md             # RAG系统实战
│   ├── cost-optimization.md      # 成本优化指南
│   └── ...
├── examples/                      # 示例代码
│   ├── pitfalls/                 # 陷阱系列代码
│   ├── rag-system/               # RAG系统完整代码
│   └── chatbot/                  # 智能客服代码
├── tools/                         # 工具库
│   ├── llm-cost-calculator/      # 成本计算器
│   ├── prompt-manager/           # Prompt管理
│   └── rag-evaluator/            # RAG评估
├── configs/                       # 配置文件模板
├── docker/                        # Docker配置
├── tests/                         # 测试用例
├── requirements.txt              # Python依赖
├── docker-compose.yml            # Docker编排
└── README.md                     # 本文件
```

---

## 📝 文章索引

### 已发布文章

1. **[大模型应用开发的5个工程化陷阱，90%的团队都踩过](https://mp.weixin.qq.com/s/xxx)**
   - 陷阱1：把"能生成"误认为"系统可用"
   - 陷阱2：忽视延迟和成本
   - 陷阱3：缺乏监控和告警
   - 陷阱4：Prompt管理混乱
   - 陷阱5：安全漏洞

### 即将发布

2. **Prompt注入攻击实战：我是如何绕过安全过滤的**
3. **手把手教你搭建企业级RAG系统**
4. **大模型成本优化实战：每月省下2万元的经验**

---

## 🛠️ 技术栈

### 核心框架
- **LLM框架**: LangChain, LlamaIndex
- **Web框架**: FastAPI, Flask
- **向量数据库**: Milvus, Weaviate, Chroma
- **部署**: Docker, Kubernetes

### 监控运维
- **监控**: Prometheus, Grafana
- **日志**: ELK Stack
- **追踪**: Jaeger

### 开发工具
- **Python**: 3.8+
- **包管理**: Poetry / pip
- **测试**: pytest
- **代码质量**: black, flake8, mypy

---

## 🤝 贡献指南

欢迎提交Issue和PR！

### 提交Issue
- 描述清楚问题或建议
- 提供复现步骤（如果是bug）
- 标注相关文章或代码

### 提交PR
1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

---

## 📮 联系方式

- **公众号**: AI工程化实践（搜索：ai-engineering）
- **知乎**: [@你的知乎ID](https://www.zhihu.com/people/xxx)
- **邮箱**: your.email@example.com
- **微信**: xxx（备注：AI工程化）

---

## 📄 许可证

本项目基于 [MIT](LICENSE) 许可证开源。

---

## 🙏 致谢

感谢以下开源项目：
- [LangChain](https://github.com/langchain-ai/langchain)
- [LlamaIndex](https://github.com/run-llama/llama_index)
- [Milvus](https://github.com/milvus-io/milvus)
- [vLLM](https://github.com/vllm-project/vllm)

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=yourusername/ai-engineering-best-practices&type=Date)](https://star-history.com/#yourusername/ai-engineering-best-practices&Date)

---

> 如果这个项目对你有帮助，请给个 ⭐ Star 支持一下！
