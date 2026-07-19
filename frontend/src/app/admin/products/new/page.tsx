"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { Category } from "@/types";

export default function NewProductPage() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [categories, setCategories] = useState<Category[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [condition, setCondition] = useState("Used");
  const [categoryId, setCategoryId] = useState("");
  const [sku, setSku] = useState("");
  const [retailPrice, setRetailPrice] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [imageFiles, setImageFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.get<Category[]>("/api/v1/categories/all").then(setCategories).catch(() => {});
  }, [user]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const body: Record<string, unknown> = {
        title,
        description,
        condition,
        sku: sku || null,
        retail_price: retailPrice ? Math.round(parseFloat(retailPrice) * 100) : null,
      };
      if (categoryId) body.category_id = parseInt(categoryId);
      const product = await api.post<{ id: number }>("/api/v1/products", body);

      // Upload images after product is created
      if (imageFiles.length > 0) {
        setUploading(true);
        for (let i = 0; i < imageFiles.length; i++) {
          setUploadProgress(`Uploading image ${i + 1} of ${imageFiles.length}...`);
          await api.uploadFile(`/api/v1/products/${product.id}/images`, imageFiles[i]);
        }
      }

      router.push("/admin/products");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create product";
      setError(msg);
    } finally {
      setSubmitting(false);
      setUploading(false);
      setUploadProgress("");
    }
  }

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    if (e.target.files) {
      setImageFiles(Array.from(e.target.files));
    }
  }

  function removeImage(index: number) {
    setImageFiles((prev) => prev.filter((_, i) => i !== index));
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <header className="border-b">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-gray-900">Auction Platform</Link>
            <nav className="flex items-center gap-4">
              <span className="text-sm text-gray-600">{user.first_name}</span>
              <button onClick={logout} className="text-sm text-gray-600 hover:text-gray-900">Sign out</button>
            </nav>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-2xl px-4 py-8 sm:px-6 lg:px-8">
        <Link href="/admin/products" className="text-sm text-primary-600 hover:underline">&larr; Back to products</Link>
        <h1 className="mt-4 text-2xl font-bold text-gray-900">New Product</h1>

        <form onSubmit={handleSubmit} className="mt-8 card p-6 space-y-4">
          {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

          <div>
            <label htmlFor="title" className="label">Title</label>
            <input id="title" className="input" value={title} onChange={(e) => setTitle(e.target.value)} required />
          </div>

          <div>
            <label htmlFor="description" className="label">Description</label>
            <textarea id="description" className="input" rows={4} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="condition" className="label">Condition</label>
              <select id="condition" className="input" value={condition} onChange={(e) => setCondition(e.target.value)}>
                <option>New</option>
                <option>Like New</option>
                <option>Used</option>
                <option>Fair</option>
                <option>For Parts</option>
              </select>
            </div>
            <div>
              <label htmlFor="category" className="label">Category</label>
              <select id="category" className="input" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                <option value="">None</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="sku" className="label">SKU</label>
              <input id="sku" className="input" value={sku} onChange={(e) => setSku(e.target.value)} />
            </div>
            <div>
              <label htmlFor="price" className="label">Retail Price ($)</label>
              <input id="price" type="number" step="0.01" min="0" className="input" value={retailPrice} onChange={(e) => setRetailPrice(e.target.value)} />
            </div>
          </div>

          {/* Images */}
          <div>
            <label className="label">Images (optional)</label>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              multiple
              onChange={handleFileSelect}
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
            />
            {imageFiles.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-2">
                {imageFiles.map((f, i) => (
                  <div key={i} className="flex items-center gap-2 bg-gray-50 rounded-lg px-3 py-1.5 text-sm">
                    <span className="text-gray-700 truncate max-w-[180px]">{f.name}</span>
                    <button type="button" onClick={() => removeImage(i)} className="text-gray-400 hover:text-red-500">&times;</button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="flex gap-4 pt-2">
            <button type="submit" className="btn-primary" disabled={submitting || uploading}>
              {uploading ? uploadProgress : submitting ? "Creating..." : "Create Product"}
            </button>
            <Link href="/admin/products" className="btn-secondary">Cancel</Link>
          </div>
        </form>
      </section>
    </main>
  );
}
