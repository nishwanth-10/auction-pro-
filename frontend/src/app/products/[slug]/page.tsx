"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { productsApi, auctionsApi } from "@/services/api";
import { formatCents } from "@/lib/utils";
import { Skeleton } from "@/components/ui/Skeleton";
import { Badge } from "@/components/ui/Badge";
import { EmptyState } from "@/components/ui/EmptyState";
import type { Auction, Product } from "@/types";

export default function ProductDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const { user } = useAuth();
  const [product, setProduct] = useState<Product | null>(null);
  const [auction, setAuction] = useState<Auction | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [currentImage, setCurrentImage] = useState(0);

  useEffect(() => {
    async function load() {
      setFetching(true);
      try {
        const detail = await productsApi.bySlug(slug);
        setProduct(detail);
        const auctionsRes = await auctionsApi.list({ status: "LIVE", page: 1 });
        const matching = auctionsRes.items.find((a) => a.product_id === detail.id);
        if (matching) setAuction(matching);
      } catch {
        setError("Product not found");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [slug]);

  if (fetching) {
    return (
      <main className="min-h-screen">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <Skeleton className="h-8 w-48 mb-8" />
          <div className="grid gap-8 lg:grid-cols-2">
            <Skeleton className="aspect-square rounded-xl" />
            <div className="space-y-4">
              <Skeleton className="h-8 w-3/4" />
              <Skeleton className="h-4 w-1/3" />
              <Skeleton className="h-20 w-full" />
            </div>
          </div>
        </div>
      </main>
    );
  }

  if (error || !product) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <EmptyState message={error || "Product not found"} actionLabel="Back to products" actionHref="/products" />
      </main>
    );
  }

  const images = product.images?.length ? product.images : [];

  return (
    <main className="min-h-screen">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <nav className="mb-6 text-sm text-gray-500">
          <Link href="/" className="hover:text-gray-700">Home</Link>
          <span className="mx-2">/</span>
          <Link href="/products" className="hover:text-gray-700">Products</Link>
          <span className="mx-2">/</span>
          <span className="text-gray-900">{product.title}</span>
        </nav>

        <div className="grid gap-8 lg:grid-cols-2">
          <div>
            {images.length > 0 ? (
              <>
                <div className="aspect-square rounded-xl bg-gray-100 overflow-hidden mb-4">
                  <img src={images[currentImage]?.url} alt={product.title} className="h-full w-full object-cover" />
                </div>
                {images.length > 1 && (
                  <div className="flex gap-2 overflow-x-auto">
                    {images.map((img, i) => (
                      <button key={img.id} onClick={() => setCurrentImage(i)}
                        className={`h-20 w-20 flex-shrink-0 rounded-lg overflow-hidden border-2 transition-colors ${
                          i === currentImage ? "border-primary-600" : "border-transparent"
                        }`}
                      >
                        <img src={img.url} alt="" className="h-full w-full object-cover" />
                      </button>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="aspect-square rounded-xl bg-gray-100 flex items-center justify-center text-gray-400">No image available</div>
            )}
          </div>

          <div className="space-y-4">
            {product.category && (
              <span className="text-xs font-medium text-primary-600 uppercase tracking-wide">{product.category.name}</span>
            )}
            <h1 className="text-3xl font-bold text-gray-900">{product.title}</h1>
            {product.retail_price != null && (
              <p className="text-2xl font-semibold text-gray-900">${(product.retail_price / 100).toFixed(2)}</p>
            )}
            <Badge>{product.condition}</Badge>

            <hr />

            <div className="space-y-2 text-sm text-gray-600">
              <div className="flex justify-between">
                <span>SKU</span>
                <span className="text-gray-900">{product.sku || "—"}</span>
              </div>
            </div>

            {product.description && (
              <>
                <hr />
                <div>
                  <h2 className="text-lg font-semibold text-gray-900 mb-2">Description</h2>
                  <p className="text-sm text-gray-600 whitespace-pre-wrap">{product.description}</p>
                </div>
              </>
            )}

            <hr />

            {auction ? (
              <div className="card p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">Current Auction</span>
                  <Badge variant="success">LIVE</Badge>
                </div>
                <p className="text-xl font-bold text-gray-900">{formatCents(auction.current_price)}</p>
                <p className="text-sm text-gray-500">{auction.bid_count} bid{auction.bid_count !== 1 ? "s" : ""}</p>
                <Link href={`/auctions/${auction.id}`} className="btn-primary w-full text-center mt-2">View Auction &rarr;</Link>
              </div>
            ) : (
              <div className="card p-4 text-center text-sm text-gray-500">
                No active auction for this product
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
