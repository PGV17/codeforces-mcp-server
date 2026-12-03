"""
ai/ingest/chunker.py
--------------------
Structure-aware code chunking using tree-sitter AST parsing.
Splits code by functions, classes, control blocks, logical segments.
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

# tree-sitter imports
from tree_sitter import Language, Parser, Node, Tree
import tree_sitter_cpp as tscpp
import tree_sitter_python as tspy
import tree_sitter_java as tsjava

# --- Configuration -------------------------------------------------------------
CHUNK_MAX_TOKENS = int(os.getenv("CHUNK_MAX_TOKENS", "512"))
CHUNK_MIN_TOKENS = int(os.getenv("CHUNK_MIN_TOKENS", "50"))
CHUNK_OVERLAP_TOKENS = int(os.getenv("CHUNK_OVERLAP_TOKENS", "50"))

# Approximate token estimation (chars per token)
CHARS_PER_TOKEN = 4


class ChunkType(str, Enum):
    FUNCTION = "function"
    CLASS = "class"
    METHOD = "method"
    BLOCK = "block"           # if/for/while/switch bodies
    STRUCT = "struct"
    NAMESPACE = "namespace"
    INCLUDE = "include"
    MAIN = "main"
    TOP_LEVEL = "top_level"   # fallback for unstructured code


@dataclass
class CodeChunk:
    """A structure-aware code chunk with metadata."""
    content: str
    chunk_type: ChunkType
    start_line: int
    end_line: int
    start_byte: int
    end_byte: int
    name: Optional[str] = None           # function/class name
    parent_name: Optional[str] = None    # containing class/namespace
    language: str = "cpp"
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def token_estimate(self) -> int:
        return len(self.content) // CHARS_PER_TOKEN
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "chunk_type": self.chunk_type.value,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "start_byte": self.start_byte,
            "end_byte": self.end_byte,
            "name": self.name,
            "parent_name": self.parent_name,
            "language": self.language,
            "metadata": self.metadata,
            "token_estimate": self.token_estimate,
        }


# --- Language Parsers ----------------------------------------------------------

_PARSERS: Dict[str, Parser] = {}

# Language module mapping
_LANGUAGE_MODULES = {
    "cpp": tscpp,
    "c": tscpp,  # Use C++ parser for C as well
    "python": tspy,
    "java": tsjava,
}

def get_parser(language: str) -> Parser:
    """Get or create a tree-sitter parser for the language."""
    if language not in _PARSERS:
        parser = Parser()
        lang_module = _LANGUAGE_MODULES.get(language)
        if lang_module:
            lang = Language(lang_module.language())
            parser.language = lang
        else:
            # Fallback to C++ parser
            lang = Language(tscpp.language())
            parser.language = lang
        _PARSERS[language] = parser
    return _PARSERS[language]


def detect_language(file_path: str, content: str) -> str:
    """Detect programming language from file extension or content."""
    ext = Path(file_path).suffix.lower()
    ext_map = {
        ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".h": "cpp",
        ".c": "c",
        ".py": "python",
        ".java": "java",
        ".cs": "c_sharp",
        ".js": "javascript", ".ts": "typescript",
        ".go": "go",
        ".rs": "rust",
    }
    return ext_map.get(ext, "cpp")  # Default to C++ for Codeforces


# --- AST Node Extraction -------------------------------------------------------

# Node types that define chunk boundaries (per language)
CHUNK_NODE_TYPES = {
    "cpp": {
        ChunkType.FUNCTION: ["function_definition"],
        ChunkType.CLASS: ["class_specifier", "struct_specifier"],
        ChunkType.METHOD: ["function_definition"],  # Inside class
        ChunkType.BLOCK: ["compound_statement"],
        ChunkType.NAMESPACE: ["namespace_definition"],
        ChunkType.INCLUDE: ["preproc_include"],
        ChunkType.MAIN: ["function_definition"],  # Special handling for main
    },
    "python": {
        ChunkType.FUNCTION: ["function_definition"],
        ChunkType.CLASS: ["class_definition"],
        ChunkType.METHOD: ["function_definition"],
        ChunkType.BLOCK: ["if_statement", "for_statement", "while_statement", "try_statement"],
    },
    "java": {
        ChunkType.FUNCTION: ["method_declaration"],
        ChunkType.CLASS: ["class_declaration", "interface_declaration"],
        ChunkType.METHOD: ["method_declaration"],
        ChunkType.BLOCK: ["block"],
    },
}

# Node types to skip (too granular)
SKIP_NODE_TYPES = {
    "cpp": ["declaration", "expression_statement", "return_statement", "break_statement", "continue_statement"],
    "python": ["expression_statement", "return_statement", "break_statement", "continue_statement"],
    "java": ["local_variable_declaration", "expression_statement", "return_statement"],
}


def extract_node_name(node: Node, language: str, source: bytes) -> Optional[str]:
    """Extract identifier name from a node."""
    # Language-specific name extraction
    if language == "cpp":
        def decode(n: Node) -> str:
            return source[n.start_byte:n.end_byte].decode("utf-8", errors="ignore")

        def find_identifier(n: Node) -> Optional[str]:
            if n.type in (
                "identifier", "field_identifier", "type_identifier",
                "destructor_name", "operator_name",
            ):
                return decode(n)
            for child in n.children:
                found = find_identifier(child)
                if found:
                    return found
            return None

        # Prefer the declarator so "Node merge(...)" yields "merge", not "Node".
        for child in node.children:
            if child.type in (
                "function_declarator", "pointer_declarator",
                "reference_declarator", "field_declarator",
            ):
                return find_identifier(child)

        for child in node.children:
            if child.type in ("identifier", "type_identifier"):
                return decode(child)
    elif language == "python":
        for child in node.children:
            if child.type == "identifier":
                return source[child.start_byte:child.end_byte].decode("utf-8", errors="ignore")
    elif language == "java":
        for child in node.children:
            if child.type == "identifier":
                return source[child.start_byte:child.end_byte].decode("utf-8", errors="ignore")
    return None


def is_main_function(node: Node, source: bytes) -> bool:
    """Check if this is a main function."""
    name = extract_node_name(node, "cpp", source)
    return name == "main"


def should_chunk_node(node: Node, language: str) -> bool:
    """Determine if a node should be a chunk boundary."""
    node_types = CHUNK_NODE_TYPES.get(language, CHUNK_NODE_TYPES["cpp"])
    
    for chunk_type, types in node_types.items():
        if node.type in types:
            return True
    return False


def should_skip_chunk(node: Node, language: str) -> bool:
    """Skip redundant nodes (e.g. a function's outer body block)."""
    if language in ("cpp", "c") and node.type == "compound_statement":
        parent = node.parent
        if parent is not None and parent.type == "function_definition":
            return True
    return False


def get_chunk_type(node: Node, language: str, source: bytes) -> ChunkType:
    """Determine the chunk type for a node."""
    node_types = CHUNK_NODE_TYPES.get(language, CHUNK_NODE_TYPES["cpp"])
    
    for chunk_type, types in node_types.items():
        if node.type in types:
            # Special case: main function
            if chunk_type == ChunkType.FUNCTION and is_main_function(node, source):
                return ChunkType.MAIN
            # Special case: method inside class
            if chunk_type == ChunkType.FUNCTION:
                parent = node.parent
                while parent:
                    if parent.type in ("class_specifier", "struct_specifier", "class_definition"):
                        return ChunkType.METHOD
                    parent = parent.parent
            return chunk_type
    
    return ChunkType.TOP_LEVEL


# --- Chunking Logic ------------------------------------------------------------

def chunk_code(
    source: str,
    language: str = "cpp",
    file_path: str = "",
    metadata: Optional[Dict[str, Any]] = None
) -> List[CodeChunk]:
    """
    Split code into structure-aware chunks using tree-sitter AST.
    
    Args:
        source: Source code string
        language: Programming language
        file_path: Original file path (for language detection)
        metadata: Base metadata to attach to all chunks
    
    Returns:
        List of CodeChunk objects
    """
    if metadata is None:
        metadata = {}
    
    if not source.strip():
        return []
    
    # Detect language if not provided
    if not language or language == "auto":
        language = detect_language(file_path, source)
    
    parser = get_parser(language)
    source_bytes = source.encode("utf-8")
    tree = parser.parse(source_bytes)
    
    chunks = []
    base_meta = metadata.copy()
    
    def traverse(node: Node, parent_name: Optional[str] = None, depth: int = 0):
        """Recursively traverse AST and extract chunks."""
        if depth > 20:  # Prevent infinite recursion
            return
        
        # Check if this node should be a chunk
        if should_chunk_node(node, language) and not should_skip_chunk(node, language):
            chunk_type = get_chunk_type(node, language, source_bytes)
            name = extract_node_name(node, language, source_bytes)
            
            # Extract content
            content = source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore")
            
            # Skip too-small chunks (unless it's a function/class)
            token_est = len(content) // CHARS_PER_TOKEN
            if token_est < CHUNK_MIN_TOKENS and chunk_type not in (ChunkType.FUNCTION, ChunkType.CLASS, ChunkType.METHOD, ChunkType.MAIN):
                # Try to merge with parent or skip
                pass
            else:
                chunk_meta = base_meta.copy()
                chunk_meta.update({
                    "depth": depth,
                    "node_type": node.type,
                })
                
                chunk = CodeChunk(
                    content=content,
                    chunk_type=chunk_type,
                    start_line=node.start_point[0] + 1,
                    end_line=node.end_point[0] + 1,
                    start_byte=node.start_byte,
                    end_byte=node.end_byte,
                    name=name,
                    parent_name=parent_name,
                    language=language,
                    metadata=chunk_meta,
                )
                chunks.append(chunk)
            
            # For classes, recurse with parent_name set
            new_parent = name if chunk_type in (ChunkType.CLASS, ChunkType.NAMESPACE) else parent_name
        else:
            new_parent = parent_name
        
        # Recurse into children
        for child in node.children:
            if child.type not in SKIP_NODE_TYPES.get(language, []):
                traverse(child, new_parent, depth + 1)
    
    traverse(tree.root_node)
    
    # Post-process: merge tiny adjacent chunks, handle overlaps
    chunks = post_process_chunks(chunks, source_bytes)
    
    return chunks


def post_process_chunks(chunks: List[CodeChunk], source_bytes: bytes) -> List[CodeChunk]:
    """Merge small chunks, add overlap, sort by position."""
    if not chunks:
        return []
    
    # Sort by start position
    chunks.sort(key=lambda c: c.start_byte)
    
    # Merge consecutive tiny chunks of same type
    merged = []
    for chunk in chunks:
        if merged and should_merge(merged[-1], chunk):
            merged[-1] = merge_chunks(merged[-1], chunk, source_bytes)
        else:
            merged.append(chunk)
    
    # Add overlap context (previous chunk tail)
    for i in range(1, len(merged)):
        prev = merged[i - 1]
        curr = merged[i]
        overlap_chars = CHUNK_OVERLAP_TOKENS * CHARS_PER_TOKEN
        if curr.start_byte - prev.end_byte < overlap_chars:
            # They overlap or are close, adjust
            pass  # Keep as-is for now
    
    return merged


def should_merge(a: CodeChunk, b: CodeChunk) -> bool:
    """Check if two adjacent chunks should be merged.

    Structural chunks (functions, classes, methods) are never merged: keeping
    one chunk per function is what makes retrieval structure-aware.
    """
    if a.chunk_type != b.chunk_type:
        return False
    if a.chunk_type not in (ChunkType.BLOCK, ChunkType.TOP_LEVEL):
        return False
    if a.parent_name != b.parent_name:
        return False
    # Both small?
    if a.token_estimate + b.token_estimate > CHUNK_MAX_TOKENS:
        return False
    return True


def merge_chunks(a: CodeChunk, b: CodeChunk, source_bytes: bytes) -> CodeChunk:
    """Merge two adjacent chunks."""
    content = source_bytes[a.start_byte:b.end_byte].decode("utf-8", errors="ignore")
    return CodeChunk(
        content=content,
        chunk_type=a.chunk_type,
        start_line=a.start_line,
        end_line=b.end_line,
        start_byte=a.start_byte,
        end_byte=b.end_byte,
        name=a.name or b.name,
        parent_name=a.parent_name,
        language=a.language,
        metadata={**a.metadata, "merged": True},
    )


def chunk_submission(
    submission: Dict[str, Any],
    source_code: str,
    base_metadata: Optional[Dict[str, Any]] = None
) -> List[CodeChunk]:
    """
    Chunk a single submission with full metadata.
    
    Args:
        submission: Codeforces submission object
        source_code: Source code string
        base_metadata: Additional metadata (contest info, problem info, etc.)
    
    Returns:
        List of CodeChunk with enriched metadata
    """
    if base_metadata is None:
        base_metadata = {}
    
    # Extract language
    lang = submission.get("programmingLanguage", "").lower()
    lang_map = {
        "gnu c++": "cpp", "gnu c++11": "cpp", "gnu c++14": "cpp", "gnu c++17": "cpp", "gnu c++20": "cpp",
        "ms c++": "cpp", "clang++": "cpp",
        "python": "python", "python 3": "python", "pypy": "python",
        "java": "java", "java 8": "java", "java 11": "java", "java 17": "java",
        "c#": "c_sharp", "mono c#": "c_sharp",
        "javascript": "javascript", "node.js": "javascript",
        "go": "go", "rust": "rust",
    }
    language = lang_map.get(lang, "cpp")
    
    # Build metadata
    problem = submission.get("problem", {})
    meta = {
        **base_metadata,
        "submissionId": submission.get("id"),
        "contestId": submission.get("contestId") or problem.get("contestId"),
        "problemIndex": problem.get("index"),
        "problemName": problem.get("name"),
        "problemRating": problem.get("rating"),
        "tags": problem.get("tags", []),
        "verdict": submission.get("verdict"),
        "language": submission.get("programmingLanguage"),
        "timeConsumedMillis": submission.get("timeConsumedMillis"),
        "memoryConsumedBytes": submission.get("memoryConsumedBytes"),
        "passedTestCount": submission.get("passedTestCount"),
    }
    
    chunks = chunk_code(source_code, language=language, metadata=meta)
    
    # Add failure pattern metadata
    for chunk in chunks:
        chunk.metadata["failurePatterns"] = detect_failure_patterns(
            chunk.content, chunk.chunk_type, meta.get("verdict")
        )
    
    return chunks


# --- Failure Pattern Detection (Basic) ----------------------------------------

def detect_failure_patterns(code: str, chunk_type: ChunkType, verdict: Optional[str]) -> List[str]:
    """Detect common failure patterns in code chunk."""
    patterns = []
    code_lower = code.lower()
    
    if verdict == "WRONG_ANSWER":
        # Off-by-one patterns
        if any(p in code for p in ["i < n", "i <= n", "i < n - 1", "i <= n - 1", "i + 1 < n", "i - 1 >= 0"]):
            if "for" in code_lower and ("i <" in code or "i <=" in code):
                patterns.append("off_by_one")
        
        # Integer overflow
        if "long long" not in code_lower and ("int " in code_lower or "int32" in code_lower):
            if any(op in code for op in ["* ", "+ ", "- "]):
                if "1e9" in code or "1000000000" in code or "mod" in code_lower:
                    patterns.append("integer_overflow")
        
        # State/transition bugs
        if chunk_type in (ChunkType.FUNCTION, ChunkType.METHOD):
            if "dp[" in code or "memo" in code_lower:
                patterns.append("state_transition_bug")
    
    elif verdict == "TIME_LIMIT_EXCEEDED":
        # Complexity mismatch
        nested_loops = code_lower.count("for") + code_lower.count("while")
        if nested_loops >= 3:
            patterns.append("complexity_mismatch")
        if "sort" in code_lower and "n log n" not in code_lower:
            patterns.append("complexity_mismatch")
    
    elif verdict == "MEMORY_LIMIT_EXCEEDED":
        patterns.append("memory_inefficiency")
        if "vector<" in code and "reserve" not in code_lower:
            patterns.append("missing_reserve")
    
    elif verdict == "RUNTIME_ERROR":
        # Segfault patterns
        if "[" in code and "]" in code:
            if "at(" not in code and ".size()" not in code:
                patterns.append("buffer_overflow")
    
    return list(set(patterns))  # Deduplicate


# --- CLI / Testing ------------------------------------------------------------

if __name__ == "__main__":
    import sys
    import json
    
    if len(sys.argv) < 2:
        print("Usage: python -m ai.ingest.chunker <file.cpp> [language]")
        sys.exit(1)
    
    file_path = sys.argv[1]
    language = sys.argv[2] if len(sys.argv) > 2 else "auto"
    
    with open(file_path, "r") as f:
        source = f.read()
    
    chunks = chunk_code(source, language=language, file_path=file_path)
    
    for i, chunk in enumerate(chunks):
        print(f"\n{'='*60}")
        print(f"Chunk {i+1}: {chunk.chunk_type.value} ({chunk.name or 'unnamed'})")
        print(f"Lines {chunk.start_line}-{chunk.end_line} | ~{chunk.token_estimate} tokens")
        print(f"Patterns: {chunk.metadata.get('failurePatterns', [])}")
        print(f"{'-'*60}")
        print(chunk.content[:500] + ("..." if len(chunk.content) > 500 else ""))
