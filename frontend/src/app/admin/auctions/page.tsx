"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Auction, PaginatedResponse } from "@/types";

export default function AdminAuctionsPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [auctions, setAuctions] = useState<Auction[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  async function load() {
    setFetching(true);
    try {
      const url = filter ? `/api/v1/auctions?status_filter=${filter}&page_size=100` : "/api/v1/auctions?page_size=100";
      const res = await api.get<PaginatedResponse<Auction>>(url);
      setAuctions(res.items);
    } catch {
      setError("Failed to load auctions");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user, filter]);

  async function handleAction(auctionId: number, action: "start" | "end" | "cancel") {
    setError("");
    try {
      await api.post(`/api/v1/auctions/${auctionId}/${action}`);
      await load();
    } catch {
      setError(`Failed to ${action} auction`);
    }
  }

  if (loading || !user) return null;

  const filters = ["", "DRAFT", "SCHEDULED", "LIVE", "ENDED", "SOLD", "UNSOLD", "CANCELLED"];

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/categories" className="text-sm text-gray-600 hover:text-gray-900">Categories</Link>
              <span className="text-sm text-gray-600">{user.first_name}</span>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Manage Auctions</h1>
          <Link href="/admin/auctions/new" className="btn-primary">+ New Auction</Link>
        </div>

        <div className="flex gap-2 mb-6 overflow-x-auto">
          {filters.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 text-sm rounded-full border transition-colors ${
                filter === f ? "bg-primary-600 text-white border-primary-600" : "bg-white text-gray-600 border-gray-300 hover:bg-gray-50"
              }`}
            >
              {f || "All"}
            </button>
          ))}
        </div>

        {error && (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>
        )}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="card p-4"><div className="h-5 w-1/3 bg-gray-100 rounded" /></div>
            ))}
          </div>
        ) : auctions.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            No auctions yet. <Link href="/admin/auctions/new" className="text-primary-600 hover:underline">Create one</Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">Product</th>
                  <th className="pb-3 font-medium text-gray-500">Status</th>
                  <th className="pb-3 font-medium text-gray-500">Price</th>
                  <th className="pb-3 font-medium text-gray-500">Bids</th>
                  <th className="pb-3 font-medium text-gray-500">Start</th>
                  <th className="pb-3 font-medium text-gray-500">End</th>
                  <th className="pb-3 font-medium text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {auctions.map((a) => (
                  <tr key={a.id} className="border-b last:border-0">
                    <td className="py-3 pr-4 font-medium text-gray-900">{a.product?.title || `#${a.id}`}</td>
                    <td className="py-3 pr-4">
                      <span className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${
                        a.status === "LIVE" ? "bg-green-100 text-green-700" :
                        a.status === "DRAFT" ? "bg-gray-100 text-gray-600" :
                        a.status === "SCHEDULED" ? "bg-blue-100 text-blue-700" :
                        a.status === "SOLD" ? "bg-purple-100 text-purple-700" :
                        a.status === "UNSOLD" ? "bg-yellow-100 text-yellow-700" :
                        "bg-red-100 text-red-700"
                      }`}>{a.status}</span>
                    </td>
                    <td className="py-3 pr-4 text-gray-900">{formatCents(a.current_price)}</td>
                    <td className="py-3 pr-4 text-gray-500">{a.bid_count}</td>
                    <td className="py-3 pr-4 text-gray-500">{formatDateTime(a.start_time)}</td>
                    <td className="py-3 pr-4 text-gray-500">{formatDateTime(a.end_time)}</td>
                    <td className="py-3">
                      <div className="flex gap-2 flex-wrap">
                        <Link href={`/admin/auctions/${a.id}`} className="text-sm text-gray-600 hover:underline">Edit</Link>
                        {a.status === "DRAFT" && (
                          <button onClick={() => handleAction(a.id, "start")} className="text-sm text-primary-600 hover:underline">Start</button>
                        )}
                        {a.status === "LIVE" && (
                          <button onClick={() => handleAction(a.id, "end")} className="text-sm text-orange-600 hover:underline">End</button>
                        )}
                        {(a.status === "DRAFT" || a.status === "SCHEDULED") && (
                          <button onClick={() => handleAction(a.id, "cancel")} className="text-sm text-red-600 hover:underline">Cancel</button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
