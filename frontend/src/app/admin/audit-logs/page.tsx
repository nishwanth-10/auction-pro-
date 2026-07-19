"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { adminApi } from "@/services/api";
import { formatDateTime } from "@/lib/utils";
import { Skeleton } from "@/components/ui/Skeleton";
import { EmptyState } from "@/components/ui/EmptyState";

export default function AdminAuditLogsPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [logs, setLogs] = useState<Record<string, unknown>[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && (!user || user.role !== "ADMIN")) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user || user.role !== "ADMIN") return;
    async function load() {
      setFetching(true);
      setError("");
      try {
        const res = await adminApi.auditLogs({ page });
        setLogs(res.items);
        setTotalPages(res.total_pages);
      } catch {
        setError("Failed to load audit logs");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, page]);

  if (loading || !user || user.role !== "ADMIN") return null;

  return (
    <main className="min-h-screen">
      <header className="border-b bg-white">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8 flex items-center justify-between">
          <Link href="/admin" className="text-xl font-bold text-gray-900">Admin Panel</Link>
          <nav className="flex items-center gap-4 text-sm">
            <Link href="/admin/users" className="text-gray-600 hover:text-gray-900">Users</Link>
            <Link href="/admin/products" className="text-gray-600 hover:text-gray-900">Products</Link>
            <Link href="/admin/auctions" className="text-gray-600 hover:text-gray-900">Auctions</Link>
            <Link href="/admin/orders" className="text-gray-600 hover:text-gray-900">Orders</Link>
          </nav>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <nav className="mb-6 text-sm text-gray-500">
          <Link href="/admin" className="hover:text-gray-700">Admin</Link>
          <span className="mx-2">/</span>
          <span className="text-gray-900">Audit Logs</span>
        </nav>

        <h1 className="text-2xl font-bold text-gray-900 mb-6">Audit Logs</h1>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-3">
            {[...Array(8)].map((_, i) => <Skeleton key={i} className="h-12 w-full" />)}
          </div>
        ) : logs.length === 0 ? (
          <EmptyState message="No audit logs found" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left">
                    <th className="pb-3 font-medium text-gray-500">Time</th>
                    <th className="pb-3 font-medium text-gray-500">Actor</th>
                    <th className="pb-3 font-medium text-gray-500">Action</th>
                    <th className="pb-3 font-medium text-gray-500">Entity</th>
                    <th className="pb-3 font-medium text-gray-500">Details</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log: Record<string, unknown>, i: number) => (
                    <tr key={String(log.id || i)} className="border-b last:border-0">
                      <td className="py-3 pr-4 text-gray-500 whitespace-nowrap">{formatDateTime(String(log.created_at || ""))}</td>
                      <td className="py-3 pr-4 text-gray-900">{String(log.actor_user_id || "—")}</td>
                      <td className="py-3 pr-4">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-700">{String(log.action || "")}</span>
                      </td>
                      <td className="py-3 pr-4 text-gray-500">{String(log.entity_type || "")}#{String(log.entity_id || "")}</td>
                      <td className="py-3 pr-4 text-gray-500 max-w-xs truncate">{JSON.stringify(log.details)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {totalPages > 1 && (
              <div className="flex justify-center gap-2 mt-6">
                <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="btn-secondary text-sm">Previous</button>
                <span className="px-3 py-1 text-sm text-gray-500">Page {page} of {totalPages}</span>
                <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)} className="btn-secondary text-sm">Next</button>
              </div>
            )}
          </>
        )}
      </section>
    </main>
  );
}
