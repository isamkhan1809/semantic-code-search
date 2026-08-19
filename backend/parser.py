"""
Multi-language code parser.
- Python  → ast module (function_def, class_def, module docstrings)
- JS/TS   → regex-based (function, arrow function, class extraction)
- Java    → regex-based (method, class extraction)
Returns a list of CodeNode dicts with rich metadata.
"""

import ast
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class CodeNode:
    file_path: str
    language: str
    chunk_type: str      # function | class | module | snippet
    name: str | None
    code: str
    start_line: int
    end_line: int
    metadata: dict[str, Any] = field(default_factory=dict)


LANGUAGE_EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
}

# Files / dirs to skip
SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    "dist", "build", ".next", "coverage", ".pytest_cache",
}
SKIP_FILES = {"package-lock.json", "yarn.lock", "poetry.lock"}
MAX_FILE_BYTES = 500_000  # 500 KB


# ── Python Parser ─────────────────────────────────────────────────────────────

def _lines(source: str) -> list[str]:
    return source.splitlines()


def parse_python(file_path: str, source: str) -> list[CodeNode]:
    nodes: list[CodeNode] = []
    lines = _lines(source)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        # Fall back to whole-file chunk
        return [CodeNode(
            file_path=file_path, language="python",
            chunk_type="snippet", name=None,
            code=source[:3000], start_line=1,
            end_line=len(lines),
        )]

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = node.lineno
            end = node.end_lineno or start
            code = "\n".join(lines[start - 1:end])
            docstring = ast.get_docstring(node) or ""
            nodes.append(CodeNode(
                file_path=file_path, language="python",
                chunk_type="function", name=node.name,
                code=code, start_line=start, end_line=end,
                metadata={
                    "docstring": docstring,
                    "args": [a.arg for a in node.args.args],
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                    "decorators": [
                        ast.unparse(d) for d in node.decorator_list
                    ],
                },
            ))
        elif isinstance(node, ast.ClassDef):
            start = node.lineno
            end = node.end_lineno or start
            code = "\n".join(lines[start - 1:end])
            docstring = ast.get_docstring(node) or ""
            nodes.append(CodeNode(
                file_path=file_path, language="python",
                chunk_type="class", name=node.name,
                code=code, start_line=start, end_line=end,
                metadata={
                    "docstring": docstring,
                    "bases": [ast.unparse(b) for b in node.bases],
                },
            ))

    # If no structured nodes, add whole file as snippet
    if not nodes:
        nodes.append(CodeNode(
            file_path=file_path, language="python",
            chunk_type="snippet", name=None,
            code=source[:3000], start_line=1, end_line=len(lines),
        ))
    return nodes


# ── JavaScript / TypeScript Parser ───────────────────────────────────────────

_JS_FUNC_PATTERNS = [
    # named function declaration
    re.compile(r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(", re.MULTILINE),
    # const/let arrow function
    re.compile(r"^(?:export\s+)?(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?\(", re.MULTILINE),
    # method shorthand in object/class
    re.compile(r"^\s+(?:async\s+)?(\w+)\s*\([^)]*\)\s*\{", re.MULTILINE),
]
_JS_CLASS_PATTERN = re.compile(r"^(?:export\s+)?class\s+(\w+)", re.MULTILINE)


def _extract_block(source: str, start: int, open_char: str = "{", close_char: str = "}") -> str:
    """Extract a balanced brace block starting at `start`."""
    depth = 0
    i = start
    started = False
    while i < len(source):
        c = source[i]
        if c == open_char:
            depth += 1
            started = True
        elif c == close_char and started:
            depth -= 1
            if depth == 0:
                return source[start:i + 1]
        i += 1
    return source[start:min(start + 2000, len(source))]


def parse_js_ts(file_path: str, source: str, language: str) -> list[CodeNode]:
    nodes: list[CodeNode] = []
    lines = _lines(source)

    def offset_to_line(offset: int) -> int:
        return source[:offset].count("\n") + 1

    seen_starts: set[int] = set()

    for pattern in _JS_FUNC_PATTERNS:
        for m in pattern.finditer(source):
            brace_pos = source.find("{", m.end())
            if brace_pos == -1 or brace_pos - m.start() > 200:
                continue
            if brace_pos in seen_starts:
                continue
            seen_starts.add(brace_pos)
            block = _extract_block(source, brace_pos)
            full = source[m.start():brace_pos + len(block)]
            start_line = offset_to_line(m.start())
            end_line = offset_to_line(m.start() + len(full))
            nodes.append(CodeNode(
                file_path=file_path, language=language,
                chunk_type="function", name=m.group(1),
                code=full[:2000], start_line=start_line, end_line=end_line,
            ))

    for m in _JS_CLASS_PATTERN.finditer(source):
        brace_pos = source.find("{", m.end())
        if brace_pos == -1:
            continue
        block = _extract_block(source, brace_pos)
        full = source[m.start():brace_pos + len(block)]
        start_line = offset_to_line(m.start())
        end_line = offset_to_line(m.start() + len(full))
        nodes.append(CodeNode(
            file_path=file_path, language=language,
            chunk_type="class", name=m.group(1),
            code=full[:3000], start_line=start_line, end_line=end_line,
        ))

    if not nodes:
        nodes.append(CodeNode(
            file_path=file_path, language=language,
            chunk_type="snippet", name=None,
            code=source[:3000], start_line=1, end_line=len(lines),
        ))
    return nodes


# ── Java Parser ───────────────────────────────────────────────────────────────

_JAVA_METHOD_PATTERN = re.compile(
    r"(?:public|private|protected|static|final|\s)+[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\{",
    re.MULTILINE,
)
_JAVA_CLASS_PATTERN = re.compile(
    r"(?:public|private|protected|abstract|\s)*class\s+(\w+)",
    re.MULTILINE,
)


def parse_java(file_path: str, source: str) -> list[CodeNode]:
    nodes: list[CodeNode] = []
    lines = _lines(source)

    def offset_to_line(offset: int) -> int:
        return source[:offset].count("\n") + 1

    for m in _JAVA_CLASS_PATTERN.finditer(source):
        brace_pos = source.find("{", m.end())
        if brace_pos == -1:
            continue
        block = _extract_block(source, brace_pos)
        start_line = offset_to_line(m.start())
        end_line = offset_to_line(m.start() + len(source[m.start():brace_pos + len(block)]))
        nodes.append(CodeNode(
            file_path=file_path, language="java",
            chunk_type="class", name=m.group(1),
            code=source[m.start():brace_pos + len(block)][:3000],
            start_line=start_line, end_line=end_line,
        ))

    for m in _JAVA_METHOD_PATTERN.finditer(source):
        brace_pos = source.rfind("{", m.start(), m.end())
        if brace_pos == -1:
            continue
        block = _extract_block(source, brace_pos)
        start_line = offset_to_line(m.start())
        end_line = offset_to_line(m.start() + len(source[m.start():brace_pos + len(block)]))
        nodes.append(CodeNode(
            file_path=file_path, language="java",
            chunk_type="function", name=m.group(1),
            code=source[m.start():brace_pos + len(block)][:2000],
            start_line=start_line, end_line=end_line,
        ))

    if not nodes:
        nodes.append(CodeNode(
            file_path=file_path, language="java",
            chunk_type="snippet", name=None,
            code=source[:3000], start_line=1, end_line=len(lines),
        ))
    return nodes


# ── Dispatcher ────────────────────────────────────────────────────────────────

def parse_file(file_path: str) -> list[CodeNode]:
    """Parse a single file into CodeNode chunks based on its extension."""
    ext = Path(file_path).suffix.lower()
    language = LANGUAGE_EXTENSIONS.get(ext)
    if language is None:
        return []

    try:
        with open(file_path, encoding="utf-8", errors="replace") as f:
            source = f.read()
    except Exception:
        return []

    if len(source.encode()) > MAX_FILE_BYTES:
        return []  # Skip very large files

    if language == "python":
        return parse_python(file_path, source)
    elif language in ("javascript", "typescript"):
        return parse_js_ts(file_path, source, language)
    elif language == "java":
        return parse_java(file_path, source)
    return []


def walk_directory(root: str, languages: list[str] | None = None) -> list[str]:
    """Recursively collect source files from a directory."""
    files = []
    root_path = Path(root)
    target_exts = {
        ext for ext, lang in LANGUAGE_EXTENSIONS.items()
        if languages is None or lang in languages
    }

    for dirpath, dirnames, filenames in os.walk(root_path):
        # Prune skip dirs
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename in SKIP_FILES:
                continue
            if Path(filename).suffix.lower() in target_exts:
                files.append(str(Path(dirpath) / filename))
    return files
