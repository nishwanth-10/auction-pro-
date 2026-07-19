"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Order, PaginatedResponse } from "@/types";

export default function AdminOrdersPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [orders, setOrders] = useState<Order[]>([]);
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
      const url = filter ? `/api/v1/orders/admin?status_filter=${filter}&page_size=100` : "/api/v1/orders/admin?page_size=100";
      const res = await api.get<PaginatedResponse<Order>>(url);
      setOrders(res.items);
    } catch {
      setError("Failed to load orders");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user, filter]);

  async function handleUpdateStatus(orderId: number, status: string) {
    try {
      await api.patch(`/api/v1/orders/${orderId}`, { status });
      await load();
    } catch {
      setError("Failed to update order");
    }
  }

  if (loading || !user) return null;

  const filters = ["", "PAYMENT_PENDING", "PAID", "PROCESSING", "READY_FOR_PICKUP", "READY_TO_SHIP", "SHIPPED", "COMPLETED", "CANCELLED"];

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/auctions" className="text-sm text-gray-600 hover:text-gray-900">Auctions</Link>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">Manage Orders</h1>

        <div className="flex gap-2 mb-6 overflow-x-auto">
          {filters.map((f) => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-3 py-1 text-sm rounded-full border whitespace-nowrap ${
                filter === f ? "bg-primary-600 text-white border-primary-600" : "bg-white text-gray-600 border-gray-300"
              }`}
            >{f.replace(/_/g, " ") || "All"}</button>
          ))}
        </div>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => <div key={i} className="card p-4"><div className="h-5 w-1/3 bg-gray-100 rounded" /></div>)}
          </div>
        ) : orders.length === 0 ? (
          <div className="text-center py-16 text-gray-500">No orders found</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">#</th>
                  <th className="pb-3 font-medium text-gray-500">User</th>
                  <th className="pb-3 font-medium text-gray-500">Product</th>
                  <th className="pb-3 font-medium text-gray-500">Total</th>
                  <th className="pb-3 font-medium text-gray-500">Fulfillment</th>
                  <th className="pb-3 font-medium text-gray-500">Status</th>
                  <th className="pb-3 font-medium text-gray-500">Date</th>
                  <th className="pb-3 font-medium text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.id} className="border-b last:border-0">
                    <td className="py-3 pr-4 font-medium text-gray-900">{o.id}</td>
                    <td className="py-3 pr-4 text-gray-500">{o.user_id}</td>
                    <td className="py-3 pr-4 text-gray-900 max-w-[200px] truncate">
                      {o.auction?.product?.title || `Auction #${o.auction_id}`}
                    </td>
                    <td className="py-3 pr-4 text-gray-900">{formatCents(o.total)}</td>
                    <td className="py-3 pr-4 text-gray-500">{o.fulfillment_type || "—"}</td>
                    <td className="py-3 pr-4">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                        o.status === "PAYMENT_PENDING" ? "bg-yellow-100 text-yellow-700" :
                        o.status === "COMPLETED" ? "bg-green-100 text-green-700" :
                        "bg-blue-100 text-blue-700"
                      }`}>{o.status.replace(/_/g, " ")}</span>
                    </td>
                    <td className="py-3 pr-4 text-gray-500 whitespace-nowrap">{formatDateTime(o.created_at)}</td>
                    <td className="py-3">
                      <select
                        className="text-xs border rounded px-1 py-0.5"
                        value={o.status}
                        onChange={(e) => handleUpdateStatus(o.id, e.target.value)}
                      >
                        {filters.filter(Boolean).map((s) => (
                          <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
                        ))}
                      </select>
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
