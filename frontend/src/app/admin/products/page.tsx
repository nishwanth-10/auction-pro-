"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { Category, PaginatedResponse, Product } from "@/types";

export default function AdminProductsPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  async function load() {
    setFetching(true);
    try {
      const res = await api.get<PaginatedResponse<Product>>("/api/v1/products?page_size=100");
      setProducts(res.items);
      const catRes = await api.get<Category[]>("/api/v1/categories/all");
      setCategories(catRes);
    } catch {
      setError("Failed to load products");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user]);

  async function handleDelete(id: number) {
    if (!confirm("Delete this product?")) return;
    try {
      await api.delete(`/api/v1/products/${id}`);
      setProducts((prev) => prev.filter((p) => p.id !== id));
    } catch {
      setError("Failed to delete product");
    }
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <Link href="/products" className="text-sm text-gray-600 hover:text-gray-900">Products</Link>
              <Link href="/admin/categories" className="text-sm text-gray-600 hover:text-gray-900">Categories</Link>
              <span className="text-sm text-gray-600">{user.first_name}</span>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Manage Products</h1>
          <Link href="/admin/products/new" className="btn-primary">+ New Product</Link>
        </div>

        {error && (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>
        )}

        {fetching ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="card p-4">
                <div className="h-5 w-1/3 bg-gray-100 rounded" />
              </div>
            ))}
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            No products yet. <Link href="/admin/products/new" className="text-primary-600 hover:underline">Create one</Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-3 font-medium text-gray-500">Product</th>
                  <th className="pb-3 font-medium text-gray-500">Category</th>
                  <th className="pb-3 font-medium text-gray-500">Price</th>
                  <th className="pb-3 font-medium text-gray-500">Condition</th>
                  <th className="pb-3 font-medium text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((product) => (
                  <tr key={product.id} className="border-b last:border-0">
                    <td className="py-3 pr-4">
                      <Link href={`/admin/products/${product.id}`} className="font-medium text-gray-900 hover:text-primary-600">
                        {product.title}
                      </Link>
                    </td>
                    <td className="py-3 pr-4 text-gray-500">{product.category?.name || "—"}</td>
                    <td className="py-3 pr-4 text-gray-900">
                      {product.retail_price != null ? `$${(product.retail_price / 100).toFixed(2)}` : "—"}
                    </td>
                    <td className="py-3 pr-4 text-gray-500">{product.condition}</td>
                    <td className="py-3">
                      <div className="flex gap-2">
                        <Link href={`/admin/products/${product.id}`} className="text-sm text-primary-600 hover:underline">Edit</Link>
                        <button onClick={() => handleDelete(product.id)} className="text-sm text-red-600 hover:underline">Delete</button>
                      </div>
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
