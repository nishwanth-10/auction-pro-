"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { auctionsApi, categoriesApi } from "@/services/api";
import { AuctionCard } from "@/components/ui/AuctionCard";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatCents } from "@/lib/utils";
import type { Auction, Category } from "@/types";

const categoryIcons: Record<string, string> = {
  electronics: "📱", vehicles: "🚗", collectibles: "🎨", home: "🏠",
  sports: "⚽", fashion: "👔", jewelry: "💎", other: "📦",
};

export default function HomePage() {
  const { user } = useAuth();
  const [liveAuctions, setLiveAuctions] = useState<Auction[]>([]);
  const [featuredCategories, setFeaturedCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ live: 0, bidders: 0, total: 0 });

  useEffect(() => {
    async function load() {
      try {
        const [auctionsRes, cats] = await Promise.all([
          auctionsApi.list({ status: "LIVE", page: 1 }),
          categoriesApi.list(),
        ]);
        setLiveAuctions(auctionsRes.items.slice(0, 6));
        setFeaturedCategories(cats.filter((c) => c.is_active).slice(0, 6));
        setStats({
          live: auctionsRes.total || auctionsRes.items.length,
          bidders: 0,
          total: auctionsRes.total || auctionsRes.items.length,
        });
      } catch {
        // silent
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  return (
    <main className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-br from-gray-900 via-gray-800 to-primary-950 text-white">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-20 left-10 h-72 w-72 rounded-full bg-primary-500 blur-3xl" />
          <div className="absolute bottom-10 right-10 h-96 w-96 rounded-full bg-primary-400 blur-3xl" />
        </div>
        <div className="relative mx-auto max-w-7xl px-4 py-24 sm:px-6 lg:px-8">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1.5 text-sm font-medium text-white/90 backdrop-blur-sm mb-6">
              <span className="h-2 w-2 rounded-full bg-green-400 animate-pulse-dot" />
              {stats.live} auctions live right now
            </div>
            <h1 className="text-5xl font-extrabold tracking-tight sm:text-6xl lg:text-7xl leading-[1.1]">
              Discover &amp; Bid on
              <span className="block text-primary-300">Amazing Items</span>
            </h1>
            <p className="mt-6 text-lg text-gray-300 max-w-xl leading-relaxed">
              Browse curated auctions, place bids in real-time, and win incredible items. Every auction is fair, transparent, and exciting.
            </p>
            <div className="mt-10 flex flex-wrap gap-4">
              <Link href="/auctions" className="btn bg-white text-gray-900 hover:bg-gray-100 shadow-lg shadow-white/10 px-8 py-3 text-base">
                Browse Auctions
              </Link>
              {!user && (
                <Link href="/auth/register" className="btn border border-white/30 text-white hover:bg-white/10 backdrop-blur-sm px-8 py-3 text-base">
                  Create Free Account
                </Link>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Stats bar */}
      <section className="border-b bg-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-3 divide-x">
            {[
              { label: "Live Auctions", value: stats.live },
              { label: "Items Sold", value: stats.total },
              { label: "Happy Bidders", value: stats.bidders || "100+" },
            ].map((stat) => (
              <div key={stat.label} className="px-6 py-6 text-center">
                <div className="text-2xl font-bold text-gray-900">{stat.value}</div>
                <div className="text-sm text-gray-500 mt-1">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Categories */}
      {featuredCategories.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">Browse by Category</h2>
              <p className="mt-1 text-sm text-gray-500">Find exactly what you&apos;re looking for</p>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {featuredCategories.map((cat, i) => (
              <Link
                key={cat.id}
                href={`/auctions?category=${cat.id}`}
                className={`card-hover p-6 flex items-center gap-4 opacity-0 animate-slide-up stagger-${Math.min(i + 1, 6)}`}
              >
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-50 text-2xl">
                  {categoryIcons[cat.name.toLowerCase()] || "📦"}
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-gray-900">{cat.name}</h3>
                  {cat.description && (
                    <p className="mt-0.5 text-sm text-gray-500 truncate">{cat.description}</p>
                  )}
                </div>
                <svg className="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Live Auctions */}
      <section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Live Auctions</h2>
            <p className="mt-1 text-sm text-gray-500">Don&apos;t miss out on these active auctions</p>
          </div>
          <Link href="/auctions" className="btn-secondary btn-sm">
            View all
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        </div>

        {loading ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="card overflow-hidden">
                <Skeleton className="h-52 rounded-none" />
                <div className="p-4 space-y-3">
                  <Skeleton className="h-4 w-1/3" />
                  <Skeleton className="h-5 w-3/4" />
                  <Skeleton className="h-8 w-1/2" />
                </div>
              </div>
            ))}
          </div>
        ) : liveAuctions.length === 0 ? (
          <div className="card p-16 text-center">
            <svg className="mx-auto h-12 w-12 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <h3 className="mt-4 text-lg font-semibold text-gray-900">No live auctions</h3>
            <p className="mt-1 text-sm text-gray-500">Check back soon for new listings</p>
            <Link href="/products" className="btn-primary mt-6">
              Browse Products
            </Link>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {liveAuctions.map((auction, i) => (
              <AuctionCard key={auction.id} auction={auction} index={i} />
            ))}
          </div>
        )}
      </section>

      {/* Features */}
      <section className="border-t bg-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <h2 className="text-2xl font-bold text-gray-900 text-center mb-12">Why Auction Platform?</h2>
          <div className="grid gap-8 sm:grid-cols-3">
            {[
              {
                icon: (
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                ),
                title: "Real-time Bidding",
                desc: "Live WebSocket updates for every bid. See prices change instantly.",
              },
              {
                icon: (
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                  </svg>
                ),
                title: "Fair & Secure",
                desc: "Every bid is verified. Reserve price enforcement ensures fair outcomes.",
              },
              {
                icon: (
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                ),
                title: "Auto-close Timer",
                desc: "Auctions close automatically at the scheduled time, every time.",
              },
            ].map((f) => (
              <div key={f.title} className="text-center">
                <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-50 text-primary-600">
                  {f.icon}
                </div>
                <h3 className="mt-4 font-semibold text-gray-900">{f.title}</h3>
                <p className="mt-2 text-sm text-gray-500 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      {!user && (
        <section className="bg-primary-600">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 text-center">
            <h2 className="text-3xl font-bold text-white">Ready to Start Bidding?</h2>
            <p className="mt-3 text-primary-100">Join thousands of bidders and find your next great deal.</p>
            <Link href="/auth/register" className="mt-8 inline-flex btn bg-white text-primary-700 hover:bg-primary-50 px-8 py-3 text-base shadow-lg">
              Create Free Account
            </Link>
          </div>
        </section>
      )}

      {/* Footer */}
      <footer className="border-t bg-white">
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="grid gap-8 sm:grid-cols-4">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600 text-sm font-bold text-white">A</div>
                <span className="text-lg font-bold text-gray-900">Auction</span>
              </div>
              <p className="text-sm text-gray-500 leading-relaxed">The modern auction platform for buying and selling with confidence.</p>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 mb-3">Browse</h4>
              <div className="space-y-2">
                <Link href="/auctions" className="block text-sm text-gray-500 hover:text-gray-900">Live Auctions</Link>
                <Link href="/products" className="block text-sm text-gray-500 hover:text-gray-900">Products</Link>
              </div>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 mb-3">Account</h4>
              <div className="space-y-2">
                <Link href="/dashboard" className="block text-sm text-gray-500 hover:text-gray-900">Dashboard</Link>
                <Link href="/my-bids" className="block text-sm text-gray-500 hover:text-gray-900">My Bids</Link>
                <Link href="/orders" className="block text-sm text-gray-500 hover:text-gray-900">Orders</Link>
              </div>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 mb-3">Legal</h4>
              <div className="space-y-2">
                <span className="block text-sm text-gray-500">Terms of Service</span>
                <span className="block text-sm text-gray-500">Privacy Policy</span>
              </div>
            </div>
          </div>
          <div className="mt-10 border-t pt-6 text-center text-sm text-gray-400">
            &copy; {new Date().getFullYear()} Auction Platform. All rights reserved.
          </div>
        </div>
      </footer>
    </main>
  );
}
