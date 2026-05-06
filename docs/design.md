# 设计文档

## 1. 系统概述

VDB Retrieval 是一个基于腾讯云向量数据库的文档语义搜索引擎，用于对已解析的金融研报文档进行向量化存储和语义检索，供 LLM 调用使用。

## 2. 架构设计

```
┌─────────────────────────────────────────────────┐
│                   LLM / 调用方                    │
│              insert() / update() / search()       │
└───────────────────────┬─────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────┐
│              DocSearchEngine (SDK)                │
│  ┌──────────────────┐   ┌─────────────────────┐ │
│  │  Embedding 层     │   │   VDB 存储层         │ │
│  │  (混元 Embedding) │   │ (腾讯云向量数据库)    │ │
│  └──────────────────┘   └─────────────────────┘ │
└─────────────────────────────────────────────────┘
```

## 3. 数据模型

每个文档产生多条向量记录：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | String (PK) | `{doc_id}_summary` 或 `{doc_id}_event_{idx}` |
| vector | Vector(1024) | 混元 Embedding 向量 |
| doc_id | String (Filter) | 源文档标识 |
| content_type | String (Filter) | `summary` 或 `event` |
| text | String | 英文原文 |
| text_zh | String | 中文翻译 |
| source_file | String | 源文件路径 |

## 4. 向量化策略

- **Embedding 模型**: 腾讯混元 hunyuan-embedding（1024 维）
- **向量化内容**: JSON 中的 summary + 每条 event 的 description
- **相似度算法**: COSINE
- **索引类型**: HNSW (M=16, efConstruction=200)

## 5. 核心接口

### insert(doc_id, summary, summary_zh, events, events_zh, source_file)
将文档的 summary 和 events 分别向量化后写入 VDB。

### update(doc_id, ...)
先按 doc_id 过滤删除所有旧记录，再重新 insert。保证幂等性。

### search(query, top_k, content_type)
将 query 文本向量化后在 VDB 中做近似搜索，支持按 content_type 过滤。

## 6. 技术选型

| 组件 | 选型 | 原因 |
|------|------|------|
| 向量数据库 | 腾讯云 VDB | 已有实例，托管服务免运维 |
| Embedding | 混元 hunyuan-embedding | 中英文双语支持，1024维精度高 |
| SDK 协议 | gRPC (tcvectordb) | 低延迟，官方推荐 |
| 认证方式 | 腾讯云 AK/SK | 统一身份管理 |
