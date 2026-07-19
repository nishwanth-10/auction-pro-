"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { auctionsApi, ordersApi } from "@/services/api";
import { formatCents } from "@/lib/utils";
import { Skeleton } from "@/components/ui/Skeleton";
import type { Auction, Order } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState<"overview" | "bids" | "orders">("overview");
  const [myBids, setMyBids] = useState<Auction[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [fetching, setFetching] = useState(true);

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      setFetching(true);
      try {
        const [bidsRes, ordersRes] = await Promise.all([
          auctionsApi.myBids(),
          ordersApi.list(),
        ]);
        setMyBids(bidsRes);
        setOrders(ordersRes.items);
      } catch {
        // silent
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  if (loading || !user) return null;

  const activeBids = myBids.filter((a) => a.status === "LIVE");
  const wonAuctions = myBids.filter((a) => a.status === "SOLD");
  const lostAuctions = myBids.filter((a) => a.status === "UNSOLD");

  const tabs = [
    { key: "overview" as const, label: "Overview", icon: "📊" },
    { key: "bids" as const, label: "My Bids", icon: "🏷️" },
    { key: "orders" as const, label: "Orders", icon: "📦" },
  ];

  return (
    <main className="min-h-screen animate-fade-in">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500">Welcome back, {user.first_name}</p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 border-b mb-8">
          {tabs.map((tab) => (
            <button key={tab.key} onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-all ${
                activeTab === tab.key
                  ? "border-primary-600 text-primary-600"
                  : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
              }`}
            >
              <span>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>

        {fetching ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-28 rounded-xl" />)}
            </div>
            <Skeleton className="h-64 rounded-xl" />
          </div>
        ) : activeTab === "overview" ? (
          <div className="space-y-8">
            {/* Stats cards */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: "Active Bids", value: activeBids.length, icon: "🏷️", color: "from-blue-500 to-blue-600" },
                { label: "Won", value: wonAuctions.length, icon: "🏆", color: "from-emerald-500 to-emerald-600" },
                { label: "Lost", value: lostAuctions.length, icon: "📉", color: "from-gray-400 to-gray-500" },
                { label: "Orders", value: orders.length, icon: "📦", color: "from-purple-500 to-purple-600" },
              ].map((stat) => (
                <div key={stat.label} className="relative overflow-hidden rounded-xl bg-white border p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-500">{stat.label}</p>
                      <p className="mt-1 text-3xl font-bold text-gray-900">{stat.value}</p>
                    </div>
                    <div className={`flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br ${stat.color} text-2xl shadow-sm`}>
                      {stat.icon}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Quick Links */}
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: "Browse Auctions", href: "/auctions", icon: "🔍" },
                { label: "My Profile", href: "/profile", icon: "👤" },
                { label: "Notifications", href: "/notifications", icon: "🔔" },
                { label: "Watchlist", href: "/watchlist", icon: "👁️" },
              ].map((link) => (
                <Link key={link.href} href={link.href} className="card-hover p-4 flex items-center gap-3">
                  <span className="text-xl">{link.icon}</span>
                  <span className="text-sm font-medium text-gray-700">{link.label}</span>
                </Link>
              ))}
            </div>

            {/* Recent Activity */}
            <div className="card p-6">
              <h2 className="font-semibold text-gray-900 mb-4">Recent Activity</h2>
              {activeBids.length === 0 ? (
                <div className="py-8 text-center">
                  <p className="text-sm text-gray-500">No active bids yet</p>
                  <Link href="/auctions" className="btn-primary mt-3 btn-sm">Browse Auctions</Link>
                </div>
              ) : (
                <div className="divide-y">
                  {activeBids.slice(0, 5).map((a) => (
                    <Link key={a.id} href={`/auctions/${a.id}`} className="flex items-center justify-between py-3 hover:bg-gray-50 -mx-6 px-6 transition-colors">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-50">
                          <span className="h-2 w-2 rounded-full bg-green-500 animate-pulse-dot" />
                        </div>
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-gray-900 truncate">{a.product?.title || `Auction #${a.id}`}</p>
                          <p className="text-xs text-gray-500">{a.bid_count} bid{a.bid_count !== 1 ? "s" : ""}</p>
                        </div>
                      </div>
                      <span className="text-sm font-bold text-gray-900 ml-4">{formatCents(a.current_price)}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : activeTab === "bids" ? (
          <div className="space-y-8">
            {/* Active Bids */}
            <div>
              <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-green-500" />
                Active Bids ({activeBids.length})
              </h2>
              {activeBids.length === 0 ? (
                <div className="card p-8 text-center">
                  <p className="text-sm text-gray-500">No active bids</p>
                  <Link href="/auctions" className="btn-primary mt-3 btn-sm inline-flex">Browse Auctions</Link>
                </div>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeBids.map((a) => (
                    <Link key={a.id} href={`/auctions/${a.id}`} className="card-hover p-4 flex items-center justify-between">
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">{a.product?.title || `Auction #${a.id}`}</p>
                        <p className="text-xs text-gray-500 mt-0.5">{a.bid_count} bids</p>
                      </div>
                      <span className="text-sm font-bold text-auction-green ml-4">{formatCents(a.current_price)}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>

            {/* Won */}
            <div>
              <h2 className="font-semibold text-gray-900 mb-4">🏆 Won ({wonAuctions.length})</h2>
              {wonAuctions.length === 0 ? (
                <p className="text-sm text-gray-500">No won auctions yet</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {wonAuctions.map((a) => (
                    <Link key={a.id} href={`/checkout/${a.id}`} className="card-hover p-4 flex items-center justify-between">
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">{a.product?.title || `Auction #${a.id}`}</p>
                        <p className="text-xs text-primary-600 font-medium mt-0.5">Proceed to checkout →</p>
                      </div>
                      <span className="text-sm font-bold ml-4">{formatCents(a.current_price)}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>

            {/* Lost */}
            <div>
              <h2 className="font-semibold text-gray-900 mb-4">Lost ({lostAuctions.length})</h2>
              {lostAuctions.length === 0 ? (
                <p className="text-sm text-gray-500">No lost auctions</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {lostAuctions.map((a) => (
                    <div key={a.id} className="card p-4 flex items-center justify-between opacity-60">
                      <p className="text-sm text-gray-500 truncate">{a.product?.title || `Auction #${a.id}`}</p>
                      <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">UNSOLD</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {orders.length === 0 ? (
              <div className="card p-16 text-center">
                <svg className="mx-auto h-12 w-12 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                </svg>
                <h3 className="mt-4 text-lg font-semibold text-gray-900">No orders yet</h3>
                <p className="mt-1 text-sm text-gray-500">Win an auction to place your first order</p>
                <Link href="/auctions" className="btn-primary mt-4 inline-flex">Browse Auctions</Link>
              </div>
            ) : (
              orders.map((o) => (
                <Link key={o.id} href={`/orders/${o.id}`} className="card-hover p-5 flex items-center justify-between">
                  <div className="flex items-center gap-4 min-w-0">
                    <div className="h-12 w-12 rounded-xl bg-gray-100 flex-shrink-0 flex items-center justify-center overflow-hidden">
                      {o.auction?.product?.images?.[0] ? (
                        <img src={o.auction.product.images[0].url} alt="" className="h-full w-full object-cover" />
                      ) : (
                        <svg className="h-6 w-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                        </svg>
                      )}
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium text-gray-900 truncate">{o.auction?.product?.title || `Order #${o.id}`}</p>
                      <p className="text-sm text-gray-500">{formatCents(o.total)}</p>
                    </div>
                  </div>
                  <span className={`text-xs font-semibold px-2.5 py-1 rounded-lg ml-4 shrink-0 ${
                    o.status === "COMPLETED" ? "bg-emerald-50 text-emerald-700" :
                    o.status === "CANCELLED" ? "bg-red-50 text-red-700" :
                    o.status === "PAYMENT_PENDING" ? "bg-amber-50 text-amber-700" :
                    o.status === "SHIPPED" ? "bg-blue-50 text-blue-700" :
                    "bg-gray-50 text-gray-600"
                  }`}>{o.status.replace(/_/g, " ")}</span>
                </Link>
              ))
            )}
          </div>
        )}
      </div>
    </main>
  );
}
