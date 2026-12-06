# 智能询价系统

> **FastAPI + SQLAlchemy + 混合向量检索（bge-m3 dense / sparse / ColBERT + Qdrant）** 的物料询价检索系统。
>
> 输入一句自然语言询价（如「不锈钢弯头 DN50」），系统解析规格、材质与类别，检索历史价格库并做属性加权重排，返回最匹配的物料、单价与供应商。

## 要解决的问题

采购询价场景里，同一种物料在历史记录中的写法千差万别：

```
"不锈钢弯头" + "DN50"        （结构化字段）
"304不锈钢90°弯头 DN50"      （描述里混着规格）
"弯头 不锈钢 DN-50"          （写法不规范）
```

纯关键词匹配召回率低、排序粗糙，人工核价耗时长。本项目把询价记录做多粒度向量化，用**混合检索 + 属性加权重排**提升召回与排序质量。

## 检索流程

```
用户查询："不锈钢弯头 DN50"
   │
   ├─ ① 查询解析  parse_query()
   │     正则抽取规格（DN50 / M12x50 / Z41H-16C / SCH40 …）
   │     关键词匹配材质（304 / 316 / 碳钢 …）与类别（管件 / 阀门 / 泵类 …）
   │
   ├─ ② 混合检索  hybrid_search()
   │     ├─ dense   ：bge-m3 稠密向量，1024 维
   │     ├─ sparse  ：词法权重稀疏向量，20000 维
   │     └─ colbert ：多向量表示，128 维 × 序列长度
   │     三种命名向量同存于 Qdrant 集合，按查询并行检索后融合
   │
   ├─ ③ 属性加权重排  attribute_rerank()
   │     Final = α · spec_similarity + (1-α) · desc_similarity     (α 默认 0.6)
   │     规格权重高于描述，避免长描述把不匹配的规格顶上来
   │
   └─ ④ 返回 Top-K 结果（物料名、规格、单价、厂家、供应商、匹配分）
```

## 技术栈

| 层次 | 技术选型 |
| --- | --- |
| Web 框架 | FastAPI |
| ORM | SQLAlchemy 2.0 |
| 数据库 | SQLite |
| 向量库 | Qdrant（本地/服务端） |
| 向量模型 | bge-m3（稠密 + 稀疏 + ColBERT 多向量） |
| 前端 | 原生 HTML / CSS / JavaScript 单页面 |

## 模块说明

| 模块 | 职责 | 运行依赖 |
| --- | --- | --- |
| `main.py` | FastAPI 入口、CORS、静态资源、启动时初始化向量服务 | 核心依赖 |
| `routes.py` | REST 接口、查询解析、关键词打分（无模型时的兜底链路） | 核心依赖 |
| `database.py` | ORM 模型 `inquiry_records`、示例数据初始化 | 核心依赖 |
| `static/index.html` | 单页面前端（搜索框 + 结果表格） | 核心依赖 |
| `dense_searcher.py` | Qdrant 集合初始化、bge-m3 编码、`dense / keyword / hybrid` 检索、批量写入 | 向量依赖 |
| `attribute_reranker.py` | 属性加权重排（规格相似度与描述相似度加权） | 向量依赖 |
| `rebuild_index_fast.py` | 批量编码重建向量索引（`BATCH_SIZE=64`） | 向量依赖 |
| `utils.py` | 通用工具：`@timeit` 计时装饰器 | — |

## 快速开始（零模型依赖）

不装向量模型也能跑通完整查询链路，此时走 `routes.py` 中的关键词打分兜底逻辑：

```bash
pip install -r requirements.txt
python main.py
# 访问 http://127.0.0.1:8081
# 接口文档 http://127.0.0.1:8081/docs
```

首次请求会自动建库并写入 15 条示例数据（管件、紧固件、泵类、阀门、管材、轴承、电缆等类别）。

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/search/intelligent` | 智能检索，入参 `{"query": "不锈钢弯头 DN50"}` |
| GET | `/api/records` | 记录列表，支持 `category`、`keyword` 过滤 |
| GET | `/api/categories` | 全部分类 |
| GET | `/api/health` | 健康检查 |

## 启用向量检索（可选）

```bash
pip install -r requirements-vector.txt
```

准备 bge-m3 模型与 Qdrant 存储后，通过环境变量配置：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DEVICE` | `cuda:0` | 推理设备 |
| `EMBED_MODEL_PATH` | `./bge-m3` | bge-m3 模型目录 |
| `QDRANT_PATH` | 空 | Qdrant 本地存储路径，为空则连服务端 |
| `ATTR_ALPHA` | `0.6` | 规格相似度在重排中的权重 |
| `DATABASE_URL` | `sqlite:///./inquiry.db` | 元数据库 |

```bash
python rebuild_index_fast.py   # 批量编码、重建向量索引
python main.py
```

## 说明

- 本仓库是工程代码的**整理版**：出于数据合规考虑，未包含原始价格数据（来自第三方采购平台，仅本地使用）与向量索引文件；`init_sample_data()` 提供 15 条示例数据，可直接跑通查询链路。
- 向量服务封装（`vector_service.py`）未随包提供，启动日志出现 `Failed to init vector service` 属预期，不影响关键词检索链路。
- `utils.py` 为整理仓库时按 `@timeit` 调用点补全的最小实现。
- 本地启动脚本 `start.bat` 含本机 Python 绝对路径，未纳入仓库。
