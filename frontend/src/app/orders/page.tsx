"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Order, PaginatedResponse } from "@/types";

export default function OrdersPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [orders, setOrders] = useState<Order[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      setFetching(true);
      try {
        const res = await api.get<PaginatedResponse<Order>>("/api/v1/orders");
        setOrders(res.items);
      } catch {
        setError("Failed to load orders");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <section className="animate-fade-in mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">My Orders</h1>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="card p-6 space-y-3">
                <div className="h-5 w-1/3 bg-gray-100 rounded" />
                <div className="h-4 w-1/4 bg-gray-100 rounded" />
              </div>
            ))}
          </div>
        ) : orders.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            No orders yet. <Link href="/auctions" className="text-primary-600 hover:underline">Browse auctions</Link>
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => (
              <Link key={order.id} href={`/orders/${order.id}`} className="card p-6 block hover:shadow-md transition-shadow">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-gray-900">
                    {order.auction?.product?.title || `Order #${order.id}`}
                  </h3>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                    order.status === "PAYMENT_PENDING" ? "bg-yellow-100 text-yellow-700" :
                    order.status === "PAID" ? "bg-blue-100 text-blue-700" :
                    order.status === "PROCESSING" ? "bg-purple-100 text-purple-700" :
                    order.status === "SHIPPED" ? "bg-indigo-100 text-indigo-700" :
                    order.status === "COMPLETED" ? "bg-green-100 text-green-700" :
                    order.status === "CANCELLED" ? "bg-red-100 text-red-700" :
                    "bg-gray-100 text-gray-600"
                  }`}>{order.status.replace(/_/g, " ")}</span>
                </div>
                <div className="flex items-center justify-between text-sm text-gray-500">
                  <span>{formatCents(order.total)}</span>
                  <span>{formatDateTime(order.created_at)}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
