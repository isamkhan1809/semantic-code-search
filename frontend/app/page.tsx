"use client";

import { useState, useCallback } from "react";
import { Code2, Github, Folder } from "lucide-react";
import SearchBar from "@/components/SearchBar";
import CodeResult from "@/components/CodeResult";
import IndexStatus from "@/components/IndexStatus";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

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

interface SearchResponse {
  query: string;
  results: CodeChunk[];
  total_results: number;
  collection_name: string;
}

const EXAMPLE_QUERIES = [
  "function that validates email address",
  "class that handles database connections",
  "async function for HTTP requests",
  "error handling middleware",
  "authentication JWT token",
  "parse JSON configuration file",
];

export default function HomePage() {
  const [results, setResults] = useState<CodeChunk[]>([]);
  const [query, setQuery] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [indexPath, setIndexPath] = useState("");
  const [isIndexing, setIsIndexing] = useState(false);
  const [indexMessage, setIndexMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"search" | "index">("search");

  const handleSearch = useCallback(async (q: string) => {
    if (!q.trim()) return;
    setIsSearching(true);
    setSearchError(null);
    setHasSearched(true);
    setQuery(q);

    try {
      const res = await fetch(`${API_URL}/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, n_results: 10 }),
      });
      if (!res.ok) throw new Error(`Search failed: ${res.statusText}`);
      const data: SearchResponse = await res.json();
      setResults(data.results);
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : "Search failed");
      setResults([]);
    } finally {
      setIsSearching(false);
    }
  }, []);

  const handleIndex = useCallback(async () => {
    if (!indexPath.trim()) return;
    setIsIndexing(true);
    setIndexMessage(null);

    try {
      const res = await fetch(`${API_URL}/index`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: indexPath, force_reindex: false }),
      });
      if (!res.ok) throw new Error(`Indexing failed: ${res.statusText}`);
      const data = await res.json();
      setIndexMessage(`Indexed ${data.total_chunks} chunks from ${data.indexed_files} files`);
    } catch (err) {
      setIndexMessage(`Error: ${err instanceof Error ? err.message : "Indexing failed"}`);
    } finally {
      setIsIndexing(false);
    }
  }, [indexPath]);

  return (
    <div className="min-h-screen relative">
      {/* Header */}
      <header className="border-b border-border bg-surface/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-accent/10 border border-accent/20">
              <Code2 className="w-5 h-5 text-accent" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-text">Semantic Code Search</h1>
              <p className="text-xs text-muted">AI-powered natural language code search</p>
            </div>
          </div>
          <IndexStatus apiUrl={API_URL} />
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-10">
        {/* Hero */}
        {!hasSearched && (
          <div className="text-center mb-12 animate-fade-in">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-accent/10 border border-accent/20 text-accent text-sm mb-6">
              <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
              Powered by OpenAI text-embedding-3-small
            </div>
            <h2 className="text-4xl font-bold text-text mb-4">
              Search code with{" "}
              <span className="text-accent">natural language</span>
            </h2>
            <p className="text-muted text-lg max-w-xl mx-auto">
              Describe what you&apos;re looking for in plain English. The AI finds the most
              semantically similar functions, classes, and code snippets in your codebase.
            </p>
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-1 mb-6 p-1 bg-surface rounded-lg border border-border w-fit">
          <button
            onClick={() => setActiveTab("search")}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
              activeTab === "search"
                ? "bg-accent text-white"
                : "text-muted hover:text-text"
            }`}
          >
            Search
          </button>
          <button
            onClick={() => setActiveTab("index")}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
              activeTab === "index"
                ? "bg-accent text-white"
                : "text-muted hover:text-text"
            }`}
          >
            Index Codebase
          </button>
        </div>

        {/* Search Tab */}
        {activeTab === "search" && (
          <div>
            <SearchBar onSearch={handleSearch} isLoading={isSearching} />

            {/* Example queries */}
            {!hasSearched && (
              <div className="mt-8 animate-fade-in">
                <p className="text-muted text-sm mb-3">Try these examples:</p>
                <div className="flex flex-wrap gap-2">
                  {EXAMPLE_QUERIES.map((eq) => (
                    <button
                      key={eq}
                      onClick={() => handleSearch(eq)}
                      className="px-3 py-1.5 rounded-full bg-surface border border-border text-sm text-muted hover:text-accent hover:border-accent/50 transition-all"
                    >
                      {eq}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Error */}
            {searchError && (
              <div className="mt-6 p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                {searchError}
              </div>
            )}

            {/* Results */}
            {hasSearched && !isSearching && (
              <div className="mt-8 animate-slide-up">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-text font-semibold">
                    {results.length > 0
                      ? `${results.length} results for "${query}"`
                      : `No results for "${query}"`}
                  </h3>
                  {results.length > 0 && (
                    <span className="text-xs text-muted">
                      Sorted by semantic similarity
                    </span>
                  )}
                </div>

                {results.length === 0 && !searchError && (
                  <div className="text-center py-16 text-muted">
                    <Code2 className="w-12 h-12 mx-auto mb-4 opacity-30" />
                    <p>No matching code found.</p>
                    <p className="text-sm mt-1">
                      Make sure you&apos;ve indexed a codebase first.
                    </p>
                  </div>
                )}

                <div className="space-y-4">
                  {results.map((result, idx) => (
                    <CodeResult key={result.chunk_id} result={result} rank={idx + 1} />
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Index Tab */}
        {activeTab === "index" && (
          <div className="animate-fade-in">
            <div className="bg-surface border border-border rounded-xl p-6">
              <h3 className="text-text font-semibold mb-4">Index a Codebase</h3>

              <div className="space-y-4">
                <div>
                  <label className="text-sm text-muted mb-2 block">
                    Local path or GitHub URL
                  </label>
                  <div className="flex gap-3">
                    <input
                      type="text"
                      value={indexPath}
                      onChange={(e) => setIndexPath(e.target.value)}
                      placeholder="/path/to/your/project  or  https://github.com/user/repo"
                      className="flex-1 bg-background border border-border rounded-lg px-4 py-3 text-sm text-text placeholder-muted search-input"
                    />
                    <button
                      onClick={handleIndex}
                      disabled={isIndexing || !indexPath.trim()}
                      className="px-6 py-3 bg-accent hover:bg-accent-dark disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg text-sm font-medium transition-all"
                    >
                      {isIndexing ? "Indexing…" : "Index"}
                    </button>
                  </div>
                </div>

                {isIndexing && (
                  <div className="flex items-center gap-3 text-sm text-muted">
                    <div className="w-4 h-4 border-2 border-accent border-t-transparent rounded-full animate-spin" />
                    Parsing and embedding code chunks…
                  </div>
                )}

                {indexMessage && (
                  <div className={`p-4 rounded-lg text-sm ${
                    indexMessage.startsWith("Error")
                      ? "bg-red-500/10 border border-red-500/20 text-red-400"
                      : "bg-green-500/10 border border-green-500/20 text-green-400"
                  }`}>
                    {indexMessage}
                  </div>
                )}

                {/* Quick examples */}
                <div className="mt-6 pt-6 border-t border-border">
                  <p className="text-xs text-muted mb-3">Quick index examples:</p>
                  <div className="space-y-2">
                    {[
                      { icon: <Folder className="w-4 h-4" />, path: "/path/to/your/project" },
                      { icon: <Github className="w-4 h-4" />, path: "https://github.com/tiangolo/fastapi" },
                      { icon: <Github className="w-4 h-4" />, path: "https://github.com/pallets/flask" },
                    ].map(({ icon, path }) => (
                      <button
                        key={path}
                        onClick={() => setIndexPath(path)}
                        className="flex items-center gap-2 text-sm text-muted hover:text-accent transition-colors"
                      >
                        {icon}
                        <span className="font-mono">{path}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
