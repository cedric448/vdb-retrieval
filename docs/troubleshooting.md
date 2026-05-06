# Troubleshooting 故障排查

## 常见问题

### 1. VDB 连接失败

**现象**: `ConnectionError` 或 `timeout`

**排查步骤**:
- 确认 VDB 实例地址和端口正确（默认内网地址）
- 确认网络可达：`ping <vdb-ip>` 或 `telnet <vdb-ip> 80`
- 检查 `config.py` 中的 `VDB_URL`、`VDB_USERNAME`、`VDB_KEY` 是否正确
- 确认 VDB 实例状态为"运行中"

**解决**:
```python
# 验证连接
import tcvectordb
from tcvectordb.model.enum import ReadConsistency
client = tcvectordb.RPCVectorDBClient(
    url="http://<your-ip>",
    username="root",
    key="<your-key>",
    read_consistency=ReadConsistency.EVENTUAL_CONSISTENCY,
    timeout=30,
)
print(client.list_databases())  # 应返回数据库列表
```

### 2. Embedding API 认证失败 (401)

**现象**: `TencentCloudSDKException` 或 `invalid_api_key`

**原因**: 混元 Embedding 使用腾讯云 AK/SK 认证，不是 TokenHub 的 API Key

**解决**:
- 确认 `config.py` 中 `TENCENTCLOUD_SECRET_ID` 和 `TENCENTCLOUD_SECRET_KEY` 正确
- 确认 AK/SK 有调用混元 API 的权限
- 验证方式：
```python
from tencentcloud.common import credential
from tencentcloud.hunyuan.v20230901 import hunyuan_client, models
import json

cred = credential.Credential("<SecretId>", "<SecretKey>")
# ... (参见 src/vdb_engine.py 中的初始化代码)
```

### 3. 创建集合报错 `replicanum must between 1 and 29`

**现象**: `ServerInternalError: replicanum must between 1 and 29, but current is 0`

**原因**: 腾讯云 VDB 要求 replicas >= 1

**解决**: 确保 `create_collection_if_not_exists` 中 `replicas=1`

### 4. 搜索无结果

**可能原因**:
1. 数据还未导入 —— 运行 `python3 src/import_docs.py`
2. 集合为空 —— 确认导入脚本输出 `[OK]`
3. filter 条件过严 —— 去掉 `content_type` 过滤再试
4. 向量索引未构建完成 —— VDB 在数据写入后需要短暂时间构建索引

**验证**:
```python
from src.vdb_engine import get_engine
engine = get_engine()
# 查看集合中有多少文档
res = engine.vdb_client.query(
    database_name="doc_search",
    collection_name="documents",
    limit=10,
)
print(f"Found {len(res)} documents")
```

### 5. Embedding 调用报错 `参数 Input 取值类型错误`

**原因**: 混元 GetEmbedding 接口 Input 参数类型为 string，不是 object/list

**正确用法**:
```python
params = {"Input": "你的文本"}  # 直接传字符串
# 不是: {"Input": {"InputList": ["文本"]}}
```

### 6. pip 安装失败

**现象**: `pip: command not found`

**解决**: 使用 `pip3` 代替 `pip`：
```bash
pip3 install tcvectordb openai tencentcloud-sdk-python
```

### 7. 导入脚本找不到 Archive 目录

**解决**: 指定绝对路径：
```bash
python3 src/import_docs.py /root/vdb/Archive
```

## 性能注意事项

- 混元 Embedding API 不支持原生批量调用，当前实现为逐条请求
- 大批量导入时建议控制并发，避免 API 限流
- VDB 搜索延迟通常 < 100ms，但首次查询可能因索引加载略慢
