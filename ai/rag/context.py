"""
ai/rag/context.py
-----------------
Bounded context assembly with citation tracking for grounded generation.
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .schemas import RetrievedChunk, Citation


# --- Configuration -------------------------------------------------------------
MAX_CONTEXT_TOKENS = int(os.getenv("MAX_CONTEXT_TOKENS", "4096"))
CHARS_PER_TOKEN = 4  # Rough estimate


@dataclass
class ContextWindow:
    """Assembled context window with citation tracking."""
    chunks: List[RetrievedChunk]
    citations: List[Citation]
    total_tokens: int
    truncated: bool = False
    
    def to_prompt(self, query: str, system_prompt: str = "") -> str:
        """Format context for LLM prompt."""
        parts = []
        
        if system_prompt:
            parts.append(system_prompt)
            parts.append("")
        
        parts.append("=== CODEFORCES TELEMETRY EVIDENCE (CITED) ===")
        parts.append("")
        parts.append(
            "The public Codeforces API does not provide submission source code. "
            "Use only the rating, verdict, tag, and problem-attempt evidence below."
        )
        parts.append("")
        
        for citation in self.citations:
            parts.append(f"[SOURCE {citation.to_short_string()}]")
            parts.append(f"Contest: {citation.contest_id}, Problem: {citation.problem_index} ({citation.problem_name})")
            parts.append(f"Rating: {citation.problem_rating}, Verdict: {citation.verdict}")
            parts.append(f"Evidence Excerpt: {citation.quote}")
            parts.append("")
        
        parts.append("=== USER QUERY ===")
        parts.append(query)
        parts.append("")
        
        return "\n".join(parts)


def estimate_tokens(text: str) -> int:
    """Rough token estimation."""
    return len(text) // CHARS_PER_TOKEN


def create_citation(chunk: RetrievedChunk, max_quote_chars: int = 300) -> Citation:
    """Create a citation from a retrieved chunk."""
    # Extract a relevant quote (first N chars of content)
    quote = chunk.content[:max_quote_chars]
    if len(chunk.content) > max_quote_chars:
        quote += "..."
    
    return Citation(
        chunk_id=chunk.id,
        contest_id=chunk.contest_id,
        submission_id=chunk.submission_id,
        problem_index=chunk.problem_index,
        problem_name=chunk.problem_name,
        problem_rating=chunk.problem_rating,
        verdict=chunk.verdict,
        quote=quote
    )


def assemble_context(
    chunks: List[RetrievedChunk],
    query: str,
    max_tokens: int = MAX_CONTEXT_TOKENS,
    reserve_tokens: int = 500  # Reserve for prompt template + generation
) -> ContextWindow:
    """
    Assemble a bounded context window from telemetry evidence.
    Includes citation tracking for grounded generation.
    """
    available_tokens = max_tokens - reserve_tokens
    citations = []
    selected_chunks = []
    total_tokens = 0
    truncated = False
    
    for chunk in chunks:
        # Estimate tokens for this chunk's citation + content
        citation = create_citation(chunk)
        citation_text = f"[SOURCE {citation.to_short_string()}]\nContest: {citation.contest_id}, Problem: {citation.problem_index}\nRating: {citation.problem_rating}, Verdict: {citation.verdict}\nExcerpt: {citation.quote}\n"
        chunk_tokens = estimate_tokens(citation_text)
        
        if total_tokens + chunk_tokens > available_tokens and selected_chunks:
            truncated = True
            break
        
        citations.append(citation)
        selected_chunks.append(chunk)
        total_tokens += chunk_tokens
    
    return ContextWindow(
        chunks=selected_chunks,
        citations=citations,
        total_tokens=total_tokens,
        truncated=truncated
    )


def format_context_for_generation(
    chunks: List[RetrievedChunk],
    query: str,
    focus: Optional[str] = None,
    max_tokens: int = MAX_CONTEXT_TOKENS,
    user_summary: Optional[str] = None
) -> str:
    """
    Format context specifically for improvement plan generation.
    """
    context_window = assemble_context(chunks, query, max_tokens)
    
    # Build focused prompt
    prompt_parts = []
    
    prompt_parts.append("You are an expert competitive programming coach.")
    prompt_parts.append(
        "Analyze only the provided Codeforces performance telemetry: rating "
        "history, verdicts, tags, and specific problem attempts."
    )
    prompt_parts.append(
        "The public Codeforces API does not expose the user's source code. "
        "Never claim to have seen, quote, or fix source code that is not in "
        "the evidence. Do not invent submissions, verdicts, or problem IDs."
    )
    prompt_parts.append(
        "Generate a structured improvement plan with specific, actionable "
        "recommendations grounded in the evidence."
    )
    prompt_parts.append("")
    
    if focus:
        prompt_parts.append(f"FOCUS AREA: {focus}")
        prompt_parts.append("")

    if user_summary:
        prompt_parts.append("=== USER PERFORMANCE DATA (AUTHORITATIVE) ===")
        prompt_parts.append(user_summary)
        prompt_parts.append("")
        prompt_parts.append(
            "Use this user-specific data. Do not reuse an example or another "
            "competitor's profile."
        )
        prompt_parts.append("")
    
    prompt_parts.append("=== CODEFORCES TELEMETRY EVIDENCE WITH CITATIONS ===")
    prompt_parts.append("")
    
    for citation in context_window.citations:
        problem_name = citation.problem_name or "Unknown"
        prompt_parts.append(f"--- SOURCE [{citation.to_short_string()}] ---")
        prompt_parts.append(
            f"Contest: {citation.contest_id}, Problem: {citation.problem_index} ({problem_name})"
        )
        prompt_parts.append(f"Rating: {citation.problem_rating}, Verdict: {citation.verdict}")
        if citation.problem_rating and citation.problem_rating >= 2400:
            prompt_parts.append("[HIGH-RATING PROBLEM]")
        prompt_parts.append("Evidence Excerpt:")
        prompt_parts.append(citation.quote)
        prompt_parts.append("")
    
    prompt_parts.append("=== USER QUERY ===")
    prompt_parts.append(query)
    prompt_parts.append("")
    
    prompt_parts.append("=== OUTPUT FORMAT (JSON) ===")
    prompt_parts.append("Generate a valid JSON object matching the ImprovementPlan schema.")
    prompt_parts.append(
        "Every recommendation MUST include citations referencing the SOURCE "
        "IDs above when evidence is available."
    )
    prompt_parts.append(
        "Do not hallucinate citations, code, submissions, or problem IDs. "
        "Only use the provided telemetry sources."
    )
    
    return "\n".join(prompt_parts)


def extract_citations_from_response(
    response_text: str,
    available_citations: List[Citation]
) -> List[Citation]:
    """
    Extract and validate citations from LLM response.
    Matches citation IDs mentioned in response to available citations.
    """
    import re
    
    # Find all citation references in format [SOURCE contestId:submissionId] or similar
    citation_pattern = r"\[SOURCE\s+([^\]]+)\]"
    mentioned_ids = re.findall(citation_pattern, response_text)
    
    # Also check for inline citation format
    inline_pattern = r"\(contest\s+(\d+),\s*submission\s+(\d+)\)"
    inline_matches = re.findall(inline_pattern, response_text, re.IGNORECASE)
    for c_id, s_id in inline_matches:
        mentioned_ids.append(f"{c_id}:{s_id}")

    # Bare citation format emitted by the model: "1890:123456792"
    bare_pattern = r"\b(\d{2,6}):(\d{5,12})\b"
    for c_id, s_id in re.findall(bare_pattern, response_text):
        mentioned_ids.append(f"{c_id}:{s_id}")

    # Chunk IDs (e.g. tourist_123456792_function_push_1) are also valid references.
    for citation in available_citations:
        if citation.chunk_id and citation.chunk_id in response_text:
            mentioned_ids.append(citation.to_short_string())
    
    # Match to available citations
    valid_citations = []
    available_map = {c.to_short_string(): c for c in available_citations}
    
    for mentioned in mentioned_ids:
        if mentioned in available_map:
            valid_citations.append(available_map[mentioned])
        # Try partial match
        else:
            for avail_id, citation in available_map.items():
                if mentioned in avail_id or avail_id in mentioned:
                    valid_citations.append(citation)
                    break
    
    # Deduplicate
    seen = set()
    unique = []
    for c in valid_citations:
        key = c.to_short_string()
        if key not in seen:
            seen.add(key)
            unique.append(c)
    
    return unique


if __name__ == "__main__":
    # Test context assembly
    from ..rag.retrieve import retrieve_chunks
    
    # Mock chunks for testing
    from ..rag.schemas import RetrievedChunk
    
    mock_chunks = [
        RetrievedChunk(
            id="tourist_weak_tag_segment_tree",
            score=0.95,
            content=(
                "Telemetry weak-tag evidence for 'segment tree': solved 8 problem(s), "
                "3 failed attempt(s). WRONG_ANSWER ratio 0.67, average solved rating 2100. "
                "Struggled example: 1890D 'Segment Tree Beats' (2400, WRONG_ANSWER)."
            ),
            metadata={},
            contestId=1890,
            submissionId=123456792,
            problemIndex="D",
            problemName="Segment Tree Beats",
            problemRating=2400,
            tags=["data structures", "segment tree"],
            verdict="WRONG_ANSWER",
            chunkType="weak_tag",
            name="Weak tag: segment tree",
            failurePatterns=["wrong_answer"],
        ),
        RetrievedChunk(
            id="tourist_recent_123456793",
            score=0.88,
            content=(
                "Recent Codeforces problem attempt (failed attempt): contest 1880, "
                "problem E 'Complex DP', rating 2800, tags: dp, bitmask. "
                "Verdict: TIME_LIMIT_EXCEEDED. Submission ID: 123456793."
            ),
            metadata={},
            contestId=1880,
            submissionId=123456793,
            problemIndex="E",
            problemName="Complex DP",
            problemRating=2800,
            tags=["dp", "bitmask"],
            verdict="TIME_LIMIT_EXCEEDED",
            chunkType="recent_attempt",
            name="Recent attempt 1880E",
            failurePatterns=["complexity_mismatch"],
        ),
    ]
    
    query = "Which weak tags and problem attempts should I focus on next?"
    context = assemble_context(mock_chunks, query)
    
    print(f"Context tokens: {context.total_tokens}")
    print(f"Truncated: {context.truncated}")
    print(f"Citations: {[c.to_short_string() for c in context.citations]}")
    print()
    print("Formatted prompt:")
    print(format_context_for_generation(mock_chunks, query))
