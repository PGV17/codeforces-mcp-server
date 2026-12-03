"""
ai/ingest/embed.py
------------------
Embedding generation using SentenceTransformers (CodeBERT for code).
"""

import os
from typing import List, Dict, Any, Optional
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

# --- Configuration -------------------------------------------------------------
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "microsoft/codebert-base")
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")  # "cuda" if available

# Global model cache
_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    """Get or load the embedding model (singleton)."""
    global _model
    if _model is None:
        print(f"[embed] Loading model: {EMBEDDING_MODEL}")
        _model = SentenceTransformer(EMBEDDING_MODEL, device=EMBEDDING_DEVICE)
        print(f"[embed] Model loaded on {EMBEDDING_DEVICE}")
    return _model


def embed_texts(texts: List[str], batch_size: int = EMBEDDING_BATCH_SIZE) -> np.ndarray:
    """
    Generate embeddings for a list of texts.
    
    Args:
        texts: List of text strings
        batch_size: Batch size for encoding
    
    Returns:
        Numpy array of shape (n_texts, embedding_dim)
    """
    if not texts:
        return np.array([])
    
    model = get_model()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=len(texts) > 100,
        convert_to_numpy=True,
        normalize_embeddings=True  # L2 normalize for cosine similarity
    )
    return embeddings


def embed_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Add embeddings to chunk dictionaries.
    
    Args:
        chunks: List of chunk dicts with "content" field
    
    Returns:
        Chunks with added "embedding" field (list of floats)
    """
    if not chunks:
        return []
    
    texts = [c.get("content", "") for c in chunks]
    embeddings = embed_texts(texts)
    
    for i, chunk in enumerate(chunks):
        chunk["embedding"] = embeddings[i].astype(np.float32).tolist()
    
    return chunks


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    return embed_texts([query])[0].astype(np.float32).tolist()


# --- Code-Specific Embedding Helpers ------------------------------------------

def prepare_code_for_embedding(chunk: Dict[str, Any]) -> str:
    """
    Prepare code chunk for optimal embedding.
    Includes context: chunk type, name, parent, language.
    """
    parts = []
    
    # Add structural context
    if chunk.get("name"):
        parts.append(f"{chunk.get('chunk_type', 'code')}: {chunk['name']}")
    if chunk.get("parent_name"):
        parts.append(f"in {chunk['parent_name']}")
    if chunk.get("language"):
        parts.append(f"[{chunk['language']}]")
    
    # Add metadata context
    meta = chunk.get("metadata", {})
    if meta.get("tags"):
        parts.append("tags: " + ", ".join(meta["tags"]))
    if meta.get("problemRating"):
        parts.append("rating: " + str(meta["problemRating"]))
    if meta.get("verdict"):
        parts.append("verdict: " + str(meta["verdict"]))
    if meta.get("failurePatterns"):
        parts.append("patterns: " + ", ".join(meta["failurePatterns"]))
    
    context = " | ".join(parts)
    content = chunk.get("content", "")
    
    return f"{context}\n{content}"


def embed_chunks_with_context(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Embed chunks with structural context prepended."""
    if not chunks:
        return []
    
    texts = [prepare_code_for_embedding(c) for c in chunks]
    embeddings = embed_texts(texts)
    
    for i, chunk in enumerate(chunks):
        chunk["embedding"] = embeddings[i].astype(np.float32).tolist()
        chunk["embedding_text"] = texts[i]  # Store for debugging
    
    return chunks


# --- Dimension Info ------------------------------------------------------------

def get_embedding_dim() -> int:
    """Get embedding dimension for the current model."""
    model = get_model()
    return model.get_sentence_embedding_dimension()


@lru_cache(maxsize=1)
def get_model_info() -> Dict[str, Any]:
    """Get model information."""
    model = get_model()
    return {
        "model_name": EMBEDDING_MODEL,
        "dimension": model.get_sentence_embedding_dimension(),
        "max_seq_length": model.max_seq_length,
        "device": str(model.device),
    }


if __name__ == "__main__":
    import sys
    
    # Test embedding
    test_texts = [
        "void solve() { int n; cin >> n; vector<int> a(n); for (int i = 0; i < n; ++i) cin >> a[i]; }",
        "class SegmentTree { vector<int> tree; void build(int v, int tl, int tr) { ... } }",
        "int main() { ios::sync_with_stdio(false); cin.tie(nullptr); solve(); return 0; }",
    ]
    
    print("Model info:", get_model_info())
    
    embeddings = embed_texts(test_texts)
    print(f"Embeddings shape: {embeddings.shape}")
    print(f"First embedding (first 10 dims): {embeddings[0][:10]}")
    print(f"Norm check: {np.linalg.norm(embeddings[0]):.4f}")
