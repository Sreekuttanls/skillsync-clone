"use client";

import { useState } from "react";
import { Search, MapPin, GraduationCap, Copy, AlignLeft } from "lucide-react";

type Researcher = {
  name: string;
  scholar_id: string;
  ai_profile_summary: string;
  similarity: number;
  relevant_works?: { title: string; citations: number }[];
};

export default function Home() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<Researcher[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query) return;

    setLoading(true);
    setHasSearched(true);

    try {
      const res = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });

      const data = await res.json();
      if (res.ok) {
        setResults(data.results || []);
      } else {
        console.error("Search error:", data.error);
        setResults([]);
      }
    } catch (err) {
      console.error(err);
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white selection:bg-indigo-500/30 font-sans">
      <nav className="border-b border-white/10 mx-auto px-6 py-4 flex items-center justify-between sticky top-0 bg-[#0a0a0a]/80 backdrop-blur-md z-10">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center font-bold text-xl">
            S
          </div>
          <span className="font-semibold text-lg tracking-tight">SkillSync</span>
        </div>
        <div className="text-sm font-medium text-gray-400 hover:text-white transition-colors cursor-pointer">
          Login
        </div>
      </nav>

      <main className="max-w-4xl mx-auto px-6 pt-20 pb-24">
        {/* Header Section */}
        <div className="text-center mb-16 space-y-4">
          <h1 className="text-5xl md:text-6xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-emerald-400 to-teal-600">
            Find elite researchers on the fly
          </h1>
          <p className="text-xl text-gray-400 max-w-2xl mx-auto">
            Describe the research expertise you need. We'll scour millions of open-access papers instantly to bring you the top minds.
          </p>
        </div>

        {/* Search Bar */}
        <div className="relative group max-w-2xl mx-auto">
          <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 rounded-2xl blur opacity-25 group-hover:opacity-40 transition duration-500"></div>
          <form onSubmit={handleSearch} className="relative flex items-center">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. Senior systems engineer, expert in async Rust and lock-free data structures..."
              className="w-full bg-[#171717] border border-white/10 text-white placeholder-gray-500 rounded-xl py-5 pl-14 pr-32 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-all text-lg shadow-2xl shadow-black/50"
            />
            <div className="absolute left-5 text-gray-400">
              <Search size={22} />
            </div>
            <button
              type="submit"
              disabled={loading || !query}
              className="absolute right-3 bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-lg px-6 py-2.5 transition-colors disabled:opacity-50 flex items-center gap-2"
            >
              {loading ? (
                <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                "Search"
              )}
            </button>
          </form>
        </div>

        {/* Results Section */}
        {hasSearched && (
          <div className="mt-20 space-y-6">
            <h2 className="text-xl font-semibold text-gray-200 border-b border-white/10 pb-4 flex items-center justify-between">
              <span>Top Academic Matches</span>
              <span className="text-sm font-normal text-gray-500">
                Found {results.length} researchers
              </span>
            </h2>

            {loading ? (
              <div className="space-y-4">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="animate-pulse bg-[#171717] border border-white/5 rounded-xl h-40 w-full" />
                ))}
              </div>
            ) : results.length > 0 ? (
              <div className="space-y-6">
                {results.map((candidate, idx) => (
                  <div
                    key={candidate.scholar_id || idx}
                    className="p-6 bg-[#171717] rounded-xl border border-white/5 hover:border-teal-500/50 transition-colors shadow-xl"
                  >
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex gap-4 items-center">
                        <div className="w-12 h-12 rounded-full bg-gradient-to-tr from-teal-800 to-emerald-700 p-0.5">
                           <img 
                              src={`https://ui-avatars.com/api/?background=333&color=fff&name=${candidate.name || 'Researcher'}`} 
                              alt={candidate.name}
                              className="w-full h-full rounded-full object-cover"
                           />
                        </div>
                        <div>
                          <h3 className="text-xl font-bold text-white flex items-center gap-2">
                            {candidate.name}
                          </h3>
                          <div className="flex items-center gap-4 text-sm text-gray-400 mt-1">
                            <span className="flex items-center gap-1">
                              <GraduationCap size={14} />
                              OpenAlex ID: {candidate.scholar_id}
                            </span>
                          </div>
                        </div>
                      </div>
                      
                      {/* Match Score Badge */}
                      <div className="flex flex-col items-end">
                        <div className="px-3 py-1 bg-teal-500/10 text-teal-400 border border-teal-500/20 rounded-full text-sm font-medium flex items-center gap-1.5">
                          <span className="w-2 h-2 rounded-full bg-teal-500 animate-pulse"></span>
                          {(candidate.similarity * 100).toFixed(0)}% AI Match
                        </div>
                      </div>
                    </div>

                    <div className="space-y-3">
                      <div className="flex items-start gap-2">
                        <AlignLeft size={16} className="text-gray-500 mt-1 shrink-0" />
                        <p className="text-gray-300 text-sm leading-relaxed">
                          {candidate.ai_profile_summary}
                        </p>
                      </div>
                    </div>
                    
                    {candidate.relevant_works && candidate.relevant_works.length > 0 && (
                      <div className="mt-5 space-y-3">
                        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-2">
                          <Copy size={14} />
                          Relevant Works
                        </h4>
                        <div className="space-y-2">
                          {candidate.relevant_works.map((work, i) => (
                            <div key={i} className="bg-white/5 border border-white/10 rounded-lg p-3 flex justify-between items-start gap-4 hover:border-white/20 transition-colors">
                              <span className="text-sm text-gray-200 leading-snug line-clamp-2" title={work.title}>{work.title}</span>
                              <span className="text-xs text-gray-400 whitespace-nowrap bg-black/30 px-2 py-1 rounded-md border border-white/5 font-medium">
                                {work.citations} citations
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    <div className="mt-6 pt-4 border-t border-white/5 flex items-center justify-end gap-3">
                      <a 
                        href={`https://openalex.org/${candidate.scholar_id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-4 py-2 text-sm font-medium text-gray-400 hover:text-white hover:bg-white/5 rounded-lg transition-colors cursor-pointer"
                      >
                        View Full Profile
                      </a>
                      <button className="px-4 py-2 text-sm font-medium bg-white text-black rounded-lg hover:bg-gray-200 transition-colors">
                        Draft Outreach
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-20">
                <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-white/5 mb-4">
                  <Search size={24} className="text-gray-400" />
                </div>
                <h3 className="text-xl font-medium text-gray-200 mb-2">No active researchers found</h3>
                <p className="text-gray-500">Try broadening your search query.</p>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
