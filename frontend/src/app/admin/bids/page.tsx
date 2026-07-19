"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";

interface AdminBid {
  id: number;
  auction_id: number;
  user_id: number;
  amount: number;
  created_at: string;
  user_email: string | null;
  user_name: string | null;
  auction_title: string | null;
}

interface PaginatedBids {
  items: AdminBid[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export default function AdminBidsPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [bids, setBids] = useState<AdminBid[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  async function load() {
    setFetching(true);
    try {
      const params = new URLSearchParams();
      params.set("page_size", "100");
      if (search) params.set("search", search);
      const res = await api.get<PaginatedBids>(`/api/v1/bids/admin?${params.toString()}`);
      setBids(res.items);
    } catch {
      setError("Failed to load bids");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    load();
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/auctions" className="text-sm text-gray-600 hover:text-gray-900">Auctions</Link>
              <Link href="/admin/orders" className="text-sm text-gray-600 hover:text-gray-900">Orders</Link>
              <Link href="/admin/payments" className="text-sm text-gray-600 hover:text-gray-900">Payments</Link>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">All Bids</h1>

        <form onSubmit={handleSearch} className="mb-6 flex gap-2">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by user email, name, or auction title..."
            className="flex-1 border rounded-lg px-4 py-2 text-sm"
          />
          <button type="submit" className="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700">
            Search
          </button>
        </form>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => <div key={i} className="card p-4"><div className="h-5 w-1/3 bg-gray-100 rounded" /></div>)}
          </div>
        ) : bids.length === 0 ? (
          <div className="text-center py-16 text-gray-500">No bids found</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">#</th>
                  <th className="pb-3 font-medium text-gray-500">User</th>
                  <th className="pb-3 font-medium text-gray-500">Email</th>
                  <th className="pb-3 font-medium text-gray-500">Auction</th>
                  <th className="pb-3 font-medium text-gray-500">Amount</th>
                  <th className="pb-3 font-medium text-gray-500">Date</th>
                </tr>
              </thead>
              <tbody>
                {bids.map((b) => (
                  <tr key={b.id} className="border-b last:border-0">
                    <td className="py-3 pr-4 font-medium text-gray-900">{b.id}</td>
                    <td className="py-3 pr-4 text-gray-500">{b.user_name || `User #${b.user_id}`}</td>
                    <td className="py-3 pr-4 text-gray-500">{b.user_email || "—"}</td>
                    <td className="py-3 pr-4 text-gray-900 max-w-[250px] truncate">
                      {b.auction_title || `Auction #${b.auction_id}`}
                    </td>
                    <td className="py-3 pr-4 text-gray-900">{formatCents(b.amount)}</td>
                    <td className="py-3 pr-4 text-gray-500 whitespace-nowrap">{formatDateTime(b.created_at)}</td>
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
