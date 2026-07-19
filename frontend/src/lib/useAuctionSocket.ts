"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export interface WsBidEvent {
  type: "bid_accepted" | "auction_status" | "outbid" | "pong";
  auction_id: number;
  bid?: {
    id: number;
    user_id: number;
    amount: number;
    created_at: string;
  };
  current_price?: number;
  end_time?: string;
  extended?: boolean;
  status?: string;
  bid_count?: number;
  new_high_bidder?: number;
  new_amount?: number;
}

interface UseAuctionSocketOptions {
  auctionId: number;
  token: string | null;
  onBidAccepted?: (data: WsBidEvent) => void;
  onAuctionStatus?: (data: WsBidEvent) => void;
  onOutbid?: (data: WsBidEvent) => void;
}

const MAX_RECONNECT_DELAY = 30000;
const BASE_RECONNECT_DELAY = 1000;

export function useAuctionSocket({
  auctionId,
  token,
  onBidAccepted,
  onAuctionStatus,
  onOutbid,
}: UseAuctionSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const pingRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const reconnectAttemptRef = useRef(0);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);

  const clearTimers = useCallback(() => {
    if (pingRef.current) {
      clearInterval(pingRef.current);
      pingRef.current = null;
    }
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
  }, []);

  const connect = useCallback(() => {
    if (!token) return;
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current?.readyState === WebSocket.CONNECTING) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const host = apiUrl.replace(/^https?:\/\//, "").replace(/\/api\/?$/, "").replace(/\/+$/, "");
    const url = `${protocol}//${host}/ws/auction/${auctionId}?token=${token}`;

    wsRef.current?.close();
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!mountedRef.current) return;
      setConnected(true);
      reconnectAttemptRef.current = 0;

      if (pingRef.current) clearInterval(pingRef.current);
      pingRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 30000);
    };

    ws.onmessage = (event) => {
      try {
        const data: WsBidEvent = JSON.parse(event.data);
        switch (data.type) {
          case "bid_accepted":
            onBidAccepted?.(data);
            break;
          case "auction_status":
            onAuctionStatus?.(data);
            break;
          case "outbid":
            onOutbid?.(data);
            break;
        }
      } catch {
        // ignore parse errors
      }
    };

    ws.onclose = () => {
      if (!mountedRef.current) return;
      setConnected(false);
      wsRef.current = null;
      clearTimers();

      const delay = Math.min(
        BASE_RECONNECT_DELAY * Math.pow(2, reconnectAttemptRef.current),
        MAX_RECONNECT_DELAY
      );
      reconnectAttemptRef.current += 1;
      reconnectTimerRef.current = setTimeout(connect, delay);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [auctionId, token, onBidAccepted, onAuctionStatus, onOutbid, clearTimers]);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      clearTimers();
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [connect, clearTimers]);

  return { connected };
}
