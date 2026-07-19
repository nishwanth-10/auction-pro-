"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Auction, Product } from "@/types";

export default function EditAuctionPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [productId, setProductId] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [startingPrice, setStartingPrice] = useState("");
  const [bidIncrement, setBidIncrement] = useState("");
  const [reservePrice, setReservePrice] = useState("");
  const [status, setStatus] = useState("");
  const [currentPrice, setCurrentPrice] = useState("");
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      try {
        const [auction, prods] = await Promise.all([
          api.get<Auction>(`/api/v1/auctions/${id}`),
          api.get<{ items: Product[] }>("/api/v1/products?page_size=100"),
        ]);
        setProductId(auction.product_id.toString());
        setStartTime(auction.start_time.slice(0, 16));
        setEndTime(auction.end_time.slice(0, 16));
        setStartingPrice((auction.starting_price / 100).toFixed(2));
        setBidIncrement((auction.bid_increment / 100).toFixed(2));
        setReservePrice(auction.reserve_price != null ? (auction.reserve_price / 100).toFixed(2) : "");
        setStatus(auction.status);
        setCurrentPrice(formatCents(auction.current_price));
        setProducts(prods.items);
      } catch {
        setError("Failed to load auction");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, id]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.patch(`/api/v1/auctions/${id}`, {
        product_id: parseInt(productId),
        start_time: new Date(startTime).toISOString(),
        end_time: new Date(endTime).toISOString(),
        starting_price: Math.round(parseFloat(startingPrice) * 100),
        bid_increment: Math.round(parseFloat(bidIncrement) * 100),
        reserve_price: reservePrice ? Math.round(parseFloat(reservePrice) * 100) : null,
      });
      router.push("/admin/auctions");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to update auction";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleAction(action: "start" | "end" | "cancel") {
    setError("");
    try {
      await api.post(`/api/v1/auctions/${id}/${action}`);
      router.push("/admin/auctions");
    } catch {
      setError(`Failed to ${action} auction`);
    }
  }

  if (loading || !user) return null;

  if (fetching) {
    return (
      <main className="min-h-screen">
        <header className="border-b">
          <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
            <div className="h-6 w-48 bg-gray-100 rounded" />
          </div>
        </header>
        <section className="mx-auto max-w-2xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="space-y-4">
            {[...Array(6)].map((_, i) => <div key={i} className="h-10 bg-gray-100 rounded" />)}
          </div>
        </section>
      </main>
    );
  }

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
        <h1 className="mt-4 text-2xl font-bold text-gray-900">Edit Auction #{id}</h1>

        {status && (
          <div className="mt-4 flex items-center gap-3 p-3 bg-gray-50 rounded-lg text-sm">
            <span className="text-gray-500">Status:</span>
            <span className={`font-medium px-2 py-0.5 rounded-full text-xs ${
              status === "LIVE" ? "bg-green-100 text-green-700" :
              status === "DRAFT" ? "bg-gray-100 text-gray-600" :
              status === "SCHEDULED" ? "bg-blue-100 text-blue-700" :
              status === "SOLD" ? "bg-purple-100 text-purple-700" :
              status === "UNSOLD" ? "bg-yellow-100 text-yellow-700" :
              "bg-red-100 text-red-700"
            }`}>{status}</span>
            {currentPrice && <span className="text-gray-500 ml-auto">Current price: <strong>{currentPrice}</strong></span>}
          </div>
        )}

        <div className="mt-4 flex gap-2">
          {status === "DRAFT" && (
            <button onClick={() => handleAction("start")} className="btn-primary text-sm">Start Auction</button>
          )}
          {status === "LIVE" && (
            <button onClick={() => handleAction("end")} className="px-4 py-2 text-sm font-medium text-white bg-orange-600 rounded-lg hover:bg-orange-700">End Auction</button>
          )}
          {(status === "DRAFT" || status === "SCHEDULED") && (
            <button onClick={() => handleAction("cancel")} className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700">Cancel Auction</button>
          )}
        </div>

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
              <input id="startTime" type="datetime-local" className="input" value={startTime} onChange={(e) => setStartTime(e.target.value)} required />
            </div>
            <div>
              <label htmlFor="endTime" className="label">End Time</label>
              <input id="endTime" type="datetime-local" className="input" value={endTime} onChange={(e) => setEndTime(e.target.value)} required />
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
              {submitting ? "Saving..." : "Save Changes"}
            </button>
            <Link href="/admin/auctions" className="btn-secondary">Cancel</Link>
          </div>
        </form>
      </section>
    </main>
  );
}
