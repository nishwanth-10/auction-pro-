"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents } from "@/lib/utils";

interface Stats {
  users: number;
  products: number;
  auctions: number;
  live_auctions: number;
  bids: number;
  orders: number;
  revenue_cents: number;
}

export default function AdminDashboard() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.get<Stats>("/api/v1/admin/stats").then(setStats).catch(() => setError("Failed to load stats"));
  }, [user]);

  if (loading || !user) return null;

  const cards = [
    { label: "Users", value: stats?.users ?? 0, href: "/admin/users", color: "bg-blue-50 text-blue-700" },
    { label: "Products", value: stats?.products ?? 0, href: "/admin/products", color: "bg-purple-50 text-purple-700" },
    { label: "Live Auctions", value: stats?.live_auctions ?? 0, href: "/admin/auctions", color: "bg-green-50 text-green-700" },
    { label: "Total Auctions", value: stats?.auctions ?? 0, href: "/admin/auctions", color: "bg-indigo-50 text-indigo-700" },
    { label: "Bids", value: stats?.bids ?? 0, href: "/admin/auctions", color: "bg-orange-50 text-orange-700" },
    { label: "Orders", value: stats?.orders ?? 0, href: "/admin/orders", color: "bg-teal-50 text-teal-700" },
    { label: "Revenue", value: stats?.revenue_cents ? formatCents(stats.revenue_cents) : "$0", href: "/admin/orders", color: "bg-emerald-50 text-emerald-700" },
  ];

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/admin" className="text-xl font-bold text-gray-900">Admin Panel</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/categories" className="text-sm text-gray-600 hover:text-gray-900">Categories</Link>
              <Link href="/admin/auctions" className="text-sm text-gray-600 hover:text-gray-900">Auctions</Link>
              <Link href="/admin/orders" className="text-sm text-gray-600 hover:text-gray-900">Orders</Link>
              <Link href="/admin/pickups" className="text-sm text-gray-600 hover:text-gray-900">Pickups</Link>
              <Link href="/admin/audit-logs" className="text-sm text-gray-600 hover:text-gray-900">Audit Logs</Link>
              <Link href="/" className="text-sm text-gray-600 hover:text-gray-900">Site</Link>
              <span className="text-sm text-gray-600">{user.first_name}</span>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">Dashboard</h1>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map((card) => (
            <Link key={card.label} href={card.href} className="card p-6 hover:shadow-md transition-shadow">
              <p className="text-sm text-gray-500 mb-1">{card.label}</p>
              <p className={`text-3xl font-bold ${card.color.split(" ")[1]}`}>{card.value}</p>
            </Link>
          ))}
        </div>

        <div className="mt-12">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Links</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Link href="/admin/products/new" className="card p-4 hover:shadow-md transition-shadow flex items-center gap-3">
              <span className="text-2xl">+</span>
              <span className="text-sm font-medium text-gray-700">New Product</span>
            </Link>
            <Link href="/admin/auctions/new" className="card p-4 hover:shadow-md transition-shadow flex items-center gap-3">
              <span className="text-2xl">+</span>
              <span className="text-sm font-medium text-gray-700">New Auction</span>
            </Link>
            <Link href="/admin/categories" className="card p-4 hover:shadow-md transition-shadow flex items-center gap-3">
              <span className="text-2xl">+</span>
              <span className="text-sm font-medium text-gray-700">Manage Categories</span>
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
