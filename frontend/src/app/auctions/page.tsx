"use client";

import { useEffect, useState, useMemo } from "react";
import { api } from "@/lib/api";
import { AuctionCard } from "@/components/ui/AuctionCard";
import { Skeleton } from "@/components/ui/Skeleton";
import type { Auction, PaginatedResponse } from "@/types";

type Tab = "LIVE" | "SCHEDULED" | "ENDED";
type SortKey = "newest" | "price_asc" | "price_desc" | "bids";

export default function AuctionsPage() {
  const [auctions, setAuctions] = useState<Auction[]>([]);
  const [tab, setTab] = useState<Tab>("LIVE");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<SortKey>("newest");
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      setFetching(true);
      setError("");
      try {
        const res = await api.get<PaginatedResponse<Auction>>(
          `/api/v1/auctions?status_filter=${tab}&page_size=100`
        );
        setAuctions(res.items);
      } catch {
        setError("Failed to load auctions");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [tab]);

  const filtered = useMemo(() => {
    let list = auctions;
    if (search.trim()) {
      const q = search.toLowerCase();
      list = list.filter((a) => (a.product?.title ?? "").toLowerCase().includes(q));
    }
    switch (sort) {
      case "price_asc": return [...list].sort((a, b) => a.current_price - b.current_price);
      case "price_desc": return [...list].sort((a, b) => b.current_price - a.current_price);
      case "bids": return [...list].sort((a, b) => b.bid_count - a.bid_count);
      default: return list;
    }
  }, [auctions, search, sort]);

  const tabs: { key: Tab; label: string; icon?: React.ReactNode }[] = [
    { key: "LIVE", label: "Live Now", icon: <span className="h-2 w-2 rounded-full bg-green-500 animate-pulse-dot" /> },
    { key: "SCHEDULED", label: "Upcoming" },
    { key: "ENDED", label: "Ended" },
  ];

  return (
    <main className="min-h-screen animate-fade-in">
      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Auctions</h1>
          <p className="mt-1 text-sm text-gray-500">
            {filtered.length} auction{filtered.length !== 1 ? "s" : ""} found
          </p>
        </div>

        {/* Tabs */}
        <div className="flex items-center gap-1 mb-6 border-b">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-all duration-200 ${
                tab === t.key
                  ? "border-primary-600 text-primary-600"
                  : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
              }`}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>

        {/* Search + Sort */}
        <div className="flex flex-col sm:flex-row gap-3 mb-6">
          <div className="relative flex-1">
            <svg className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              type="text"
              placeholder="Search auctions..."
              className="input pl-10"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="input sm:w-48"
            value={sort}
            onChange={(e) => setSort(e.target.value as SortKey)}
          >
            <option value="newest">Newest first</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="bids">Most Bids</option>
          </select>
        </div>

        {error && (
          <div className="rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-700 mb-6">{error}</div>
        )}

        {fetching ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="card overflow-hidden">
                <Skeleton className="h-52 rounded-none" />
                <div className="p-4 space-y-3">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-4 w-1/2" />
                  <Skeleton className="h-8 w-1/3" />
                </div>
              </div>
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="card p-16 text-center">
            <svg className="mx-auto h-12 w-12 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <h3 className="mt-4 text-lg font-semibold text-gray-900">No auctions found</h3>
            <p className="mt-1 text-sm text-gray-500">
              {search ? `No results for "${search}"` : "No auctions in this category"}
            </p>
            {search && (
              <button onClick={() => setSearch("")} className="btn-secondary mt-4 btn-sm">
                Clear search
              </button>
            )}
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((auction, i) => (
              <AuctionCard key={auction.id} auction={auction} index={i} />
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
