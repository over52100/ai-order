# AI 点餐系统（企业级教学版）

这是一个面向“项目制学习”的完整示例，覆盖：

- Gradio 三页面：商户菜单管理 / 客户点餐 / 订单与金额看板
- 阿里云大模型调用（OpenAI 兼容方式）
- LangChain Agent + 会话记忆
- RAG（菜单知识检索）+ Chroma 向量库
- JSON 持久化（菜单、订单）
- LoRA 微调脚本（可选，适合进阶训练）

## 1. 项目结构

```text
ai-ordering-enterprise/
├─ app.py
├─ .env.example
├─ README.md
├─ data/
│  ├─ menu.json
│  └─ orders.json
├─ scripts/
│  ├─ build_vector_store.py
│  └─ train_lora.py
└─ src/
   ├─ __init__.py
   ├─ config.py
   ├─ models.py
   ├─ storage.py
   ├─ rag.py
   ├─ llm_client.py
   ├─ agent.py
   └─ service.py
```

## 2. 环境变量

复制 `.env.example` 为 `.env` 并填写：

```env
ALI_API_KEY=你的阿里云兼容API Key
ALI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
ALI_CHAT_MODEL=qwen-plus
VECTOR_DB_DIR=./data/chroma_db
MENU_FILE=./data/menu.json
ORDER_FILE=./data/orders.json
```

> 说明：本项目通过 OpenAI 兼容接口调用阿里模型，默认模型是 `qwen-plus`。

## 3. 安装

你现有环境已经有大部分依赖，补充安装：

```bash
pip install langchain-openai python-dotenv gradio pydantic pydantic-settings langchain langchain-chroma langchain-core langchain-community dashscope
```

向量检索（RAG）使用 **`DashScopeEmbeddings`**，需要单独安装 **`dashscope`**；未安装会在首次检索时报错并提示执行 `pip install dashscope`。

如需 LoRA 微调再安装：

```bash
pip install transformers peft datasets accelerate
```

## 4. 首次初始化向量库

```bash
python scripts/build_vector_store.py
```

## 5. 启动应用

```bash
python app.py
```

默认访问 `http://127.0.0.1:7860`

## 6. 功能说明

1. **菜单管理页（商户）**
   - 新增菜单项（名称、分类、价格、描述、标签、是否可售）
   - 刷新菜单表格
   - 重建向量库（让 RAG 用到最新菜单）

2. **客户点餐页**
   - 直接从下拉框选菜 + 数量加入购物车
   - 可输入偏好让 AI 推荐（Agent + RAG + 记忆）
   - 提交订单生成订单号与金额

3. **订单看板页**
   - 查看订单列表
   - 统计总营业额、订单数、客单价

## 7. 企业级思路（教学重点）

- **配置分层**：统一 `src/config.py`
- **领域模型**：Pydantic 定义菜单与订单结构
- **可替换存储层**：当前 JSON，后续可切 MySQL / Redis
- **RAG 模块化**：可替换向量库、嵌入模型
- **Agent 可扩展**：工具函数可继续加库存、优惠券、配送等
- **微调解耦**：LoRA 训练脚本独立，便于离线训练后部署

## 8. 下一步升级建议

- 接入数据库（MySQL/PostgreSQL）替换 JSON
- 增加用户体系与权限（商户后台/客户端分权）
- 接入支付与优惠券系统
- 接入日志与监控（LangSmith、Prometheus）
- Docker + CI/CD + Nginx 实现生产部署
