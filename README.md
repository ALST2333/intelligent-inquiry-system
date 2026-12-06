# 智能询价系统

> **FastAPI + SQLAlchemy + Qdrant + bge-m3 + bge-reranker** 构建的企业询价系统。
>
> 管理供应商、物料、询价单、报价单四类主数据，并提供一条 **9 步检索流水线**，把一句自然语言询价（如「304 不锈钢弯头 DN50」）映射到历史物料与价格记录。

## 业务背景

采购询价时，同一个物料在历史记录里的写法千差万别：

```
「不锈钢弯头」+「DN50」            ← 结构化字段
「304不锈钢90°弯头 DN50」          ← 描述里混着规格
「弯头 不锈钢 DN-50」              ← 写法不规范
```

纯关键词匹配召回率低、排序粗，人工核价耗时长。本系统把物料做完备的多粒度向量化，再用「检索 → 融合 → 精排 → 属性重排」四级排序把候选收敛到 10 条。

## 检索流水线（核心）

`vector_service.search_parts()` 串联 9 个步骤，每步都有耗时统计：

| 步骤 | 环节 | 实现 | 参数 |
| --- | --- | --- | --- |
| 1 | 查询解析 | `query_parser.parse_query()`：调用本地 **Ollama**（qwen2.5-coder）把自然语言拆成 Name / Specification / Description | — |
| 2 | 名称标准化 | `query_parser.normalize_name()`：LLM 提取核心词，失败时回退正则归一化 | — |
| 3 | 粗排召回 | `dense_searcher.dense_search()`：bge-m3 稠密向量在 Qdrant 中检索 | `DENSE_TOP_K=100` |
| 4 | 混合融合 | `hybrid_fusion.hybrid_fusion()`：稠密分与稀疏词法分加权融合 | `HYBRID_ALPHA=0.5` |
| 5 | 交叉编码精排 | `reranker.cross_encoder_rerank()`：**bge-reranker-v2-m3** CrossEncoder 对 query-候选对逐条打分 | `RERANK_TOP_K=20` |
| 6 | 属性加权重排 | `attribute_reranker.attribute_rerank()`：`Final = α·spec_sim + (1-α)·desc_sim` | `ATTR_ALPHA=0.6` |
| 7 | 结果输出 | 补全物料字段（单价、厂家、供应商） | `FINAL_TOP_K=10` |
| 8 | 缓存 | `utils.SimpleCache`，按 query 的 md5 做 TTL 缓存 | `CACHE_TTL=3600` |
| 9 | 异常兜底 | 模型/向量库不可用时降级，不阻塞主流程 | — |

**向量化细节**（`dense_searcher.py`）：同一个 Qdrant 集合里并存三种命名向量，一次写入三路召回：

| 向量 | 维度 | 作用 |
| --- | --- | --- |
| dense | 1024 | 语义相似（bge-m3） |
| sparse | 20000 | 词法权重，处理型号、规格这类精确词 |
| colbert | 128 × seq_len | 多向量细粒度匹配 |

## 主要功能

- **主数据管理**：供应商、物料、询价单、报价单的完整 CRUD（含编码自动生成、状态流转）
- **智能检索**：`POST /api/search/intelligent`
- **批量导入**：CSV / Excel 导入物料与供应商，自动识别分隔符（`;` `,` `\t`），支持 xlsx / xls
- **模板下载**：一键导出 CSV 导入模板
- **查询缓存**：同一 query 命中缓存直接返回，跳过整条流水线
- **单页面前端**：`static/index.html` 提供搜索与结果展示

## 技术栈

| 层次 | 技术选型 |
| --- | --- |
| Web 框架 | FastAPI 0.115 |
| ORM / 数据库 | SQLAlchemy 2.0 + SQLite |
| 向量库 | Qdrant（本地持久化或服务端） |
| 向量模型 | BAAI/bge-m3（dense + sparse + ColBERT） |
| 重排模型 | BAAI/bge-reranker-v2-m3（CrossEncoder） |
| 本地 LLM | Ollama + qwen2.5-coder（查询解析） |
| 前端 | 原生 HTML / CSS / JavaScript |

## 数据模型

| 表 | 说明 |
| --- | --- |
| `supplier` | 供应商：编码、名称、联系人、联系方式、地址 |
| `part` | 物料：编码、名称、规格型号、描述、分类、单位、单价、厂家、供应商 |
| `inquiry` | 询价单：编码、物料、数量、状态、期限 |
| `quotation` | 报价单：编码、关联询价单、供应商、单价、交期、有效期 |

## 目录结构

```
inquiry-system/
├── main.py                 # FastAPI 入口、静态资源、启动时初始化向量服务
├── routes.py               # 28 个 REST 接口（CRUD / 检索 / 导入）
├── models.py               # SQLAlchemy 模型：Supplier / Part / Inquiry / Quotation
├── schemas.py              # Pydantic 请求响应模型
├── crud.py                 # 数据访问层，含编码自动生成
├── database.py             # 引擎与会话
├── csv_service.py          # CSV / Excel 解析与导入、模板生成
├── query_parser.py         # Step 1-2：Ollama 查询解析 + 正则兜底
├── dense_searcher.py       # Step 3：bge-m3 三路向量 + Qdrant 检索
├── hybrid_fusion.py        # Step 4：稠密/稀疏分数融合
├── reranker.py             # Step 5：bge-reranker CrossEncoder 精排
├── attribute_reranker.py   # Step 6：属性加权重排
├── vector_service.py       # 检索流水线编排 + 缓存
├── local_embedding.py      # 轻量本地 embedding 实现（无 GPU 时的降级方案）
├── utils.py                # 计时装饰器、TTL 缓存、键与哈希工具
├── rebuild_index.py        # 建索引（逐条）
├── rebuild_index_fast.py   # 建索引（批量编码，推荐）
├── download_bge_m3.py      # bge-m3 模型下载脚本（hf-mirror 镜像）
├── start.bat               # Windows 一键启动
├── requirements.txt
├── .env.example
├── data/
│   └── demo_parts.csv      # 示例物料数据（脱敏）
├── docs/
│   ├── DEPLOY.md           # 部署文档：环境、模型、索引、常见问题
│   └── TEST_REPORT.md      # 测试报告：52,931 条记录下的功能与性能测试
├── tests/                  # 验证脚本
│   ├── test_system.py      # 端到端业务流程
│   ├── test_search.py      # 检索接口
│   ├── test_server.py      # 服务可用性
│   ├── test_model.py       # 模型加载
│   ├── test_model2.py
│   └── test_bge_m3.py      # bge-m3 编码
├── static/
│   └── index.html          # 内置单页前端（由 FastAPI 直接托管）
└── frontend/               # Vue 3 前后端分离前端
    ├── package.json
    ├── vite.config.js      # 开发代理 /api → localhost:8081
    └── src/
        ├── App.vue
        ├── main.js
        ├── router/index.js
        ├── api/index.js
        └── views/          # Parts / Suppliers / Inquiries / Quotations
```

## 前端

仓库内提供两套前端，按需选用：

| 前端 | 形态 | 说明 |
| --- | --- | --- |
| `static/index.html` | 内置单页 | 由 FastAPI 直接托管，零构建依赖，开箱即用 |
| `frontend/` | Vue 3 SPA | Vue 3 + Vue Router + Element Plus + Axios，含物料 / 供应商 / 询价 / 报价四个管理页 |

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173，/api 自动代理到后端 8081
npm run build    # 生产构建，产物在 dist/
```

## 快速开始

```bash
# 1. 安装依赖
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# 2. 配置
copy .env.example .env          # 无 GPU 时把 DEVICE 改成 cpu

# 3. 准备模型（bge-m3 约 2.2 GB）
python download_bge_m3.py
# bge-reranker-v2-m3 需另外下载到 RERANKER_MODEL_PATH 指定的目录

# 4. 启动
python main.py
# 访问 http://127.0.0.1:8081        接口文档 http://127.0.0.1:8081/docs
```

Windows 下也可以直接双击 `start.bat`：脚本会自动释放被占用的 8081 端口并检查 Python 环境。

### 导入示例数据并建立索引

```bash
# 通过接口导入示例物料（也可在前端页面上传）
curl -X POST http://127.0.0.1:8081/api/parts/import -F "file=@data/demo_parts.csv"

# 建立向量索引
python rebuild_index_fast.py
```

## 接口一览

| 资源 | 接口 |
| --- | --- |
| 供应商 | `GET/POST /api/suppliers`、`GET/PUT/DELETE /api/suppliers/{id}`、`POST /api/suppliers/import`、`GET /api/suppliers/import/template` |
| 物料 | `GET/POST /api/parts`、`GET/PUT/DELETE /api/parts/{id}`、`POST /api/parts/import`、`GET /api/parts/import/template` |
| 询价单 | `GET/POST /api/inquiries`、`GET/PUT/DELETE /api/inquiries/{id}`、`GET /api/inquiries/status/{status}` |
| 报价单 | `GET/POST /api/quotations`、`GET/PUT/DELETE /api/quotations/{id}`、`GET /api/quotations/inquiry/{id}`、`GET /api/quotations/supplier/{id}` |
| 智能检索 | `POST /api/search/intelligent` |

请求示例：

```json
POST /api/search/intelligent
{ "query": "304 不锈钢弯头 DN50" }
```

## 环境变量

见 [`.env.example`](.env.example)，关键项：

| 变量 | 说明 |
| --- | --- |
| `DATABASE_URL` | 元数据库连接串（默认 SQLite） |
| `QDRANT_PATH` | Qdrant 本地持久化目录 |
| `EMBED_MODEL_PATH` / `RERANKER_MODEL_PATH` | bge-m3 / bge-reranker 模型目录 |
| `DEVICE` | `cuda:0` 或 `cpu` |
| `DENSE_TOP_K` / `RERANK_TOP_K` / `FINAL_TOP_K` | 三阶段候选数量 |
| `HYBRID_ALPHA` / `ATTR_ALPHA` | 融合权重与属性重排权重 |

## 文档与测试

- [`docs/DEPLOY.md`](docs/DEPLOY.md) —— 部署说明：运行环境、模型准备、索引构建、参数调优与常见问题
- [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) —— 在 52,931 条零件记录上的功能与性能测试报告
- `tests/` —— 端到端流程、检索接口、模型加载、bge-m3 编码等验证脚本，按需单独运行

## 说明

- 本仓库**不包含原始业务数据**：历史价格数据来自第三方采购平台，属于第三方商业数据，仅本地使用；`data/demo_parts.csv` 是脱敏后的示例数据（P001–P00x），足够跑通导入与检索链路。
- 模型文件与向量索引（`bge-m3/`、`bge-reranker-v2-m3/`、`qdrant_data/`）体积大且可重建，已列入 `.gitignore`。
- 未配置 Qdrant / 模型时，服务仍可启动，主数据 CRUD 接口正常工作，仅智能检索不可用。
