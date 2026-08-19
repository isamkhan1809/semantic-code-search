"use client";

import { useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { ChevronDown, ChevronUp, FileCode, Hash, Layers } from "lucide-react";
import clsx from "clsx";

interface CodeChunk {
  chunk_id: string;
  file_path: string;
  language: string;
  chunk_type: string;
  name: string | null;
  code: string;
  start_line: number;
  end_line: number;
  similarity_score: number;
  metadata: Record<string, unknown>;
}

interface CodeResultProps {
  result: CodeChunk;
  rank: number;
}

const LANGUAGE_COLORS: Record<string, string> = {
  python: "#3776AB",
  javascript: "#F7DF1E",
  typescript: "#3178C6",
  java: "#ED8B00",
};

const CHUNK_TYPE_ICONS: Record<string, React.ReactNode> = {
  function: <Hash className="w-3.5 h-3.5" />,
  class: <Layers className="w-3.5 h-3.5" />,
  module: <FileCode className="w-3.5 h-3.5" />,
  snippet: <FileCode className="w-3.5 h-3.5" />,
};

function ScoreBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color =
    pct >= 80 ? "#22c55e" :
    pct >= 60 ? "#9333ea" :
    pct >= 40 ? "#f59e0b" : "#6b7280";
  return (
    <div className="flex items-center gap-2 text-xs">
      <div className="w-16 h-1.5 rounded-full bg-border overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
      <span style={{ color }} className="font-semibold tabular-nums">
        {pct}%
      </span>
    </div>
  );
}

function shortPath(filePath: string, maxLen = 60): string {
  if (filePath.length <= maxLen) return filePath;
  const parts = filePath.split("/");
  // keep last 3 segments
  return "…/" + parts.slice(-3).join("/");
}

export default function CodeResult({ result, rank }: CodeResultProps) {
  const [expanded, setExpanded] = useState(rank <= 3);

  const langColor = LANGUAGE_COLORS[result.language] || "#8b949e";
  const typeIcon = CHUNK_TYPE_ICONS[result.chunk_type] || <FileCode className="w-3.5 h-3.5" />;

  // Map language to Prism identifier
  const prismLang =
    result.language === "typescript" ? "typescript" :
    result.language === "javascript" ? "javascript" :
    result.language === "python" ? "python" :
    result.language === "java" ? "java" :
    "text";

  return (
    <div
      className={clsx(
        "bg-surface border rounded-xl overflow-hidden transition-all duration-200",
        expanded ? "border-accent/30 shadow-lg shadow-accent/5" : "border-border hover:border-border/80"
      )}
    >
      {/* Header */}
      <button
        onClick={() => setExpanded((v) => !v)}
        className="w-full text-left px-5 py-4 flex items-start gap-4 hover:bg-white/[0.02] transition-colors"
      >
        {/* Rank badge */}
        <div className="flex-shrink-0 w-7 h-7 rounded-full bg-accent/10 border border-accent/20 flex items-center justify-center text-accent text-xs font-bold">
          {rank}
        </div>

        {/* Main info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            {/* Chunk type badge */}
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-accent/10 text-accent text-xs font-medium">
              {typeIcon}
              {result.chunk_type}
            </span>

            {/* Language badge */}
            <span
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium"
              style={{ backgroundColor: `${langColor}20`, color: langColor }}
            >
              {result.language}
            </span>

            {/* Name */}
            {result.name && (
              <span className="text-text font-semibold text-sm font-mono">
                {result.name}
              </span>
            )}
          </div>

          {/* File path + lines */}
          <div className="flex items-center gap-3 text-xs text-muted">
            <span className="font-mono truncate">{shortPath(result.file_path)}</span>
            <span className="flex-shrink-0">
              L{result.start_line}–{result.end_line}
            </span>
          </div>
        </div>

        {/* Score + chevron */}
        <div className="flex-shrink-0 flex items-center gap-4">
          <ScoreBar score={result.similarity_score} />
          {expanded ? (
            <ChevronUp className="w-4 h-4 text-muted" />
          ) : (
            <ChevronDown className="w-4 h-4 text-muted" />
          )}
        </div>
      </button>

      {/* Code body */}
      {expanded && (
        <div className="border-t border-border">
          {/* Metadata strip */}
          {result.metadata?.docstring && (
            <div className="px-5 py-2 bg-accent/5 border-b border-border text-xs text-muted font-mono italic">
              &quot;{String(result.metadata.docstring).slice(0, 200)}&quot;
            </div>
          )}

          <SyntaxHighlighter
            language={prismLang}
            style={vscDarkPlus}
            showLineNumbers
            startingLineNumber={result.start_line}
            customStyle={{
              margin: 0,
              borderRadius: 0,
              background: "#0d1117",
              fontSize: "0.8rem",
              lineHeight: "1.6",
            }}
            lineNumberStyle={{
              color: "#30363d",
              minWidth: "3em",
              userSelect: "none",
            }}
          >
            {result.code || "// code not available"}
          </SyntaxHighlighter>
        </div>
      )}
    </div>
  );
}
