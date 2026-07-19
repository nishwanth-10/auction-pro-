"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { Category, Product, ProductImage } from "@/types";

export default function EditProductPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [categories, setCategories] = useState<Category[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [condition, setCondition] = useState("Used");
  const [categoryId, setCategoryId] = useState("");
  const [sku, setSku] = useState("");
  const [retailPrice, setRetailPrice] = useState("");
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [images, setImages] = useState<ProductImage[]>([]);
  const [uploading, setUploading] = useState(false);
  const [deletingImageId, setDeletingImageId] = useState<number | null>(null);

  useEffect(() => {
    if (!loading && (!user || (user.role !== "ADMIN" && user.role !== "STAFF"))) {
      router.push("/auth/login");
    }
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      try {
        const [product, cats] = await Promise.all([
          api.get<Product>(`/api/v1/products/${id}`),
          api.get<Category[]>("/api/v1/categories/all"),
        ]);
        setTitle(product.title);
        setDescription(product.description);
        setCondition(product.condition);
        setCategoryId(product.category_id?.toString() || "");
        setSku(product.sku || "");
        setRetailPrice(product.retail_price != null ? (product.retail_price / 100).toFixed(2) : "");
        setImages(product.images || []);
        setCategories(cats);
      } catch {
        setError("Failed to load product");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, id]);

  async function handleUploadImage(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      const newImage = await api.uploadFile<ProductImage>(`/api/v1/products/${id}/images`, file);
      setImages((prev) => [...prev, newImage]);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to upload image";
      setError(msg);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }

  async function handleDeleteImage(imageId: number) {
    if (!confirm("Delete this image?")) return;
    setDeletingImageId(imageId);
    setError("");
    try {
      await api.delete(`/api/v1/products/${id}/images/${imageId}`);
      setImages((prev) => prev.filter((img) => img.id !== imageId));
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to delete image";
      setError(msg);
    } finally {
      setDeletingImageId(null);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const body: Record<string, unknown> = { title, description, condition };
      if (sku) body.sku = sku;
      else body.sku = null;
      body.retail_price = retailPrice ? Math.round(parseFloat(retailPrice) * 100) : null;
      body.category_id = categoryId ? parseInt(categoryId) : null;
      await api.patch(`/api/v1/products/${id}`, body);
      router.push("/admin/products");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to update product";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading || !user || fetching) return null;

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
        <h1 className="mt-4 text-2xl font-bold text-gray-900">Edit Product</h1>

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

          <div className="flex gap-4 pt-2">
            <button type="submit" className="btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Changes"}
            </button>
            <Link href="/admin/products" className="btn-secondary">Cancel</Link>
          </div>
        </form>

        <div className="mt-10">
          <h2 className="text-lg font-bold text-gray-900 mb-4">Images</h2>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4 mb-6">
            {images.map((img) => (
              <div key={img.id} className="relative group rounded-lg overflow-hidden border bg-gray-50">
                <img
                  src={img.url}
                  alt=""
                  className="w-full h-32 object-cover"
                />
                <button
                  onClick={() => handleDeleteImage(img.id)}
                  disabled={deletingImageId === img.id}
                  className="absolute top-1 right-1 bg-red-600 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition disabled:opacity-50"
                >
                  {deletingImageId === img.id ? "..." : "Delete"}
                </button>
              </div>
            ))}
          </div>

          <div>
            <label className="label">Upload new image</label>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleUploadImage}
              disabled={uploading}
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
            />
            {uploading && <p className="text-sm text-gray-500 mt-1">Uploading...</p>}
          </div>
        </div>
      </section>
    </main>
  );
}
