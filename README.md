# VDB Retrieval

基于腾讯云向量数据库的文档语义搜索引擎，支持文档的插入、更新和语义检索，供 LLM 使用。

## 功能特性

- **语义搜索**: 基于混元 Embedding (1024维) 的向量相似度检索
- **中英文双语**: 同时存储中英文内容，搜索时自动匹配
- **结构化存储**: 分离 summary 和 events，支持按类型过滤
- **简洁 API**: 三个核心函数 `insert()` / `update()` / `search()`

## 项目结构

```
vdb-retrieval/
├── src/
│   ├── __init__.py        # 包入口
│   ├── config.py          # 配置文件
│   ├── vdb_engine.py      # 核心引擎（insert/update/search）
│   └── import_docs.py     # 批量导入脚本
├── docs/
│   ├── design.md          # 设计文档
│   ├── usage.md           # 使用文档
│   └── troubleshooting.md # 故障排查
├── Archive/               # 源文档数据
│   ├── 47311186/
│   └── 47356697/
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip3 install tcvectordb openai tencentcloud-sdk-python python-dotenv
```

### 2. 配置

编辑 `src/config.py`，填入你的腾讯云 VDB 和 AK/SK 信息。

### 3. 导入数据

```bash
python3 src/import_docs.py
```

### 4. 搜索

```python
from src.vdb_engine import search

results = search("半导体公司评级目标价", top_k=5)
for r in results:
    print(f"[{r['content_type']}] score={r['score']:.4f} | {r['text_zh'][:80]}")
```

## 核心 API

| 函数 | 说明 |
|------|------|
| `insert(doc_id, summary, events, ...)` | 插入新文档 |
| `update(doc_id, summary, events, ...)` | 更新已有文档 |
| `search(query, top_k=5, content_type=None)` | 语义搜索 |

## 技术栈

- **向量数据库**: 腾讯云 VDB (gRPC)
- **Embedding**: 腾讯混元 hunyuan-embedding (1024维, COSINE)
- **索引**: HNSW (M=16, efConstruction=200)
- **认证**: 腾讯云 AK/SK

## 文档

- [设计文档](docs/design.md)
- [使用文档](docs/usage.md)
- [故障排查](docs/troubleshooting.md)
