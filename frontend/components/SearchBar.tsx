"use client";

import { useState, useRef, useCallback } from "react";
import { Search, Loader2 } from "lucide-react";

interface SearchBarProps {
  onSearch: (query: string) => void;
  isLoading: boolean;
  placeholder?: string;
}

export default function SearchBar({
  onSearch,
  isLoading,
  placeholder = 'Search code... e.g. "function that validates email"',
}: SearchBarProps) {
  const [value, setValue] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = useCallback(
    (e?: React.FormEvent) => {
      e?.preventDefault();
      if (value.trim() && !isLoading) {
        onSearch(value.trim());
      }
    },
    [value, isLoading, onSearch]
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") handleSubmit();
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="relative group">
        {/* Glow ring on focus */}
        <div className="absolute -inset-0.5 rounded-2xl bg-gradient-to-r from-accent to-accent-light opacity-0 group-focus-within:opacity-30 transition-opacity blur-sm" />

        <div className="relative flex items-center bg-surface border border-border group-focus-within:border-accent/50 rounded-2xl transition-all">
          {/* Icon */}
          <div className="pl-5 pr-3 flex-shrink-0">
            {isLoading ? (
              <Loader2 className="w-5 h-5 text-accent animate-spin" />
            ) : (
              <Search className="w-5 h-5 text-muted group-focus-within:text-accent transition-colors" />
            )}
          </div>

          {/* Input */}
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            className="flex-1 bg-transparent py-4 pr-4 text-text placeholder-muted text-base outline-none font-mono"
            autoFocus
            disabled={isLoading}
          />

          {/* Submit button */}
          <button
            type="submit"
            disabled={!value.trim() || isLoading}
            className="mr-2 px-5 py-2.5 bg-accent hover:bg-accent-dark disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-xl text-sm font-semibold transition-all flex-shrink-0"
          >
            Search
          </button>
        </div>
      </div>

      {/* Keyboard hint */}
      <p className="mt-2 text-xs text-muted text-center">
        Press <kbd className="px-1.5 py-0.5 rounded bg-surface border border-border text-xs">Enter</kbd>{" "}
        or click Search
      </p>
    </form>
  );
}
