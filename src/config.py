"""VDB 搜索引擎配置

敏感信息从环境变量读取，也可创建 .env 文件配置。
"""

import os

# 腾讯云向量数据库配置
VDB_URL = os.getenv("VDB_URL", "http://172.21.128.69")
VDB_USERNAME = os.getenv("VDB_USERNAME", "root")
VDB_KEY = os.getenv("VDB_KEY", "")
VDB_DATABASE = os.getenv("VDB_DATABASE", "doc_search")
VDB_COLLECTION = os.getenv("VDB_COLLECTION", "documents")

# 腾讯云 AK/SK（用于混元 Embedding）
TENCENTCLOUD_SECRET_ID = os.getenv("TENCENTCLOUD_SECRET_ID", "")
TENCENTCLOUD_SECRET_KEY = os.getenv("TENCENTCLOUD_SECRET_KEY", "")

# Embedding 配置
EMBEDDING_DIMENSION = 1024

# LLM 配置
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "kimi-k2.5")
