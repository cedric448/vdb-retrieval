# 使用文档

## 1. 环境准备

### 安装依赖

```bash
pip3 install tcvectordb openai tencentcloud-sdk-python python-dotenv
```

### 配置

编辑 `src/config.py`，填入你的配置信息：

```python
# 腾讯云向量数据库
VDB_URL = "http://<your-vdb-ip>"
VDB_USERNAME = "root"
VDB_KEY = "<your-vdb-key>"

# 腾讯云 AK/SK（用于混元 Embedding）
TENCENTCLOUD_SECRET_ID = "<your-secret-id>"
TENCENTCLOUD_SECRET_KEY = "<your-secret-key>"
```

## 2. 核心 API

### 初始化引擎

```python
from src.vdb_engine import get_engine

engine = get_engine()  # 单例模式，首次调用自动创建数据库和集合
```

### 插入文档

```python
from src.vdb_engine import insert

result = insert(
    doc_id="47356697",
    summary="Barclays Capital maintains 1-Overweight rating...",
    summary_zh="Barclays Capital 维持 1-Overweight 评级...",
    events=[
        {"description": "Barclays maintained 1-Overweight rating..."},
        {"description": "EPS estimates unchanged at US$1.25..."},
    ],
    events_zh=[
        {"description": "Barclays 维持 1-Overweight 评级..."},
        {"description": "EPS 预测维持 1.25 美元..."},
    ],
    source_file="Archive/47356697/hybrid_auto/47356697.md",
)
print(result)  # {"inserted": 3}
```

### 更新文档

```python
from src.vdb_engine import update

result = update(
    doc_id="47356697",
    summary="Updated summary text...",
    summary_zh="更新后的摘要...",
    events=[{"description": "New event..."}],
    events_zh=[{"description": "新事件..."}],
)
print(result)  # {"updated": True, "inserted": 2}
```

### 语义搜索

```python
from src.vdb_engine import search

# 基础搜索
results = search("半导体公司评级目标价", top_k=5)

# 按类型过滤（仅搜索事件）
results = search("insider trading CFO sold shares", top_k=3, content_type="event")

# 结果格式
for r in results:
    print(f"[{r['content_type']}] score={r['score']:.4f}")
    print(f"  doc_id: {r['doc_id']}")
    print(f"  text: {r['text']}")
    print(f"  text_zh: {r['text_zh']}")
```

## 3. 批量导入

将文档放入 `Archive/` 目录，每个文档一个子文件夹，包含 `.json` 和 `.md` 文件：

```
Archive/
├── 47311186/
│   └── hybrid_auto/
│       ├── 47311186.json    # summary + events
│       └── 47311186.md      # 原始文档
└── 47356697/
    └── hybrid_auto/
        ├── 47356697.json
        └── 47356697.md
```

JSON 格式要求：

```json
{
  "summary": "English summary...",
  "summary-zh": "中文摘要...",
  "events": [{"description": "Event 1..."}, {"description": "Event 2..."}],
  "events-zh": [{"description": "事件1..."}, {"description": "事件2..."}]
}
```

运行导入：

```bash
cd /root/vdb
python3 src/import_docs.py
# 或指定目录
python3 src/import_docs.py /path/to/your/archive
```

## 4. 作为 LLM Tool 使用

```python
from src.vdb_engine import search

def tool_search_documents(query: str, top_k: int = 5) -> str:
    """供 LLM function calling 使用的文档搜索工具"""
    results = search(query, top_k=top_k)
    return json.dumps(results, ensure_ascii=False, indent=2)
```
