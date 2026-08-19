"use client";

import { useEffect, useState } from "react";
import { Database, RefreshCw } from "lucide-react";

interface StatusData {
  total_chunks: number;
  files_indexed: number;
  languages: Record<string, number>;
  embedding_model: string;
  status: string;
}

interface IndexStatusProps {
  apiUrl: string;
}

export default function IndexStatus({ apiUrl }: IndexStatusProps) {
  const [status, setStatus] = useState<StatusData | null>(null);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${apiUrl}/status`);
      if (res.ok) {
        const data = await res.json();
        setStatus(data);
      }
    } catch {
      // API not available
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    // Refresh every 30 seconds
    const interval = setInterval(fetchStatus, 30_000);
    return () => clearInterval(interval);
  }, [apiUrl]);

  const isReady = status && status.total_chunks > 0;

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface border border-border hover:border-accent/30 transition-all text-sm"
      >
        <div
          className={`w-2 h-2 rounded-full ${
            isReady ? "bg-green-500 animate-pulse-slow" : "bg-border"
          }`}
        />
        <Database className="w-4 h-4 text-muted" />
        <span className="text-muted">
          {status ? `${status.total_chunks.toLocaleString()} chunks` : "No index"}
        </span>
        {loading && (
          <RefreshCw className="w-3 h-3 text-muted animate-spin" />
        )}
      </button>

      {open && status && (
        <div className="absolute right-0 top-full mt-2 w-72 bg-surface border border-border rounded-xl shadow-2xl shadow-black/50 p-4 z-50">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-semibold text-text">Index Status</span>
            <button
              onClick={fetchStatus}
              className="text-muted hover:text-accent transition-colors"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-muted">Status</span>
              <span className={isReady ? "text-green-400" : "text-yellow-400"}>
                {status.status}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Total chunks</span>
              <span className="text-text font-mono">{status.total_chunks.toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Files indexed</span>
              <span className="text-text font-mono">{status.files_indexed.toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Embedding model</span>
              <span className="text-accent font-mono truncate max-w-[160px] text-right">
                {status.embedding_model.split("/").pop()}
              </span>
            </div>

            {Object.keys(status.languages).length > 0 && (
              <div className="pt-2 mt-2 border-t border-border">
                <span className="text-muted block mb-1">Languages</span>
                <div className="space-y-1">
                  {Object.entries(status.languages)
                    .sort(([, a], [, b]) => b - a)
                    .map(([lang, count]) => (
                      <div key={lang} className="flex justify-between">
                        <span className="text-text capitalize">{lang}</span>
                        <span className="text-muted font-mono">{count}</span>
                      </div>
                    ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
