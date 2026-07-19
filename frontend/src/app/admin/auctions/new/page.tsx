"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { Product } from "@/types";

export default function NewAuctionPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [productId, setProductId] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [startingPrice, setStartingPrice] = useState("");
  const [bidIncrement, setBidIncrement] = useState("");
  const [reservePrice, setReservePrice] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.get<{ items: Product[] }>("/api/v1/products?page_size=100")
      .then((res) => setProducts(res.items))
      .catch(() => {});
  }, [user]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.post("/api/v1/auctions", {
        product_id: parseInt(productId),
        start_time: new Date(startTime).toISOString(),
        end_time: new Date(endTime).toISOString(),
        starting_price: Math.round(parseFloat(startingPrice) * 100),
        bid_increment: Math.round(parseFloat(bidIncrement) * 100),
        reserve_price: reservePrice ? Math.round(parseFloat(reservePrice) * 100) : null,
      });
      router.push("/admin/auctions");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create auction";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading || !user) return null;

  const now = new Date();
  const defaultStart = now.toISOString().slice(0, 16);
  const defaultEnd = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000).toISOString().slice(0, 16);

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-2xl px-4 py-8 sm:px-6 lg:px-8">
        <Link href="/admin/auctions" className="text-sm text-primary-600 hover:underline">&larr; Back to auctions</Link>
        <h1 className="mt-4 text-2xl font-bold text-gray-900">New Auction</h1>

        <form onSubmit={handleSubmit} className="mt-8 card p-6 space-y-4">
          {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

          <div>
            <label htmlFor="product" className="label">Product</label>
            <select id="product" className="input" value={productId} onChange={(e) => setProductId(e.target.value)} required>
              <option value="">Select a product</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.title}</option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="startTime" className="label">Start Time</label>
              <input id="startTime" type="datetime-local" className="input" value={startTime || defaultStart} onChange={(e) => setStartTime(e.target.value)} required />
            </div>
            <div>
              <label htmlFor="endTime" className="label">End Time</label>
              <input id="endTime" type="datetime-local" className="input" value={endTime || defaultEnd} onChange={(e) => setEndTime(e.target.value)} required />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label htmlFor="startPrice" className="label">Starting Price ($)</label>
              <input id="startPrice" type="number" step="0.01" min="0.01" className="input" value={startingPrice} onChange={(e) => setStartingPrice(e.target.value)} required />
            </div>
            <div>
              <label htmlFor="increment" className="label">Bid Increment ($)</label>
              <input id="increment" type="number" step="0.01" min="0.01" className="input" value={bidIncrement} onChange={(e) => setBidIncrement(e.target.value)} required />
            </div>
            <div>
              <label htmlFor="reserve" className="label">Reserve Price ($)</label>
              <input id="reserve" type="number" step="0.01" min="0" className="input" value={reservePrice} onChange={(e) => setReservePrice(e.target.value)} />
            </div>
          </div>

          <div className="flex gap-4 pt-2">
            <button type="submit" className="btn-primary" disabled={submitting}>
              {submitting ? "Creating..." : "Create Auction"}
            </button>
            <Link href="/admin/auctions" className="btn-secondary">Cancel</Link>
          </div>
        </form>
      </section>
    </main>
  );
}
