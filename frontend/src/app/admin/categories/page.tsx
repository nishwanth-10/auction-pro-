"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { Category } from "@/types";

export default function AdminCategoriesPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [categories, setCategories] = useState<Category[]>([]);
  const [fetching, setFetching] = useState(true);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  async function load() {
    setFetching(true);
    try {
      const res = await api.get<Category[]>("/api/v1/categories/all");
      setCategories(res);
    } catch {
      setError("Failed to load categories");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/api/v1/categories", { name, description: description || null });
      setName("");
      setDescription("");
      await load();
    } catch {
      setError("Failed to create category");
    }
  }

  async function handleEdit(id: number) {
    setError("");
    try {
      await api.patch(`/api/v1/categories/${id}`, { name: editName, description: editDescription || null });
      setEditingId(null);
      await load();
    } catch {
      setError("Failed to update category");
    }
  }

  async function handleDelete(id: number) {
    if (!confirm("Delete this category?")) return;
    setError("");
    try {
      await api.delete(`/api/v1/categories/${id}`);
      await load();
    } catch {
      setError("Failed to delete category");
    }
  }

  function startEdit(category: Category) {
    setEditingId(category.id);
    setEditName(category.name);
    setEditDescription(category.description || "");
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <Link href="/admin/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <span className="text-sm text-gray-600">{user.first_name}</span>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-8">Manage Categories</h1>

        {error && (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>
        )}

        <div className="card p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">New Category</h2>
          <form onSubmit={handleCreate} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label htmlFor="catName" className="label">Name</label>
                <input id="catName" className="input" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
              <div>
                <label htmlFor="catDesc" className="label">Description</label>
                <input id="catDesc" className="input" value={description} onChange={(e) => setDescription(e.target.value)} />
              </div>
            </div>
            <button type="submit" className="btn-primary">Create Category</button>
          </form>
        </div>

        {fetching ? (
          <div className="space-y-4">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="card p-4">
                <div className="h-5 w-1/3 bg-gray-100 rounded" />
              </div>
            ))}
          </div>
        ) : categories.length === 0 ? (
          <div className="text-center py-16 text-gray-500">No categories yet</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">Name</th>
                  <th className="pb-3 font-medium text-gray-500">Slug</th>
                  <th className="pb-3 font-medium text-gray-500">Description</th>
                  <th className="pb-3 font-medium text-gray-500">Active</th>
                  <th className="pb-3 font-medium text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((category) => (
                  <tr key={category.id} className="border-b last:border-0">
                    {editingId === category.id ? (
                      <>
                        <td className="py-3 pr-4">
                          <input className="input" value={editName} onChange={(e) => setEditName(e.target.value)} />
                        </td>
                        <td className="py-3 pr-4 text-gray-500">{category.slug}</td>
                        <td className="py-3 pr-4">
                          <input className="input" value={editDescription} onChange={(e) => setEditDescription(e.target.value)} />
                        </td>
                        <td className="py-3 pr-4">{category.is_active ? "Yes" : "No"}</td>
                        <td className="py-3">
                          <div className="flex gap-2">
                            <button onClick={() => handleEdit(category.id)} className="text-sm text-primary-600 hover:underline">Save</button>
                            <button onClick={() => setEditingId(null)} className="text-sm text-gray-500 hover:underline">Cancel</button>
                          </div>
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="py-3 pr-4 font-medium text-gray-900">{category.name}</td>
                        <td className="py-3 pr-4 text-gray-500">{category.slug}</td>
                        <td className="py-3 pr-4 text-gray-500">{category.description || "—"}</td>
                        <td className="py-3 pr-4">{category.is_active ? "Yes" : "No"}</td>
                        <td className="py-3">
                          <div className="flex gap-2">
                            <button onClick={() => startEdit(category)} className="text-sm text-primary-600 hover:underline">Edit</button>
                            <button onClick={() => handleDelete(category.id)} className="text-sm text-red-600 hover:underline">Delete</button>
                          </div>
                        </td>
                      </>
                    )}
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
