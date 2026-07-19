"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Auction } from "@/types";

export default function MyBidsPage() {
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
        const res = await api.get<Auction[]>("/api/v1/auctions/my-bids");
        setAuctions(res);
      } catch {
        setError("Failed to load bids");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  if (loading || !user) return null;

  return (
    <main className="min-h-screen animate-fade-in">
      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">My Bids</h1>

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
            You haven&apos;t placed any bids yet. <Link href="/auctions" className="text-primary-600 hover:underline">Browse auctions</Link>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {auctions.map((auction) => (
              <Link
                key={auction.id}
                href={`/auctions/${auction.id}`}
                className="card overflow-hidden hover:shadow-md transition-shadow"
              >
                <div className="h-48 bg-gray-100 flex items-center justify-center text-gray-400">
                  {auction.product?.images?.[0] ? (
                    <img src={auction.product.images[0].url} alt={auction.product.title} className="h-full w-full object-cover" />
                  ) : (
                    <span>No image</span>
                  )}
                </div>
                <div className="p-4 space-y-2">
                  <h3 className="font-semibold text-gray-900">{auction.product?.title || `Auction #${auction.id}`}</h3>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-gray-900">{formatCents(auction.current_price)}</span>
                    <span className="text-gray-500">{auction.bid_count} bid{auction.bid_count !== 1 ? "s" : ""}</span>
                  </div>
                  <div className="text-xs text-gray-500">
                    {auction.status === "LIVE" ? `Ends ${formatDateTime(auction.end_time)}` : `Status: ${auction.status}`}
                  </div>
                  <span className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${
                    auction.status === "LIVE" ? "bg-green-100 text-green-700" :
                    auction.status === "SOLD" ? "bg-purple-100 text-purple-700" :
                    auction.status === "UNSOLD" ? "bg-yellow-100 text-yellow-700" :
                    auction.status === "CANCELLED" ? "bg-red-100 text-red-700" :
                    "bg-gray-100 text-gray-600"
                  }`}>
                    {auction.status}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
