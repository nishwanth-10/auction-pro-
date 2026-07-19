"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { User } from "@/types";

export default function AdminUserEditPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [targetUser, setTargetUser] = useState<User | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [role, setRole] = useState("USER");
  const [isActive, setIsActive] = useState(true);
  const [isVerified, setIsVerified] = useState(true);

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
        const u = await api.get<User>(`/api/v1/users/${id}`);
        setTargetUser(u);
        setFirstName(u.first_name);
        setLastName(u.last_name);
        setRole(u.role);
        setIsActive(u.is_active);
        setIsVerified(u.is_verified);
      } catch {
        setError("Failed to load user");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, id]);

  async function handleDelete() {
    setError("");
    setDeleting(true);
    try {
      await api.delete(`/api/v1/users/${id}`);
      router.push("/admin/users");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to delete user");
      setDeleting(false);
      setConfirmDelete(false);
    }
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const updated = await api.patch<User>(`/api/v1/users/${id}`, {
        first_name: firstName,
        last_name: lastName,
        role,
        is_active: isActive,
        is_verified: isVerified,
      });
      setTargetUser(updated);
      setSuccess("User updated successfully");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to update user");
    } finally {
      setSaving(false);
    }
  }

  if (loading || !user || user.role !== "ADMIN") return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/admin" className="text-xl font-bold text-gray-900">Admin Panel</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/users" className="text-sm text-gray-600 hover:text-gray-900">Users</Link>
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/auctions" className="text-sm text-gray-600 hover:text-gray-900">Auctions</Link>
              <Link href="/admin/orders" className="text-sm text-gray-600 hover:text-gray-900">Orders</Link>
              <Link href="/admin/audit-logs" className="text-sm text-gray-600 hover:text-gray-900">Audit Logs</Link>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-2xl px-4 py-8 sm:px-6 lg:px-8">
        <nav className="mb-6 text-sm text-gray-500">
          <Link href="/admin" className="hover:text-gray-700">Admin</Link>
          <span className="mx-2">/</span>
          <Link href="/admin/users" className="hover:text-gray-700">Users</Link>
          <span className="mx-2">/</span>
          <span className="text-gray-900">{targetUser?.email || `User #${id}`}</span>
        </nav>

        <h1 className="text-2xl font-bold text-gray-900 mb-6">Edit User</h1>

        {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}
        {success && <div className="rounded-lg bg-green-50 p-4 text-sm text-green-700 mb-6">{success}</div>}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-10 bg-gray-100 rounded" />
            ))}
          </div>
        ) : targetUser ? (
          <>
            <form onSubmit={handleSave} className="card p-6 space-y-5">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                <input className="input w-full bg-gray-50" value={targetUser.email} disabled />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">First Name</label>
                  <input className="input w-full" value={firstName} onChange={(e) => setFirstName(e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Last Name</label>
                  <input className="input w-full" value={lastName} onChange={(e) => setLastName(e.target.value)} />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Role</label>
                <select className="input w-full" value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="USER">User</option>
                  <option value="STAFF">Staff</option>
                  <option value="ADMIN">Admin</option>
                </select>
              </div>

              <div className="flex gap-6">
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} className="rounded" />
                  Active
                </label>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={isVerified} onChange={(e) => setIsVerified(e.target.checked)} className="rounded" />
                  Verified
                </label>
              </div>

              <div className="flex gap-3 pt-2">
                <button type="submit" className="btn-primary" disabled={saving}>
                  {saving ? "Saving..." : "Save Changes"}
                </button>
                <Link href="/admin/users" className="btn-secondary">Cancel</Link>
              </div>
            </form>

            {!confirmDelete ? (
              <button onClick={() => setConfirmDelete(true)} className="text-sm text-red-600 hover:text-red-800 mt-6">
                Delete this user
              </button>
            ) : (
              <div className="rounded-lg bg-red-50 p-4 mt-6 flex items-center gap-4">
                <p className="text-sm text-red-700">Are you sure you want to delete this user?</p>
                <button onClick={handleDelete} className="btn-primary bg-red-600 hover:bg-red-700 text-xs" disabled={deleting}>
                  {deleting ? "Deleting..." : "Confirm Delete"}
                </button>
                <button onClick={() => setConfirmDelete(false)} className="text-sm text-gray-600 hover:text-gray-900">Cancel</button>
              </div>
            )}
          </>
        ) : (
          <p className="text-gray-500">User not found.</p>
        )}
      </section>
    </main>
  );
}
