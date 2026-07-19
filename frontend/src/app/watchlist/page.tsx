"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Auction } from "@/types";

export default function WatchlistPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [auctions, setAuctions] = useState<Auction[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && !user) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      try {
        const res = await api.get<Auction[]>("/api/v1/auctions/watchlist");
        setAuctions(res);
      } catch {
        setError("Failed to load watchlist");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  async function handleRemove(auctionId: number) {
    await api.post(`/api/v1/auctions/${auctionId}/watch`);
    setAuctions((prev) => prev.filter((a) => a.id !== auctionId));
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen animate-fade-in">
      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">Watchlist</h1>

        {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="card overflow-hidden">
                <div className="h-48 bg-gray-100" />
                <div className="p-4 space-y-2">
                  <div className="h-4 w-3/4 rounded bg-gray-100" />
                  <div className="h-4 w-1/2 rounded bg-gray-100" />
                </div>
              </div>
            ))}
          </div>
        ) : auctions.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            Your watchlist is empty. <Link href="/auctions" className="text-primary-600 hover:underline">Browse auctions</Link>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {auctions.map((auction) => (
              <div key={auction.id} className="card overflow-hidden">
                <Link href={`/auctions/${auction.id}`}>
                  <div className="h-48 bg-gray-100 flex items-center justify-center text-gray-400">
                    {auction.product?.images?.[0] ? (
                      <img src={auction.product.images[0].url} alt={auction.product.title} className="h-full w-full object-cover" />
                    ) : (
                      <span>No image</span>
                    )}
                  </div>
                </Link>
                <div className="p-4 space-y-2">
                  <Link href={`/auctions/${auction.id}`} className="font-semibold text-gray-900 hover:underline">
                    {auction.product?.title || `Auction #${auction.id}`}
                  </Link>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-gray-900">{formatCents(auction.current_price)}</span>
                    <span className="text-gray-500">{auction.bid_count} bid{auction.bid_count !== 1 ? "s" : ""}</span>
                  </div>
                  <div className="text-xs text-gray-500">
                    Ends {formatDateTime(auction.end_time)}
                  </div>
                  <button onClick={() => handleRemove(auction.id)} className="text-xs text-red-600 hover:underline mt-1">
                    Remove from watchlist
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
