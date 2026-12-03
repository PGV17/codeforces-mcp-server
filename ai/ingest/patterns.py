"""
ai/ingest/patterns.py
---------------------
Advanced failure pattern detection for competitive programming code.
Extends basic heuristics with more sophisticated analysis.
"""

import re
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass
from enum import Enum

from .chunker import CodeChunk, ChunkType


class FailurePattern(str, Enum):
    """Catalog of known failure patterns."""
    OFF_BY_ONE = "off_by_one"
    INTEGER_OVERFLOW = "integer_overflow"
    COMPLEXITY_MISMATCH = "complexity_mismatch"
    STATE_TRANSITION_BUG = "state_transition_bug"
    MEMORY_INEFFICIENCY = "memory_inefficiency"
    MISSING_RESERVE = "missing_reserve"
    BUFFER_OVERFLOW = "buffer_overflow"
    SLOW_IO = "slow_io"
    PRECISION_ERROR = "precision_error"
    UNINITIALIZED_VAR = "uninitialized_var"
    INFINITE_LOOP = "infinite_loop"
    RECURSION_DEPTH = "recursion_depth"
    WRONG_MODULO = "wrong_modulo"
    BITWISE_BUG = "bitwise_bug"
    FLOAT_COMPARISON = "float_comparison"
    EDGE_CASE_EMPTY = "edge_case_empty"
    EDGE_CASE_SINGLE = "edge_case_single"
    OFF_BY_ONE_LOOP = "off_by_one_loop"
    OFF_BY_ONE_ARRAY = "off_by_one_array"


@dataclass
class PatternMatch:
    pattern: FailurePattern
    confidence: float  # 0.0 - 1.0
    location: str      # Description of where in code
    evidence: str      # Code snippet showing pattern
    suggestion: str    # Fix suggestion


# --- Pattern Detectors --------------------------------------------------------

class PatternDetector:
    """Base class for pattern detectors."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        raise NotImplementedError


class OffByOneDetector(PatternDetector):
    """Detect off-by-one errors in loops and array access."""
    
    # Common off-by-one patterns in C++
    LOOP_PATTERNS = [
        (r"for\s*\(\s*\w+\s*=\s*0\s*;\s*\w+\s*<\s*(\w+)\s*;", "zero_based_less_than"),
        (r"for\s*\(\s*\w+\s*=\s*1\s*;\s*\w+\s*<=\s*(\w+)\s*;", "one_based_less_equal"),
        (r"for\s*\(\s*\w+\s*=\s*0\s*;\s*\w+\s*<=\s*(\w+)\s*;", "zero_based_less_equal"),
        (r"for\s*\(\s*\w+\s*=\s*1\s*;\s*\w+\s*<\s*(\w+)\s*;", "one_based_less_than"),
    ]
    
    ARRAY_ACCESS_PATTERNS = [
        r"\[\s*\w+\s*\]",           # arr[i]
        r"\[\s*\w+\s*-\s*1\s*\]",   # arr[i-1]
        r"\[\s*\w+\s*\+\s*1\s*\]",  # arr[i+1]
    ]
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "WRONG_ANSWER" and verdict != "RUNTIME_ERROR":
            return matches
        
        # Check loop bounds
        for pattern, ptype in self.LOOP_PATTERNS:
            for match in re.finditer(pattern, code):
                matches.append(PatternMatch(
                    pattern=FailurePattern.OFF_BY_ONE_LOOP,
                    confidence=0.7,
                    location=f"Loop at line ~{match.start()}",
                    evidence=code[max(0, match.start()-50):match.end()+50],
                    suggestion="Verify loop bounds: use < n for 0-indexed, <= n for 1-indexed"
                ))
        
        # Check array access in loops
        if "for" in code or "while" in code:
            for arr_pattern in self.ARRAY_ACCESS_PATTERNS:
                for match in re.finditer(arr_pattern, code):
                    # Check if inside loop context
                    context = code[max(0, match.start()-100):match.end()+100]
                    if "for" in context or "while" in context:
                        matches.append(PatternMatch(
                            pattern=FailurePattern.OFF_BY_ONE_ARRAY,
                            confidence=0.6,
                            location=f"Array access at line ~{match.start()}",
                            evidence=context,
                            suggestion="Verify array index bounds match loop bounds"
                        ))
        
        return matches


class IntegerOverflowDetector(PatternDetector):
    """Detect potential integer overflow."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "WRONG_ANSWER":
            return matches
        
        # Check for int operations with large constants
        if "long long" not in code and "int64" not in code:
            # Multiplication with large numbers
            mult_pattern = r"(\w+)\s*\*\s*(\d{7,})"
            for match in re.finditer(mult_pattern, code):
                matches.append(PatternMatch(
                    pattern=FailurePattern.INTEGER_OVERFLOW,
                    confidence=0.8,
                    location=f"Multiplication at line ~{match.start()}",
                    evidence=code[max(0, match.start()-50):match.end()+50],
                    suggestion="Use long long (int64_t) for intermediate calculations"
                ))
            
            # Addition with large numbers
            add_pattern = r"(\w+)\s*\+\s*(\d{9,})"
            for match in re.finditer(add_pattern, code):
                matches.append(PatternMatch(
                    pattern=FailurePattern.INTEGER_OVERFLOW,
                    confidence=0.6,
                    location=f"Addition at line ~{match.start()}",
                    evidence=code[max(0, match.start()-50):match.end()+50],
                    suggestion="Use long long for large values"
                ))
        
        # Modulo operations on potentially negative numbers
        if "%" in code:
            mod_pattern = r"(\w+)\s*%\s*(\w+)"
            for match in re.finditer(mod_pattern, code):
                context = code[max(0, match.start()-30):match.end()+30]
                if "-" in context.split("=")[-1]:  # Could be negative
                    matches.append(PatternMatch(
                        pattern=FailurePattern.WRONG_MODULO,
                        confidence=0.7,
                        location=f"Modulo at line ~{match.start()}",
                        evidence=context,
                        suggestion="Use ((a % m) + m) % m for negative numbers"
                    ))
        
        return matches


class ComplexityMismatchDetector(PatternDetector):
    """Detect algorithmic complexity issues."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "TIME_LIMIT_EXCEEDED":
            return matches
        
        # Count nested loops
        loop_depth = 0
        max_depth = 0
        for line in code.split("\n"):
            stripped = line.strip()
            if stripped.startswith("for") or stripped.startswith("while"):
                loop_depth += 1
                max_depth = max(max_depth, loop_depth)
            elif stripped.startswith("}") and loop_depth > 0:
                loop_depth -= 1
        
        if max_depth >= 3:
            matches.append(PatternMatch(
                pattern=FailurePattern.COMPLEXITY_MISMATCH,
                confidence=0.85,
                location=f"Nested loops (depth {max_depth})",
                evidence=f"Max loop nesting: {max_depth}",
                suggestion="Consider optimizing: use two pointers, binary search, or better algorithm"
            ))
        
        # Check for O(n^2) patterns with large n
        if "sort" in code.lower() and "n log n" not in code.lower():
            # Check if n could be large
            if re.search(r"(n|N)\s*[<=>]\s*\d{5,}", code):
                matches.append(PatternMatch(
                    pattern=FailurePattern.COMPLEXITY_MISMATCH,
                    confidence=0.7,
                    location="Sort with potentially large n",
                    evidence="sort() called without complexity consideration",
                    suggestion="Verify O(n log n) is acceptable; consider counting sort/radix sort for integers"
                ))
        
        # Check for repeated string concatenation
        if "+=" in code and "string" in code.lower():
            matches.append(PatternMatch(
                pattern=FailurePattern.COMPLEXITY_MISMATCH,
                confidence=0.6,
                location="String concatenation in loop",
                evidence="string += ... in loop",
                suggestion="Use string builder / ostringstream / list join"
            ))
        
        return matches


class SlowIODetector(PatternDetector):
    """Detect slow I/O patterns."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        # Check for cin/cout without sync off
        if "cin" in code or "cout" in code:
            has_sync_off = "sync_with_stdio" in code or "ios::sync_with_stdio" in code
            has_tie_off = "cin.tie" in code
            
            if not has_sync_off or not has_tie_off:
                matches.append(PatternMatch(
                    pattern=FailurePattern.SLOW_IO,
                    confidence=0.9,
                    location="cin/cout usage",
                    evidence="Found cin/cout without fast I/O optimizations",
                    suggestion="Add: ios::sync_with_stdio(false); cin.tie(nullptr);"
                ))
        
        # Check for Scanner in Java
        if "Scanner" in code and "System.in" in code:
            matches.append(PatternMatch(
                pattern=FailurePattern.SLOW_IO,
                confidence=0.8,
                location="Java Scanner usage",
                evidence="Scanner(System.in) found",
                suggestion="Use BufferedReader or FastScanner"
            ))
        
        # Check for input() in Python loops
        if "input()" in code:
            loop_context = False
            for line in code.split("\n"):
                if "for" in line or "while" in line:
                    loop_context = True
                if "input()" in line and loop_context:
                    matches.append(PatternMatch(
                        pattern=FailurePattern.SLOW_IO,
                        confidence=0.85,
                        location="input() in loop",
                        evidence="input() called inside loop",
                        suggestion="Use sys.stdin.read() or sys.stdin.buffer.read()"
                    ))
                    break
        
        return matches


class StateTransitionBugDetector(PatternDetector):
    """Detect DP/state machine transition bugs."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "WRONG_ANSWER":
            return matches
        
        # DP array updates
        if "dp[" in code or "memo" in code.lower():
            # Check for missing base case
            has_base = "dp[0]" in code or "dp[1]" in code or "base" in code.lower()
            if not has_base:
                matches.append(PatternMatch(
                    pattern=FailurePattern.STATE_TRANSITION_BUG,
                    confidence=0.6,
                    location="DP array",
                    evidence="DP array used without clear base case initialization",
                    suggestion="Explicitly initialize base cases: dp[0] = ..., dp[1] = ..."
                ))
            
            # Check for wrong transition order
            if "for" in code and "dp[" in code:
                # Look for forward/backward iteration issues
                if "for (int i = 0" in code and "dp[i+1]" in code:
                    matches.append(PatternMatch(
                        pattern=FailurePattern.STATE_TRANSITION_BUG,
                        confidence=0.7,
                        location="DP transition",
                        evidence="Forward iteration with dp[i+1] dependency",
                        suggestion="Check if forward/backward iteration matches dependency direction"
                    ))
        
        return matches


class MemoryInefficiencyDetector(PatternDetector):
    """Detect memory allocation issues."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "MEMORY_LIMIT_EXCEEDED":
            return matches
        
        # Vector without reserve
        if "vector<" in code:
            has_reserve = "reserve(" in code
            has_push_back = "push_back" in code
            if has_push_back and not has_reserve:
                # Estimate size
                size_match = re.search(r"vector<\w+>\s+\w+\s*\(\s*(\d+)", code)
                if size_match and int(size_match.group(1)) > 1000:
                    matches.append(PatternMatch(
                        pattern=FailurePattern.MISSING_RESERVE,
                        confidence=0.8,
                        location="vector declaration",
                        evidence=f"vector initialized with size {size_match.group(1)} but no reserve",
                        suggestion="Use reserve() or construct with size: vector<T> v(n)"
                    ))
        
        # Large stack allocation
        stack_array = re.search(r"(\w+)\s+(\w+)\s*\[\s*(\d{5,})\s*\]", code)
        if stack_array:
            matches.append(PatternMatch(
                pattern=FailurePattern.MEMORY_INEFFICIENCY,
                confidence=0.9,
                location="Large stack array",
                evidence=f"Array {stack_array.group(2)}[{stack_array.group(3)}] on stack",
                suggestion="Use dynamic allocation (vector/new) or static/global storage"
            ))
        
        return matches


class PrecisionErrorDetector(PatternDetector):
    """Detect floating-point precision issues."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict != "WRONG_ANSWER":
            return matches
        
        # Float equality comparison
        if re.search(r"(float|double)\s+\w+\s*==\s*\w+", code):
            matches.append(PatternMatch(
                pattern=FailurePattern.FLOAT_COMPARISON,
                confidence=0.85,
                location="Float equality check",
                evidence="float/double compared with ==",
                suggestion="Use epsilon comparison: abs(a - b) < 1e-9"
            ))
        
        # sqrt/pow on integers
        if "sqrt(" in code or "pow(" in code:
            if "int" in code or "long" in code:
                matches.append(PatternMatch(
                    pattern=FailurePattern.PRECISION_ERROR,
                    confidence=0.6,
                    location="sqrt/pow on integers",
                    evidence="Integer passed to sqrt/pow",
                    suggestion="Cast to double before sqrt/pow; beware precision loss"
                ))
        
        return matches


class EdgeCaseDetector(PatternDetector):
    """Detect missing edge case handling."""
    
    def detect(self, chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
        matches = []
        code = chunk.content
        
        if verdict not in ("WRONG_ANSWER", "RUNTIME_ERROR"):
            return matches
        
        # Empty container access
        if "front()" in code or "back()" in code or "[0]" in code:
            has_empty_check = "empty()" in code or "size() > 0" in code or "len(" in code
            if not has_empty_check:
                matches.append(PatternMatch(
                    pattern=FailurePattern.EDGE_CASE_EMPTY,
                    confidence=0.7,
                    location="Container access",
                    evidence="front()/back()/[0] without empty check",
                    suggestion="Check empty() before accessing first/last element"
                ))
        
        # Division by zero potential
        div_pattern = r"/\s*(\w+)"
        for match in re.finditer(div_pattern, code):
            context = code[max(0, match.start()-50):match.end()+50]
            if "if" not in context and "!= 0" not in context and "!=0" not in context:
                matches.append(PatternMatch(
                    pattern=FailurePattern.EDGE_CASE_SINGLE,
                    confidence=0.5,
                    location="Division",
                    evidence=f"Division by variable without zero check: {context[:80]}",
                    suggestion="Add zero check before division"
                ))
        
        return matches


# --- Registry ----------------------------------------------------------------

DETECTORS: List[PatternDetector] = [
    OffByOneDetector(),
    IntegerOverflowDetector(),
    ComplexityMismatchDetector(),
    SlowIODetector(),
    StateTransitionBugDetector(),
    MemoryInefficiencyDetector(),
    PrecisionErrorDetector(),
    EdgeCaseDetector(),
]


def detect_all_patterns(chunk: CodeChunk, verdict: Optional[str]) -> List[PatternMatch]:
    """Run all detectors on a chunk."""
    all_matches = []
    for detector in DETECTORS:
        try:
            matches = detector.detect(chunk, verdict)
            all_matches.extend(matches)
        except Exception as e:
            print(f"[patterns] Detector {detector.__class__.__name__} failed: {e}")
    
    # Sort by confidence
    all_matches.sort(key=lambda m: m.confidence, reverse=True)
    return all_matches


def patterns_to_strings(matches: List[PatternMatch]) -> List[str]:
    """Convert PatternMatch objects to string list for metadata."""
    return [f"{m.pattern.value}:{m.confidence:.2f}" for m in matches]


if __name__ == "__main__":
    import sys
    from .chunker import chunk_code
    
    if len(sys.argv) < 2:
        print("Usage: python -m ai.ingest.patterns <file.cpp> [verdict]")
        sys.exit(1)
    
    file_path = sys.argv[1]
    verdict = sys.argv[2] if len(sys.argv) > 2 else "WRONG_ANSWER"
    
    with open(file_path, "r") as f:
        source = f.read()
    
    chunks = chunk_code(source, file_path=file_path)
    
    for chunk in chunks:
        matches = detect_all_patterns(chunk, verdict)
        if matches:
            print(f"\n{'='*60}")
            print(f"Chunk: {chunk.chunk_type.value} ({chunk.name})")
            for m in matches:
                print(f"  [{m.pattern.value}] conf={m.confidence:.2f}")
                print(f"    Location: {m.location}")
                print(f"    Evidence: {m.evidence[:100]}...")
                print(f"    Suggestion: {m.suggestion}")
