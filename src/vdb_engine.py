"""VDB 文档搜索引擎 SDK

提供 insert / update / search 三个核心接口，基于腾讯云向量数据库 + 混元 Embedding。
"""

import json
import os
from typing import Optional

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

import tcvectordb
from tcvectordb.model.enum import FieldType, IndexType, MetricType, ReadConsistency
from tcvectordb.model.index import Index, VectorIndex, FilterIndex, HNSWParams
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.hunyuan.v20230901 import hunyuan_client, models

from config import (
    VDB_URL, VDB_USERNAME, VDB_KEY, VDB_DATABASE, VDB_COLLECTION,
    TENCENTCLOUD_SECRET_ID, TENCENTCLOUD_SECRET_KEY, EMBEDDING_DIMENSION,
)


class DocSearchEngine:
    """文档搜索引擎，基于腾讯云 VDB + 混元 Embedding"""

    def __init__(self):
        # 初始化 VDB 客户端
        self.vdb_client = tcvectordb.RPCVectorDBClient(
            url=VDB_URL,
            username=VDB_USERNAME,
            key=VDB_KEY,
            read_consistency=ReadConsistency.EVENTUAL_CONSISTENCY,
            timeout=30,
        )
        # 初始化混元 Embedding 客户端（通过 AK/SK）
        cred = credential.Credential(TENCENTCLOUD_SECRET_ID, TENCENTCLOUD_SECRET_KEY)
        http_profile = HttpProfile()
        http_profile.endpoint = "hunyuan.tencentcloudapi.com"
        client_profile = ClientProfile()
        client_profile.httpProfile = http_profile
        self.hunyuan_client = hunyuan_client.HunyuanClient(cred, "", client_profile)

        # 确保数据库和集合存在
        self._ensure_collection()

    def _ensure_collection(self):
        """确保数据库和集合存在，不存在则创建"""
        try:
            self.vdb_client.create_database(database_name=VDB_DATABASE)
        except Exception:
            pass  # 已存在

        self.vdb_client.create_collection_if_not_exists(
            database_name=VDB_DATABASE,
            collection_name=VDB_COLLECTION,
            shard=1,
            replicas=1,
            indexes=[
                FilterIndex(name='id', field_type=FieldType.String, index_type=IndexType.PRIMARY_KEY),
                VectorIndex(
                    name='vector',
                    field_type=FieldType.Vector,
                    index_type=IndexType.HNSW,
                    dimension=EMBEDDING_DIMENSION,
                    metric_type=MetricType.COSINE,
                    params=HNSWParams(m=16, efconstruction=200),
                ),
                FilterIndex(name='doc_id', field_type=FieldType.String, index_type=IndexType.FILTER),
                FilterIndex(name='content_type', field_type=FieldType.String, index_type=IndexType.FILTER),
                FilterIndex(name='text', field_type=FieldType.String, index_type=IndexType.FILTER),
                FilterIndex(name='text_zh', field_type=FieldType.String, index_type=IndexType.FILTER),
                FilterIndex(name='source_file', field_type=FieldType.String, index_type=IndexType.FILTER),
            ],
        )

    def _get_embedding(self, text: str) -> list[float]:
        """获取单个文本的 embedding 向量"""
        req = models.GetEmbeddingRequest()
        req.from_json_string(json.dumps({"Input": text}))
        resp = self.hunyuan_client.GetEmbedding(req)
        data = json.loads(resp.to_json_string())
        return data["Data"][0]["Embedding"]

    def _get_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """逐条获取 embedding 向量"""
        if not texts:
            return []
        return [self._get_embedding(t) for t in texts]

    def insert(
        self,
        doc_id: str,
        summary: str,
        summary_zh: str = "",
        events: list[dict] = None,
        events_zh: list[dict] = None,
        source_file: str = "",
    ) -> dict:
        """插入新文档到向量数据库

        Args:
            doc_id: 文档唯一标识
            summary: 英文 summary
            summary_zh: 中文 summary
            events: 事件列表，每个元素 {"description": "..."}
            events_zh: 中文事件列表
            source_file: 源文件路径

        Returns:
            {"inserted": N} 插入的记录数
        """
        events = events or []
        events_zh = events_zh or []

        # 准备所有需要 embedding 的文本
        texts_to_embed = []
        doc_metas = []

        # summary 记录
        texts_to_embed.append(summary)
        doc_metas.append({
            "id": f"{doc_id}_summary",
            "doc_id": doc_id,
            "content_type": "summary",
            "text": summary,
            "text_zh": summary_zh,
            "source_file": source_file,
        })

        # events 记录
        for idx, event in enumerate(events):
            desc = event.get("description", "")
            desc_zh = events_zh[idx].get("description", "") if idx < len(events_zh) else ""
            texts_to_embed.append(desc)
            doc_metas.append({
                "id": f"{doc_id}_event_{idx}",
                "doc_id": doc_id,
                "content_type": "event",
                "text": desc,
                "text_zh": desc_zh,
                "source_file": source_file,
            })

        # 批量获取 embedding
        embeddings = self._get_embeddings_batch(texts_to_embed)

        # 组装文档
        documents = []
        for meta, vec in zip(doc_metas, embeddings):
            meta["vector"] = vec
            documents.append(meta)

        # 写入 VDB
        self.vdb_client.upsert(
            database_name=VDB_DATABASE,
            collection_name=VDB_COLLECTION,
            documents=documents,
        )
        return {"inserted": len(documents)}

    def update(
        self,
        doc_id: str,
        summary: str = None,
        summary_zh: str = None,
        events: list[dict] = None,
        events_zh: list[dict] = None,
        source_file: str = "",
    ) -> dict:
        """更新已有文档（先删除旧记录，再插入新记录）

        Args:
            doc_id: 文档唯一标识
            summary: 新的英文 summary
            summary_zh: 新的中文 summary
            events: 新的事件列表
            events_zh: 新的中文事件列表
            source_file: 源文件路径

        Returns:
            {"updated": True, "inserted": M}
        """
        # 先删除该 doc_id 下所有旧记录
        try:
            self.vdb_client.delete(
                database_name=VDB_DATABASE,
                collection_name=VDB_COLLECTION,
                filter=f'doc_id="{doc_id}"',
            )
        except Exception:
            pass

        # 重新插入
        result = self.insert(
            doc_id=doc_id,
            summary=summary or "",
            summary_zh=summary_zh or "",
            events=events or [],
            events_zh=events_zh or [],
            source_file=source_file,
        )
        return {"updated": True, "inserted": result["inserted"]}

    def search(
        self,
        query: str,
        top_k: int = 5,
        content_type: Optional[str] = None,
    ) -> list[dict]:
        """语义搜索

        Args:
            query: 查询文本（中文或英文均可）
            top_k: 返回结果数量
            content_type: 过滤内容类型，可选 "summary" 或 "event"

        Returns:
            搜索结果列表，每个元素包含 doc_id, content_type, text, text_zh, score, source_file
        """
        query_vec = self._get_embedding(query)

        filter_str = None
        if content_type:
            filter_str = f'content_type="{content_type}"'

        kwargs = {
            "database_name": VDB_DATABASE,
            "collection_name": VDB_COLLECTION,
            "vectors": [query_vec],
            "output_fields": ["doc_id", "content_type", "text", "text_zh", "source_file"],
            "limit": top_k,
        }
        if filter_str:
            kwargs["filter"] = filter_str

        res = self.vdb_client.search(**kwargs)

        results = []
        if res and len(res) > 0:
            for doc in res[0]:
                results.append({
                    "doc_id": doc.get("doc_id", ""),
                    "content_type": doc.get("content_type", ""),
                    "text": doc.get("text", ""),
                    "text_zh": doc.get("text_zh", ""),
                    "source_file": doc.get("source_file", ""),
                    "score": doc.get("score", 0),
                })
        return results

    def close(self):
        """关闭客户端连接"""
        self.vdb_client.close()


# 便捷的模块级函数
_engine: Optional[DocSearchEngine] = None


def get_engine() -> DocSearchEngine:
    """获取全局引擎实例（单例）"""
    global _engine
    if _engine is None:
        _engine = DocSearchEngine()
    return _engine


def insert(doc_id: str, summary: str, summary_zh: str = "", events: list[dict] = None,
           events_zh: list[dict] = None, source_file: str = "") -> dict:
    """插入文档"""
    return get_engine().insert(doc_id, summary, summary_zh, events, events_zh, source_file)


def update(doc_id: str, summary: str = None, summary_zh: str = None,
           events: list[dict] = None, events_zh: list[dict] = None, source_file: str = "") -> dict:
    """更新文档"""
    return get_engine().update(doc_id, summary, summary_zh, events, events_zh, source_file)


def search(query: str, top_k: int = 5, content_type: Optional[str] = None) -> list[dict]:
    """语义搜索"""
    return get_engine().search(query, top_k, content_type)
