"""KPI definitions stored in ChromaDB for retrieval."""
import hashlib
import math
import re

import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings

DEFINITIONS = {
    "total_revenue": "Total revenue: sum of revenue after removing duplicate rows and negative quantities.",
    "order_count": "Order count: number of distinct valid order_id values.",
    "average_order_value": "Average order value (AOV): total revenue divided by order count.",
    "anomaly_count": "Anomaly: an order whose revenue lies outside 1.5 times the interquartile range.",
    "duplicate_rows": "Duplicate row: a row identical to an earlier row in every column.",
}


class HashingEmbedding(EmbeddingFunction):
    """Small offline bag-of-words embedding: no model download. Swap for a semantic model if needed."""
    def __init__(self):
        pass

    @staticmethod
    def name():
        return "hashing-bow"

    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return HashingEmbedding()

    def __call__(self, input: Documents) -> Embeddings:
        out = []
        for text in input:
            v = [0.0] * 256
            for word in re.findall(r"[a-z]+", text.lower()):
                v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
            norm = math.sqrt(sum(x * x for x in v)) or 1
            out.append([x / norm for x in v])
        return out


def retrieve(query: str, k: int = 3):
    col = chromadb.EphemeralClient().get_or_create_collection(
        "kpis", embedding_function=HashingEmbedding(), metadata={"hnsw:space": "cosine"})
    col.upsert(ids=list(DEFINITIONS), documents=list(DEFINITIONS.values()))
    return col.query(query_texts=[query], n_results=k)["documents"][0]
