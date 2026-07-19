"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { PaginatedResponse, User } from "@/types";

export default function AdminUsersPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && (!user || user.role !== "ADMIN")) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user || user.role !== "ADMIN") return;
    async function load() {
      setFetching(true);
      try {
        const res = await api.get<PaginatedResponse<User>>("/api/v1/users");
        setUsers(res.items);
      } catch {
        setError("Failed to load users");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user]);

  if (loading || !user || user.role !== "ADMIN") return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/admin" className="text-xl font-bold text-gray-900">Admin Panel</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/auctions" className="text-sm text-gray-600 hover:text-gray-900">Auctions</Link>
              <Link href="/admin/orders" className="text-sm text-gray-600 hover:text-gray-900">Orders</Link>
              <Link href="/admin/audit-logs" className="text-sm text-gray-600 hover:text-gray-900">Audit Logs</Link>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Users</h1>
          <Link href="/admin/users/new" className="btn-primary text-sm">Create User</Link>
        </div>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="card p-4"><div className="h-5 w-1/3 bg-gray-100 rounded" /></div>
            ))}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">ID</th>
                  <th className="pb-3 font-medium text-gray-500">Name</th>
                  <th className="pb-3 font-medium text-gray-500">Email</th>
                  <th className="pb-3 font-medium text-gray-500">Role</th>
                  <th className="pb-3 font-medium text-gray-500">Verified</th>
                  <th className="pb-3 font-medium text-gray-500">Active</th>
                  <th className="pb-3 font-medium text-gray-500">Joined</th>
                  <th className="pb-3 font-medium text-gray-500" />
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b last:border-0">
                    <td className="py-3 pr-4 text-gray-500">{u.id}</td>
                    <td className="py-3 pr-4 font-medium text-gray-900">{u.first_name} {u.last_name}</td>
                    <td className="py-3 pr-4 text-gray-500">{u.email}</td>
                    <td className="py-3 pr-4">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                        u.role === "ADMIN" ? "bg-purple-100 text-purple-700" :
                        u.role === "STAFF" ? "bg-blue-100 text-blue-700" :
                        "bg-gray-100 text-gray-600"
                      }`}>{u.role}</span>
                    </td>
                    <td className="py-3 pr-4">{u.is_verified ? "Yes" : "No"}</td>
                    <td className="py-3 pr-4">{u.is_active ? "Yes" : "No"}</td>
                    <td className="py-3 pr-4 text-gray-500 whitespace-nowrap">{formatDateTime(u.created_at)}</td>
                    <td className="py-3">
                      <Link href={`/admin/users/${u.id}`} className="text-primary-600 hover:underline text-xs">Edit</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
