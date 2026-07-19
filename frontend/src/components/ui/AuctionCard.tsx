"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Badge } from "./Badge";
import { formatCents } from "@/lib/utils";
import type { Auction } from "@/types";

const statusVariant = (status: Auction["status"]): "success" | "warning" | "info" | "danger" | "purple" | "default" => {
  switch (status) {
    case "LIVE": return "success";
    case "SCHEDULED": return "info";
    case "SOLD": return "purple";
    case "UNSOLD": return "default";
    case "CANCELLED": return "danger";
    default: return "default";
  }
};

export function AuctionCard({ auction, index = 0 }: { auction: Auction; index?: number }) {
  const product = auction.product;
  const image = product?.images?.[0]?.url;

  return (
    <Link
      href={`/auctions/${auction.id}`}
      className={`card-hover overflow-hidden block opacity-0 animate-slide-up stagger-${Math.min(index + 1, 6)}`}
    >
      <div className="relative h-52 bg-gray-100 overflow-hidden group">
        {image ? (
          <img
            src={image}
            alt={product?.title || ""}
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-110"
          />
        ) : (
          <div className="flex h-full items-center justify-center">
            <svg className="h-12 w-12 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          </div>
        )}
        {auction.status === "LIVE" && (
          <div className="absolute top-3 left-3 flex items-center gap-1.5 rounded-full bg-green-500/90 px-2.5 py-1 text-xs font-semibold text-white backdrop-blur-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-white animate-pulse-dot" />
            LIVE
          </div>
        )}
      </div>
      <div className="p-4 space-y-3">
        <div className="flex items-center justify-between">
          <Badge variant={statusVariant(auction.status)}>{auction.status}</Badge>
          <span className="text-xs text-gray-500">
            {auction.bid_count} bid{auction.bid_count !== 1 ? "s" : ""}
          </span>
        </div>
        <h3 className="font-semibold text-gray-900 truncate leading-snug">
          {product?.title || `Auction #${auction.id}`}
        </h3>
        <div className="flex items-end justify-between">
          <div>
            <div className="text-xs text-gray-500 mb-0.5">Current bid</div>
            <span className="text-xl font-bold text-gray-900">{formatCents(auction.current_price)}</span>
          </div>
          {auction.status === "LIVE" && <Countdown endTime={auction.end_time} />}
        </div>
      </div>
    </Link>
  );
}

function Countdown({ endTime }: { endTime: string }) {
  const [remaining, setRemaining] = useState(() =>
    Math.max(0, Math.floor((new Date(endTime).getTime() - Date.now()) / 1000))
  );

  useEffect(() => {
    if (remaining <= 0) return;
    const timer = setInterval(() => {
      setRemaining((prev) => {
        const next = Math.max(0, prev - 1);
        if (next <= 0) clearInterval(timer);
        return next;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [endTime]);

  const h = Math.floor(remaining / 3600);
  const m = Math.floor((remaining % 3600) / 60);
  const s = remaining % 60;
  const isUrgent = remaining < 3600;

  if (remaining <= 0) {
    return <span className="text-xs font-medium text-gray-400">Ended</span>;
  }

  return (
    <div className={`flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-mono font-semibold ${
      isUrgent ? "bg-red-50 text-red-600" : "bg-gray-100 text-gray-700"
    }`}>
      {h > 0 && <span>{String(h).padStart(2, "0")}</span>}
      {h > 0 && <span className="text-gray-400">:</span>}
      <span>{String(m).padStart(2, "0")}</span>
      <span className="text-gray-400">:</span>
      <span>{String(s).padStart(2, "0")}</span>
    </div>
  );
}
