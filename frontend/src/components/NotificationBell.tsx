"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { AppNotification, PaginatedResponse } from "@/types";

export function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    async function load() {
      try {
        const [count, list] = await Promise.all([
          api.get<{ unread_count: number }>("/api/v1/notifications/unread-count"),
          api.get<PaginatedResponse<AppNotification>>("/api/v1/notifications?page_size=5&unread_only=true"),
        ]);
        setUnread(count.unread_count);
        setNotifications(list.items);
      } catch {
        // not authenticated
      }
    }
    load();
    const interval = setInterval(load, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  async function handleMarkRead(id: number) {
    await api.patch(`/api/v1/notifications/${id}/read`);
    setNotifications((prev) => prev.filter((n) => n.id !== id));
    setUnread((prev) => Math.max(0, prev - 1));
  }

  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="relative text-gray-600 hover:text-gray-900"
        aria-label="Notifications"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
        </svg>
        {unread > 0 && (
          <span className="absolute -top-1 -right-1 w-4 h-4 text-[10px] font-bold text-white bg-red-500 rounded-full flex items-center justify-center">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 bg-white rounded-lg shadow-lg border z-50">
          <div className="p-3 border-b flex items-center justify-between">
            <span className="text-sm font-semibold text-gray-900">Notifications</span>
            <Link href="/notifications" className="text-xs text-primary-600 hover:underline" onClick={() => setOpen(false)}>
              View all
            </Link>
          </div>
          <div className="max-h-72 overflow-y-auto">
            {notifications.length === 0 ? (
              <div className="p-6 text-center text-sm text-gray-500">No new notifications</div>
            ) : (
              notifications.map((n) => (
                <div key={n.id} className="p-3 border-b last:border-0 hover:bg-gray-50">
                  <div className="text-sm font-medium text-gray-900">{n.title}</div>
                  <div className="text-xs text-gray-500 mt-0.5">{n.message}</div>
                  <button
                    onClick={() => handleMarkRead(n.id)}
                    className="text-xs text-primary-600 hover:underline mt-1"
                  >
                    Mark read
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
