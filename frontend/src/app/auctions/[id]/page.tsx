"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import { useAuctionSocket, type WsBidEvent } from "@/lib/useAuctionSocket";
import { useToast } from "@/components/Toast";
import type { Auction, Bid } from "@/types";

export default function AuctionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const { showToast } = useToast();
  const [auction, setAuction] = useState<Auction | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [bidAmount, setBidAmount] = useState("");
  const [bidError, setBidError] = useState("");
  const [bidding, setBidding] = useState(false);
  const [now, setNow] = useState(Date.now());
  const [currentImage, setCurrentImage] = useState(0);
  const tokenRef = useRef<string | null>(null);

  useEffect(() => {
    const interval = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    tokenRef.current = localStorage.getItem("access_token");
  }, [user]);

  const handleBidAccepted = useCallback((data: WsBidEvent) => {
    setAuction((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        current_price: data.current_price ?? prev.current_price,
        end_time: data.end_time ?? prev.end_time,
        bid_count: prev.bid_count + 1,
        bids: data.bid
          ? [{ id: data.bid.id, auction_id: data.auction_id, user_id: data.bid.user_id, amount: data.bid.amount, created_at: data.bid.created_at }, ...(prev.bids ?? [])]
          : (prev.bids ?? []),
      };
    });
    if (data.bid?.user_id === user?.id) {
      showToast("Bid placed successfully!", "success");
    }
  }, [user, showToast]);

  const handleAuctionStatus = useCallback((data: WsBidEvent) => {
    setAuction((prev) => {
      if (!prev) return prev;
      return { ...prev, status: (data.status ?? prev.status) as Auction["status"] };
    });
  }, []);

  const handleOutbid = useCallback(() => {
    showToast("You have been outbid!", "error");
    load();
  }, [showToast]);

  const ws = useAuctionSocket({
    auctionId: parseInt(id),
    token: tokenRef.current,
    onBidAccepted: handleBidAccepted,
    onAuctionStatus: handleAuctionStatus,
    onOutbid: handleOutbid,
  });

  async function load() {
    setFetching(true);
    try {
      const res = await api.get<Auction>(`/api/v1/auctions/${id}`);
      setAuction(res);
      setBidAmount(String((res.current_price + res.bid_increment) / 100));
    } catch {
      setError("Failed to load auction");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { load(); }, [id]);

  async function handleBid(e: React.FormEvent) {
    e.preventDefault();
    setBidError("");
    setBidding(true);
    try {
      const amount = Math.round(parseFloat(bidAmount) * 100);
      await api.post<Bid>(`/api/v1/auctions/${id}/bid`, { amount });
      await load();
      setBidError("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Bid failed";
      setBidError(msg);
      showToast(msg, "error");
    } finally {
      setBidding(false);
    }
  }

  if (fetching) {
    return (
      <main className="min-h-screen animate-fade-in">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="grid gap-8 lg:grid-cols-2">
            <div className="aspect-square bg-gray-100 rounded-2xl animate-pulse" />
            <div className="space-y-6">
              <div className="h-8 w-3/4 bg-gray-100 rounded-lg animate-pulse" />
              <div className="h-6 w-1/3 bg-gray-100 rounded-lg animate-pulse" />
              <div className="h-32 w-full bg-gray-100 rounded-xl animate-pulse" />
            </div>
          </div>
        </div>
      </main>
    );
  }

  if (error || !auction) {
    return (
      <main className="min-h-screen flex items-center justify-center animate-fade-in">
        <div className="text-center">
          <svg className="mx-auto h-16 w-16 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="mt-4 text-gray-500">{error || "Auction not found"}</p>
          <Link href="/auctions" className="btn-primary mt-4">Back to auctions</Link>
        </div>
      </main>
    );
  }

  const product = auction.product;
  const images = product?.images || [];
  const isLive = auction.status === "LIVE";
  const endTime = new Date(auction.end_time).getTime();
  const remaining = Math.max(0, Math.floor((endTime - now) / 1000));
  const hours = Math.floor(remaining / 3600);
  const minutes = Math.floor((remaining % 3600) / 60);
  const seconds = remaining % 60;
  const isUrgent = remaining > 0 && remaining < 3600;
  const isOwner = user && auction.winner_user_id === user.id;

  return (
    <main className="min-h-screen animate-fade-in">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Breadcrumb */}
        <nav className="mb-6 flex items-center gap-2 text-sm text-gray-500">
          <Link href="/" className="hover:text-gray-700 transition-colors">Home</Link>
          <span>/</span>
          <Link href="/auctions" className="hover:text-gray-700 transition-colors">Auctions</Link>
          <span>/</span>
          <span className="text-gray-900 font-medium truncate">{product?.title || `Auction #${auction.id}`}</span>
        </nav>

        <div className="grid gap-8 lg:grid-cols-5">
          {/* Images */}
          <div className="lg:col-span-3">
            {images.length > 0 ? (
              <>
                <div className="aspect-square rounded-2xl bg-gray-100 overflow-hidden mb-4">
                  <img src={images[currentImage]?.url} alt={product?.title || ""} className="h-full w-full object-cover" />
                </div>
                {images.length > 1 && (
                  <div className="flex gap-2 overflow-x-auto pb-2">
                    {images.map((img, i) => (
                      <button key={img.id} onClick={() => setCurrentImage(i)}
                        className={`h-20 w-20 flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all duration-200 ${
                          i === currentImage ? "border-primary-600 ring-2 ring-primary-200" : "border-transparent hover:border-gray-300"
                        }`}>
                        <img src={img.url} alt="" className="h-full w-full object-cover" />
                      </button>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="aspect-square rounded-2xl bg-gray-100 flex items-center justify-center">
                <svg className="h-16 w-16 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
              </div>
            )}
          </div>

          {/* Details */}
          <div className="lg:col-span-2 space-y-6">
            {product?.category && (
              <span className="inline-flex items-center rounded-full bg-primary-50 px-3 py-1 text-xs font-semibold text-primary-700 uppercase tracking-wider">
                {product.category.name}
              </span>
            )}
            <h1 className="text-3xl font-bold text-gray-900 leading-tight">{product?.title || `Auction #${auction.id}`}</h1>

            {/* Price & Timer Card */}
            <div className="card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-gray-500 mb-1">Current bid</div>
                  <span className={`text-3xl font-bold ${isLive ? "text-auction-green" : "text-gray-900"}`}>
                    {formatCents(auction.current_price)}
                  </span>
                </div>
                {isLive && (
                  <div className={`text-right rounded-xl px-4 py-3 ${
                    isUrgent ? "bg-red-50 border border-red-200" : "bg-gray-50 border border-gray-200"
                  }`}>
                    <div className="text-xs text-gray-500 mb-1">Time left</div>
                    <div className={`text-xl font-bold font-mono ${isUrgent ? "text-red-600" : "text-gray-900"}`}>
                      {remaining > 0 ? (
                        <>
                          {hours > 0 && <>{String(hours).padStart(2, "0")}<span className="text-gray-400">:</span></>}
                          {String(minutes).padStart(2, "0")}<span className="text-gray-400">:</span>{String(seconds).padStart(2, "0")}
                        </>
                      ) : "Ended"}
                    </div>
                  </div>
                )}
                {!isLive && (
                  <span className={`text-sm font-semibold px-3 py-1.5 rounded-lg ${
                    auction.status === "SOLD" ? "bg-purple-100 text-purple-700" :
                    auction.status === "UNSOLD" ? "bg-gray-100 text-gray-600" :
                    auction.status === "CANCELLED" ? "bg-red-100 text-red-700" :
                    "bg-blue-100 text-blue-700"
                  }`}>
                    {auction.status === "SOLD" ? "Sold" :
                     auction.status === "UNSOLD" ? "Unsold" :
                     auction.status === "CANCELLED" ? "Cancelled" : auction.status}
                  </span>
                )}
              </div>

              <div className="grid grid-cols-3 gap-4 text-center text-sm">
                <div className="rounded-lg bg-gray-50 p-3">
                  <div className="text-gray-500 text-xs">Starting</div>
                  <div className="font-semibold text-gray-900">{formatCents(auction.starting_price)}</div>
                </div>
                <div className="rounded-lg bg-gray-50 p-3">
                  <div className="text-gray-500 text-xs">Increment</div>
                  <div className="font-semibold text-gray-900">{formatCents(auction.bid_increment)}</div>
                </div>
                <div className="rounded-lg bg-gray-50 p-3">
                  <div className="text-gray-500 text-xs">Bids</div>
                  <div className="font-semibold text-gray-900">{auction.bid_count}</div>
                </div>
              </div>

              {auction.reserve_price != null && (
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500">Reserve price</span>
                  <span className={auction.current_price >= auction.reserve_price ? "text-auction-green font-medium" : "text-gray-700"}>
                    {formatCents(auction.reserve_price)}
                    {auction.current_price >= auction.reserve_price && (
                      <span className="ml-1 text-xs">✓ Met</span>
                    )}
                  </span>
                </div>
              )}

              {auction.status === "SOLD" && (
                <div className={`rounded-lg p-3 text-sm font-medium ${
                  isOwner ? "bg-green-50 text-green-700 border border-green-200" : "bg-gray-50 text-gray-600"
                }`}>
                  {isOwner ? "🎉 You won this auction! Proceed to checkout." : "This auction has ended."}
                </div>
              )}
            </div>

            {/* Bid Form */}
            {isLive && (
              <form onSubmit={handleBid} className="card p-6 space-y-4">
                <h2 className="font-semibold text-gray-900 flex items-center gap-2">
                  <svg className="h-5 w-5 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Place a Bid
                </h2>
                {bidError && (
                  <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700 border border-red-200">{bidError}</div>
                )}
                <div className="flex gap-2">
                  <div className="relative flex-1">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-sm font-medium">$</span>
                    <input
                      type="number"
                      step="0.01"
                      min={(auction.current_price + auction.bid_increment) / 100}
                      className="input pl-7 text-lg font-semibold"
                      value={bidAmount}
                      onChange={(e) => setBidAmount(e.target.value)}
                      required
                      disabled={bidding || !user}
                      placeholder="0.00"
                    />
                  </div>
                  <button type="submit" className="btn-primary px-8" disabled={bidding || !user}>
                    {bidding ? (
                      <svg className="h-5 w-5 animate-spin" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                      </svg>
                    ) : "Place Bid"}
                  </button>
                </div>
                <p className="text-xs text-gray-500">
                  Minimum bid: {formatCents(auction.current_price + auction.bid_increment)}
                </p>
                {!user && (
                  <p className="text-xs text-gray-500">
                    <Link href="/auth/login" className="text-primary-600 hover:underline font-medium">Sign in</Link> to place a bid
                  </p>
                )}
              </form>
            )}

            {/* Description */}
            {product?.description && (
              <div className="card p-6">
                <h2 className="font-semibold text-gray-900 mb-3">Description</h2>
                <p className="text-sm text-gray-600 whitespace-pre-wrap leading-relaxed">{product.description}</p>
              </div>
            )}

            {/* Details */}
            <div className="card p-6 space-y-3">
              <h2 className="font-semibold text-gray-900">Details</h2>
              {[
                ["Condition", product?.condition || "—"],
                ["Started", formatDateTime(auction.start_time)],
                ["Ends", formatDateTime(auction.end_time)],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between text-sm">
                  <span className="text-gray-500">{label}</span>
                  <span className="font-medium text-gray-900">{value}</span>
                </div>
              ))}
            </div>

            {/* Bid History */}
            {(auction.bids?.length ?? 0) > 0 && (
              <div className="card p-6">
                <h2 className="font-semibold text-gray-900 mb-4">Bid History ({auction.bid_count})</h2>
                <div className="space-y-0 max-h-72 overflow-y-auto">
                  {auction.bids?.map((bid, i) => (
                    <div key={bid.id} className={`flex items-center justify-between text-sm py-3 ${
                      i < auction.bids!.length - 1 ? "border-b" : ""
                    }`}>
                      <div className="flex items-center gap-2">
                        <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gray-100 text-xs font-medium text-gray-600">
                          {user && bid.user_id === user.id ? "You" : `#${bid.user_id}`}
                        </div>
                        <span className="text-gray-500">
                          {new Date(bid.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                      <span className={`font-semibold ${i === 0 ? "text-auction-green" : "text-gray-900"}`}>
                        {formatCents(bid.amount)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
