"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { AppNotification, PaginatedResponse } from "@/types";

export default function NotificationsPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && !user) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      try {
        const res = await api.get<PaginatedResponse<AppNotification>>("/api/v1/notifications?page_size=50");
        setNotifications(res.items);
      } catch {
        setError("Failed to load notifications");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  async function handleMarkRead(id: number) {
    await api.patch(`/api/v1/notifications/${id}/read`);
    setNotifications((prev) => prev.map((n) => n.id === id ? { ...n, is_read: true } : n));
  }

  async function handleMarkAllRead() {
    await api.patch("/api/v1/notifications/read-all");
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <section className="animate-fade-in mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Notifications</h1>
          <button onClick={handleMarkAllRead} className="text-sm text-primary-600 hover:underline">
            Mark all read
          </button>
        </div>

        {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => <div key={i} className="h-16 bg-gray-100 rounded" />)}
          </div>
        ) : notifications.length === 0 ? (
          <div className="text-center py-16 text-gray-500">No notifications</div>
        ) : (
          <div className="space-y-2">
            {notifications.map((n) => (
              <div
                key={n.id}
                className={`card p-4 flex items-start gap-3 ${n.is_read ? "opacity-60" : ""}`}
              >
                <div className={`mt-1 w-2 h-2 rounded-full shrink-0 ${n.is_read ? "bg-transparent" : "bg-primary-500"}`} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-gray-900">{n.title}</div>
                  <div className="text-sm text-gray-500 mt-0.5">{n.message}</div>
                  <div className="text-xs text-gray-400 mt-1">{formatDateTime(n.created_at)}</div>
                </div>
                {!n.is_read && (
                  <button
                    onClick={() => handleMarkRead(n.id)}
                    className="text-xs text-primary-600 hover:underline shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
