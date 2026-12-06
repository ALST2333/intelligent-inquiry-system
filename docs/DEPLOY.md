# 智能询价系统 - 部署文档

## 一、系统概述

智能询价系统是一个基于向量检索的物料价格查询系统，支持百万级价格记录的导入、多维度混合检索及多级精排，最终输出精准匹配结果。

### 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端框架 | FastAPI | 高性能Web框架 |
| 关系数据库 | SQLite | 存储物料基础数据 |
| 向量数据库 | Qdrant | 存储Dense+Sparse+ColBERT向量 |
| 嵌入模型 | BAAI/bge-m3 | 生成稠密+稀疏+ColBERT向量 |
| 精排模型 | BAAI/bge-reranker-v2-m3 | Cross-Encoder精排 |
| LLM服务 | Ollama / qwen2.5-coder | 查询解析与名称标准化 |
| 设备 | CUDA / RTX 5060 | GPU加速推理 |

### 系统架构

```
用户输入 → LLM解析 → 名称标准化 → Dense检索 → 混合排序 → Cross-Encoder精排 → 属性加权 → 返回结果
                              ↓              ↓              ↓
                         Qdrant向量库    dense+sparse    bge-reranker
```

---

## 二、环境要求

### 硬件要求
- **GPU**: NVIDIA RTX 5060（8GB显存）或以上
- **内存**: 32GB及以上
- **磁盘**: 至少10GB可用空间（模型+数据）

### 软件要求
- **操作系统**: Windows 10/11 或 Linux
- **Python**: 3.10+
- **CUDA**: 11.8+
- **Ollama**: 0.1.20+（可选，用于查询解析）

---

## 三、安装部署

### 3.1 项目目录结构

```
backend_py/
├── main.py                    # 主程序入口
├── .env                       # 配置文件
├── requirements.txt           # 依赖列表
├── start.bat                  # Windows启动脚本
├── download_model.py          # 模型下载脚本
├── bge-m3/                    # 嵌入模型目录
├── bge-reranker-v2-m3/        # 精排模型目录
├── qdrant_data/               # Qdrant本地存储
├── xunjia_new.db              # SQLite数据库
└── ...
```

### 3.2 安装依赖

```bash
cd backend_py
pip install -r requirements.txt --no-warn-script-location
```

### 3.3 模型下载

#### 方式一：自动下载（需访问HuggingFace）

```bash
python download_model.py
```

#### 方式二：手动下载

1. 下载 BAAI/bge-m3 模型到 `./bge-m3/` 目录：
   - https://huggingface.co/BAAI/bge-m3

2. 下载 BAAI/bge-reranker-v2-m3 模型到 `./bge-reranker-v2-m3/` 目录：
   - https://huggingface.co/BAAI/bge-reranker-v2-m3

必要文件列表：
- `config.json`
- `pytorch_model.bin` 或 `model.safetensors`
- `tokenizer.json` 和 `tokenizer_config.json`
- `vocab.txt` 或 `sentencepiece.bpe.model`

#### 方式三：使用本地TF-IDF嵌入（无需下载）

系统内置本地TF-IDF嵌入方案，当模型文件不存在时自动启用，无需额外下载。

### 3.4 启动Ollama（可选）

```bash
# 安装Ollama（如未安装）
# 下载地址：https://ollama.com/

# 拉取模型
ollama pull qwen2.5-coder:7b-instruct-q4_K_M

# 启动服务
ollama serve
```

### 3.5 启动服务

#### 方式一：启动脚本（推荐）

双击运行 `start.bat`

#### 方式二：命令行启动

```bash
python main.py
```

启动成功后访问：
- **服务地址**: http://localhost:8081
- **API文档**: http://localhost:8081/docs

---

## 四、配置说明

### 4.1 核心配置（.env）

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | `sqlite:///./xunjia_new.db` | 数据库连接地址 |
| `QDRANT_PATH` | `./qdrant_data` | Qdrant本地存储路径 |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama服务地址 |
| `LLM_MODEL` | `qwen2.5-coder:7b-instruct-q4_K_M` | LLM模型名称 |
| `EMBED_MODEL_PATH` | `./bge-m3` | 嵌入模型路径 |
| `RERANKER_MODEL_PATH` | `./bge-reranker-v2-m3` | 精排模型路径 |
| `DEVICE` | `cuda:0` | 运行设备（cuda:0/cpu） |

### 4.2 检索参数

| 配置项 | 默认值 | 推荐值 | 说明 |
|--------|--------|--------|------|
| `HYBRID_ALPHA` | `0.5` | `0.4~0.6` | 混合排序中dense权重 |
| `ATTR_ALPHA` | `0.6` | `0.5~0.7` | 属性重排中spec权重 |
| `DENSE_TOP_K` | `100` | `50~200` | 初步检索数量 |
| `RERANK_TOP_K` | `20` | `10~30` | 精排后数量 |
| `FINAL_TOP_K` | `10` | `5~20` | 最终返回数量 |

### 4.3 性能参数

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `BATCH_SIZE` | `500` | 批量导入每批数量 |
| `CACHE_MAXSIZE` | `512` | 查询缓存最大数量 |
| `CACHE_TTL` | `3600` | 缓存过期时间（秒） |

---

## 五、API接口

### 5.1 智能搜索

**接口**: `POST /api/search/intelligent`

**请求体**:
```json
{
  "query": "不锈钢弯头 DN50"
}
```

**响应**:
```json
{
  "results": [
    {
      "id": 1,
      "code": "物料编码",
      "source": "数据来源",
      "part_name": "物料名称",
      "specification": "规格型号",
      "description": "描述/材质",
      "unit": "单位",
      "unit_text": "单位文本",
      "unit_price": "单价",
      "factory": "厂家",
      "supplier": "供应商",
      "order_no": "订单号",
      "contract": "合同号",
      "contract_date": "合同日期",
      "classification": "分类",
      "score": 0.95
    }
  ],
  "parsed_query": {
    "Name": "弯头",
    "Specification": "DN50",
    "Description": "不锈钢"
  },
  "normalized_name": "弯头"
}
```

### 5.2 导入数据

**接口**: `POST /api/parts/import`

**请求**: `multipart/form-data`

| 字段 | 类型 | 说明 |
|------|------|------|
| `file` | File | CSV或Excel文件 |

**支持字段**:
- Code, Source, Name, Specification, Description
- Unit, UnitText, UnitPrice, Factory, Supplier
- OrderNo, Contract, ContractDate, Classification

### 5.3 零件列表

**接口**: `GET /api/parts`

**查询参数**:
- `skip`: 偏移量（默认0）
- `limit`: 返回数量（默认100）

---

## 六、检索流程详解

### Step 1: 查询解析（LLM）

使用Ollama/qwen2.5-coder将自然语言解析为结构化JSON：
```json
{"Name": "核心名称", "Specification": "规格型号", "Description": "材质描述"}
```

### Step 2: 名称标准化（LLM）

提取最本质的核心词，剥离修饰词：
- 输入：法兰闸阀 → 输出：闸阀
- 输入：304不锈钢弯头 → 输出：弯头

### Step 3: 初步检索（Dense Search）

使用标准化名称对Dense向量进行检索，返回Top-100候选。

### Step 4: 混合排序（Hybrid Fusion）

融合Dense和Sparse相似度：
```
Score = α * dense_score + (1-α) * sparse_score
```
其中 α 默认为0.5。

### Step 5: 交叉编码器精排（Rerank）

使用bge-reranker-v2-m3进行Cross-Encoder精排，返回Top-20。

### Step 6: 属性加权重排（Attribute Rerank）

计算规格和描述的向量相似度：
```
Final_Score = α * spec_similarity + (1-α) * desc_similarity
```
其中 α 默认为0.6。

### Step 7: 结果输出

返回Top-10完整字段信息。

### Step 8 & 9: 耗时统计与异常处理

- 每个阶段打印执行耗时
- 模型调用、空值、连接异常均有降级处理

---

## 七、性能优化

### 7.1 批量导入
- 使用SQLAlchemy `bulk_insert_mappings` 批量写入
- Qdrant `batch_upsert` 批量向量插入
- 默认每批500条，可通过`BATCH_SIZE`调整

### 7.2 缓存机制
- 查询结果缓存（TTL=3600秒）
- 减少重复计算，提升高频查询响应速度

### 7.3 GPU加速
- 支持CUDA加速（需配置`DEVICE=cuda:0`）
- 模型推理自动使用GPU

### 7.4 降级策略
- 嵌入模型加载失败 → 本地TF-IDF嵌入
- 精排模型加载失败 → 余弦相似度降级
- Ollama不可用 → 简单关键词提取降级

---

## 八、常见问题

### Q1: 端口8081被占用？
```bash
# 查找占用进程
netstat -ano | findstr ":8081"

# 终止进程
taskkill /F /PID <进程ID>
```

### Q2: 模型加载失败？
- 检查模型文件是否完整
- 确认CUDA是否可用
- 系统会自动降级到TF-IDF方案

### Q3: 搜索结果不准确？
- 确认bge-m3模型已正确下载
- 启动Ollama服务提升查询解析精度
- 调整`HYBRID_ALPHA`和`ATTR_ALPHA`参数

### Q4: 如何处理百万级数据？
- 使用批量导入接口
- 确保内存足够（建议32GB以上）
- 调整`BATCH_SIZE`参数优化导入速度

---

## 九、联系与支持

如有问题，请检查服务日志获取详细错误信息。
