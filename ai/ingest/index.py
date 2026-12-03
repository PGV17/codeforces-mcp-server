"""
ai/ingest/index.py
------------------
Indexing: ChromaDB (vector) + BM25 (lexical) for hybrid retrieval.
"""

import os
import re
import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

import chromadb
from chromadb.config import Settings
from rank_bm25 import BM25Okapi

from .embed import embed_chunks_with_context, get_embedding_dim

# --- Configuration -------------------------------------------------------------
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "code_chunks")
BM25_INDEX_DIR = Path(os.getenv("BM25_INDEX_DIR", "./bm25_index"))

CHUNK_COLLECTION_META = {"hnsw:space": "cosine"}


def tag_metadata_key(tag: str) -> str:
    """Stable boolean metadata key for a problem tag."""
    slug = re.sub(r"[^a-z0-9]+", "_", str(tag).lower()).strip("_")
    return f"tag_{slug}" if slug else "tag_unknown"


def _filter_value(filters: Dict[str, Any], *keys: str) -> Any:
    """Read a filter by either snake_case or camelCase name."""
    for key in keys:
        if key in filters and filters[key] is not None:
            return filters[key]
    return None


def build_where_clause(handle: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build a ChromaDB where clause.

    Chroma 1.x requires exactly one top-level operator when more than one
    condition is supplied, so multiple conditions are wrapped in ``$and``.
    Tags are matched through per-tag boolean metadata (``tag_dp``, ...).
    """
    conditions: List[Dict[str, Any]] = [{"handle": handle}]
    if not filters:
        return conditions[0]

    tags = _filter_value(filters, "tags")
    if tags:
        tag_list = tags if isinstance(tags, list) else [tags]
        tag_conditions = [
            {tag_metadata_key(tag): True}
            for tag in tag_list
            if str(tag).strip()
        ]
        if len(tag_conditions) == 1:
            conditions.append(tag_conditions[0])
        elif tag_conditions:
            # A chunk matches if it has any of the requested tags.
            conditions.append({"$or": tag_conditions})

    min_rating = _filter_value(filters, "min_rating", "minRating")
    max_rating = _filter_value(filters, "max_rating", "maxRating")
    rating_condition: Dict[str, Any] = {}
    if min_rating is not None:
        rating_condition["$gte"] = min_rating
    if max_rating is not None:
        rating_condition["$lte"] = max_rating
    if rating_condition:
        conditions.append({"problemRating": rating_condition})

    verdict = _filter_value(filters, "verdict")
    if verdict:
        conditions.append({"verdict": verdict})

    chunk_type = _filter_value(filters, "chunk_type", "chunkType")
    if chunk_type:
        conditions.append({"chunk_type": chunk_type})

    date_from = _filter_value(filters, "date_from", "dateFrom")
    date_to = _filter_value(filters, "date_to", "dateTo")
    date_condition: Dict[str, Any] = {}
    if date_from is not None:
        date_condition["$gte"] = date_from
    if date_to is not None:
        date_condition["$lte"] = date_to
    if date_condition:
        conditions.append({"ratingUpdateTimeSeconds": date_condition})

    return conditions[0] if len(conditions) == 1 else {"$and": conditions}


# --- Tokenization for BM25 -----------------------------------------------------

def re_tokenize(text: str) -> List[str]:
    """Simple tokenization for BM25."""
    # Split on non-word chars, keep alphanumeric and underscores
    return [t for t in re.split(r"[\W_]+", text) if t]


# --- ChromaDB Client -----------------------------------------------------------

def get_chroma_client() -> chromadb.HttpClient:
    """Get ChromaDB HTTP client."""
    return chromadb.HttpClient(
        host=CHROMA_HOST,
        port=CHROMA_PORT,
        settings=Settings(anonymized_telemetry=False)
    )


def get_or_create_collection(client: chromadb.HttpClient, name: str = CHROMA_COLLECTION):
    """Get or create a ChromaDB collection."""
    try:
        collection = client.get_collection(name)
        print(f"[index] Using existing collection: {name}")
    except Exception:
        collection = client.create_collection(
            name=name,
            metadata=CHUNK_COLLECTION_META
        )
        print(f"[index] Created new collection: {name}")
    return collection


# --- BM25 Index ----------------------------------------------------------------

@dataclass
class BM25Index:
    """BM25 lexical search index."""
    bm25: BM25Okapi
    chunk_ids: List[str]
    corpus: List[List[str]]  # Tokenized corpus
    
    def save(self, path: Path):
        """Save index to disk."""
        path.mkdir(parents=True, exist_ok=True)
        with open(path / "bm25.pkl", "wb") as f:
            pickle.dump({"bm25": self.bm25, "chunk_ids": self.chunk_ids, "corpus": self.corpus}, f)
        print(f"[bm25] Saved index to {path}")
    
    @classmethod
    def load(cls, path: Path) -> "BM25Index":
        """Load index from disk."""
        with open(path / "bm25.pkl", "rb") as f:
            data = pickle.load(f)
        print(f"[bm25] Loaded index from {path}")
        return cls(bm25=data["bm25"], chunk_ids=data["chunk_ids"], corpus=data["corpus"])
    
    @classmethod
    def build(cls, chunks: List[Dict[str, Any]]) -> "BM25Index":
        """Build BM25 index from chunks."""
        corpus = []
        chunk_ids = []
        
        for chunk in chunks:
            # Tokenize: split on non-alphanumeric, lowercase
            meta = chunk.get("metadata") or {}
            tags = meta.get("tags") or []
            patterns = meta.get("failurePatterns") or []
            text = " ".join([
                chunk.get("content", ""),
                chunk.get("name") or "",
                " ".join(str(t) for t in tags),
                " ".join(str(p) for p in patterns),
            ])
            tokens = [t.lower() for t in re_tokenize(text)]
            corpus.append(tokens)
            chunk_ids.append(chunk.get("id", ""))
        
        bm25 = BM25Okapi(corpus)
        return cls(bm25=bm25, chunk_ids=chunk_ids, corpus=corpus)
    
    def search(self, query: str, top_k: int = 20) -> List[Tuple[str, float]]:
        """Search BM25 index."""
        query_tokens = [t.lower() for t in re_tokenize(query)]
        scores = self.bm25.get_scores(query_tokens)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [(self.chunk_ids[i], scores[i]) for i in top_indices if scores[i] > 0]


# --- Indexing Pipeline ---------------------------------------------------------

def generate_chunk_id(chunk: Dict[str, Any], handle: str) -> str:
    """Generate a stable, unique ID for a chunk."""
    metadata = chunk.get("metadata") or {}
    sub_id = metadata.get("submissionId") or "unknown"
    chunk_type = chunk.get("chunk_type") or "unknown"
    name = str(chunk.get("name") or "unnamed")
    for char in ".: ()<>[]":
        name = name.replace(char, "_")
    name = name.strip("_") or "unnamed"
    start_line = chunk.get("start_line", 0) or 0
    return f"{handle}_{sub_id}_{chunk_type}_{name}_{start_line}"


def prepare_chroma_documents(chunks: List[Dict[str, Any]], handle: str) -> Tuple[List[str], List[List[float]], List[Dict[str, Any]], List[str]]:
    """Prepare documents for ChromaDB upsert."""
    documents = []
    embeddings = []
    metadatas = []
    ids = []
    
    for chunk in chunks:
        chunk_id = generate_chunk_id(chunk, handle)
        
        # Document text (for Chroma"s internal use)
        doc_text = chunk.get("embedding_text", chunk.get("content", ""))
        
        # Metadata (must be flat for Chroma)
        meta = chunk.get("metadata", {}).copy()
        meta.update({
            "handle": handle,
            "chunk_type": chunk.get("chunk_type", ""),
            "name": chunk.get("name", ""),
            "parent_name": chunk.get("parent_name", ""),
            "language": chunk.get("language", ""),
            "start_line": chunk.get("start_line", 0),
            "end_line": chunk.get("end_line", 0),
            "failure_patterns": ",".join(chunk.get("metadata", {}).get("failurePatterns", [])),
        })
        
        # Chroma metadata must be flat; keep numbers numeric so range filters work.
        flat_meta = {}
        for k, v in meta.items():
            if isinstance(v, bool):
                flat_meta[k] = v
            elif isinstance(v, (int, float)):
                flat_meta[k] = v
            elif isinstance(v, (list, tuple)):
                flat_meta[k] = ",".join(str(x) for x in v)
            elif v is None:
                continue
            else:
                flat_meta[k] = str(v)

        # Per-tag boolean flags allow exact tag filtering in Chroma.
        tags_for_filter = meta.get("tags", [])
        if isinstance(tags_for_filter, str):
            tags_for_filter = [t.strip() for t in tags_for_filter.split(",") if t.strip()]
        for tag in tags_for_filter:
            flat_meta[tag_metadata_key(tag)] = True
        
        documents.append(doc_text)
        embeddings.append(chunk.get("embedding", []))
        metadatas.append(flat_meta)
        ids.append(chunk_id)
    
    return documents, embeddings, metadatas, ids


def upsert_chunks_to_chroma(
    chunks: List[Dict[str, Any]],
    handle: str,
    client: Optional[chromadb.HttpClient] = None
) -> int:
    """Upsert chunks to ChromaDB."""
    if not chunks:
        return 0
    
    if client is None:
        client = get_chroma_client()
    
    collection = get_or_create_collection(client)
    
    documents, embeddings, metadatas, ids = prepare_chroma_documents(chunks, handle)
    
    # Filter out chunks without embeddings
    valid = [(d, e, m, i) for d, e, m, i in zip(documents, embeddings, metadatas, ids) if e]
    if not valid:
        print("[index] No valid chunks with embeddings")
        return 0
    
    # ``zip`` returns tuples; Chroma 1.x requires lists here.
    documents, embeddings, metadatas, ids = (list(column) for column in zip(*valid))
    
    # Upsert in batches
    batch_size = 100
    total = 0
    for i in range(0, len(documents), batch_size):
        batch_docs = documents[i:i+batch_size]
        batch_embs = embeddings[i:i+batch_size]
        batch_metas = metadatas[i:i+batch_size]
        batch_ids = ids[i:i+batch_size]
        
        collection.upsert(
            documents=batch_docs,
            embeddings=batch_embs,
            metadatas=batch_metas,
            ids=batch_ids
        )
        total += len(batch_docs)
    
    print(f"[index] Upserted {total} chunks to ChromaDB for {handle}")
    return total


def build_bm25_index(chunks: List[Dict[str, Any]], handle: str, index_dir: Optional[Path] = None) -> BM25Index:
    """Build and save BM25 index."""
    if index_dir is None:
        index_dir = BM25_INDEX_DIR / handle
    
    # Add IDs to chunks if missing
    for chunk in chunks:
        if "id" not in chunk:
            chunk["id"] = generate_chunk_id(chunk, handle)
    
    bm25_index = BM25Index.build(chunks)
    bm25_index.save(index_dir)
    return bm25_index


def load_bm25_index(handle: str, index_dir: Optional[Path] = None) -> Optional[BM25Index]:
    """Load BM25 index if exists."""
    if index_dir is None:
        index_dir = BM25_INDEX_DIR / handle
    
    index_path = index_dir / "bm25.pkl"
    if index_path.exists():
        return BM25Index.load(index_dir)
    return None


# --- Hybrid Search (Vector + BM25) ---------------------------------------------

def reciprocal_rank_fusion(
    vector_results: List[Tuple[str, float]],
    bm25_results: List[Tuple[str, float]],
    k: int = 60
) -> List[Tuple[str, float]]:
    """
    Combine vector and BM25 results using Reciprocal Rank Fusion (RRF).
    
    RRF score = sum(1 / (k + rank_i)) for each result list.
    """
    scores = {}
    
    # Vector results
    for rank, (doc_id, score) in enumerate(vector_results):
        if doc_id not in scores:
            scores[doc_id] = 0.0
        scores[doc_id] += 1.0 / (k + rank + 1)
    
    # BM25 results
    for rank, (doc_id, score) in enumerate(bm25_results):
        if doc_id not in scores:
            scores[doc_id] = 0.0
        scores[doc_id] += 1.0 / (k + rank + 1)
    
    # Sort by combined score
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)


def hybrid_search(
    query: str,
    handle: str,
    top_k: int = 20,
    client: Optional[chromadb.HttpClient] = None,
    bm25_index: Optional[BM25Index] = None,
    filters: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Perform hybrid search (vector + BM25 + RRF).
    
    Args:
        query: Search query
        handle: User handle (for filtering)
        top_k: Number of results
        client: ChromaDB client
        bm25_index: BM25 index (optional)
        filters: Metadata filters (tag, rating range, verdict, etc.)
    
    Returns:
        List of result dicts with id, score, metadata, content
    """
    from .embed import embed_query
    
    if client is None:
        client = get_chroma_client()
    
    collection = get_or_create_collection(client)
    
    # Build ChromaDB where clause from filters
    where_clause = build_where_clause(handle, filters)
    
    # Vector search
    query_embedding = embed_query(query)
    vector_results_raw = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k * 2,  # Get more for fusion
        where=where_clause,
        include=["documents", "metadatas", "distances"]
    )
    
    vector_results = []
    if vector_results_raw["ids"] and vector_results_raw["ids"][0]:
        for i, (doc_id, distance) in enumerate(zip(vector_results_raw["ids"][0], vector_results_raw["distances"][0])):
            # Convert distance to similarity score (cosine: 1 - distance)
            score = 1.0 - distance
            vector_results.append((doc_id, score))
    
    # BM25 search
    bm25_results = []
    if bm25_index is None:
        bm25_index = load_bm25_index(handle)
    
    if bm25_index:
        bm25_results = bm25_index.search(query, top_k=top_k * 2)
    
    # RRF fusion
    fused = reciprocal_rank_fusion(vector_results, bm25_results)
    
    # Fetch full documents for top results
    top_ids = [doc_id for doc_id, _ in fused[:top_k]]
    if not top_ids:
        return []
    
    # Get full data from ChromaDB
    results = collection.get(
        ids=top_ids,
        include=["documents", "metadatas"]
    )
    
    # Build output
    output = []
    for i, doc_id in enumerate(top_ids):
        idx = results["ids"].index(doc_id) if doc_id in results["ids"] else -1
        if idx >= 0:
            output.append({
                "id": doc_id,
                "score": fused[i][1],
                "content": results["documents"][idx],
                "metadata": results["metadatas"][idx],
            })
    
    return output


# --- Utility -------------------------------------------------------------------

def delete_user_data(handle: str, client: Optional[chromadb.HttpClient] = None) -> bool:
    """Delete all data for a user handle."""
    if client is None:
        client = get_chroma_client()
    
    collection = get_or_create_collection(client)
    
    # Find all IDs for this handle
    results = collection.get(
        where={"handle": handle},
        include=["metadatas"]
    )
    
    if results["ids"]:
        collection.delete(ids=results["ids"])
        print(f"[index] Deleted {len(results['ids'])} chunks for {handle}")
    
    # Delete BM25 index
    index_dir = BM25_INDEX_DIR / handle
    if index_dir.exists():
        import shutil
        shutil.rmtree(index_dir)
        print(f"[index] Deleted BM25 index for {handle}")
    
    return True


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m ai.ingest.index <handle> [query]")
        sys.exit(1)
    
    handle = sys.argv[1]
    query = sys.argv[2] if len(sys.argv) > 2 else "segment tree"
    
    client = get_chroma_client()
    
    # Test hybrid search
    results = hybrid_search(query, handle, top_k=5, client=client)
    
    print(f'\nHybrid search results for "{query}" (handle: {handle}):')
    for i, r in enumerate(results):
        print(f'\n{i+1}. {r["id"]} (score: {r["score"]:.4f})')
        print(f'   Type: {r["metadata"].get("chunk_type")}, Name: {r["metadata"].get("name")}')
        print(f'   Tags: {r["metadata"].get("tags")}')
        print(f'   Verdict: {r["metadata"].get("verdict")}')
        print(f'   Content: {r["content"][:200]}...')
