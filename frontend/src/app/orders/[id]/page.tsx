"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/utils";
import type { Order } from "@/types";

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loading } = useAuth();
  const [order, setOrder] = useState<Order | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    async function load() {
      setFetching(true);
      try {
        const res = await api.get<Order>(`/api/v1/orders/${id}`);
        setOrder(res);
      } catch {
        setError("Failed to load order");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, id]);

  if (loading || !user) return null;

  if (fetching) {
    return (
      <main className="min-h-screen">
        <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="space-y-4">
            <div className="h-8 w-48 bg-gray-100 rounded" />
            <div className="h-32 w-full bg-gray-100 rounded" />
          </div>
        </div>
      </main>
    );
  }

  if (error || !order) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <p className="text-gray-500 mb-4">{error || "Order not found"}</p>
          <Link href="/orders" className="text-primary-600 hover:underline">Back to orders</Link>
        </div>
      </main>
    );
  }

  const product = order.auction?.product;

  return (
    <main className="min-h-screen">
      <div className="animate-fade-in mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
        <nav className="mb-6 text-sm text-gray-500">
          <Link href="/" className="hover:text-gray-700">Home</Link>
          <span className="mx-2">/</span>
          <Link href="/orders" className="hover:text-gray-700">Orders</Link>
          <span className="mx-2">/</span>
          <span className="text-gray-900">#{order.id}</span>
        </nav>

        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Order #{order.id}</h1>
          <span className={`text-sm font-medium px-3 py-1 rounded-full ${
            order.status === "PAYMENT_PENDING" ? "bg-yellow-100 text-yellow-700" :
            order.status === "PAID" ? "bg-blue-100 text-blue-700" :
            order.status === "PROCESSING" ? "bg-purple-100 text-purple-700" :
            order.status === "SHIPPED" ? "bg-indigo-100 text-indigo-700" :
            order.status === "COMPLETED" ? "bg-green-100 text-green-700" :
            "bg-gray-100 text-gray-600"
          }`}>{order.status.replace(/_/g, " ")}</span>
        </div>

        {searchParams.get("payment") === "success" && (
          <div className="rounded-lg bg-green-50 p-4 text-sm text-green-700 mb-6">Payment successful!</div>
        )}

        {order.status === "PAYMENT_PENDING" && (
          <div className="mb-6">
            <Link href={`/payment/${order.id}`} className="btn-primary">Pay Now — {formatCents(order.total)}</Link>
          </div>
        )}

        {product && (
          <div className="card p-4 mb-6 flex gap-4 items-center">
            <div className="h-20 w-20 rounded-lg bg-gray-100 flex-shrink-0 flex items-center justify-center text-gray-400 text-xs overflow-hidden">
              {product.images?.[0] ? (
                <img src={product.images[0].url} alt={product.title} className="h-full w-full object-cover" />
              ) : "No img"}
            </div>
            <div>
              <p className="font-medium text-gray-900">{product.title}</p>
              <p className="text-sm text-gray-500">{order.fulfillment_type}</p>
            </div>
          </div>
        )}

        <div className="card p-6 space-y-4 mb-6">
          <h2 className="font-semibold text-gray-900">Order Summary</h2>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between text-gray-600">
              <span>Subtotal</span>
              <span className="text-gray-900">{formatCents(order.subtotal)}</span>
            </div>
            <div className="flex justify-between text-gray-600">
              <span>Shipping</span>
              <span className="text-gray-900">{order.shipping_fee ? formatCents(order.shipping_fee) : "Free"}</span>
            </div>
            <div className="flex justify-between text-gray-600">
              <span>Tax</span>
              <span className="text-gray-900">{formatCents(order.tax)}</span>
            </div>
            <hr />
            <div className="flex justify-between font-medium text-gray-900">
              <span>Total</span>
              <span>{formatCents(order.total)}</span>
            </div>
          </div>
        </div>

        {order.shipping_address && (
          <div className="card p-6 space-y-2 mb-6">
            <h2 className="font-semibold text-gray-900">Shipping Address</h2>
            <p className="text-sm text-gray-600">{order.shipping_address.address_line_1}</p>
            {order.shipping_address.address_line_2 && (
              <p className="text-sm text-gray-600">{order.shipping_address.address_line_2}</p>
            )}
            <p className="text-sm text-gray-600">
              {order.shipping_address.city}, {order.shipping_address.state} {order.shipping_address.postal_code}
            </p>
          </div>
        )}

        {order.pickup_appointment && (
          <div className="card p-6 space-y-2 mb-6">
            <h2 className="font-semibold text-gray-900">Pickup Appointment</h2>
            {order.pickup_appointment.pickup_location && (
              <>
                <p className="text-sm font-medium text-gray-900">{order.pickup_appointment.pickup_location.name}</p>
                <p className="text-sm text-gray-600">{order.pickup_appointment.pickup_location.address}</p>
                <p className="text-sm text-gray-600">
                  {order.pickup_appointment.pickup_location.city}, {order.pickup_appointment.pickup_location.state}
                </p>
              </>
            )}
            <p className="text-sm text-gray-600">
              Appointment: {formatDateTime(order.pickup_appointment.appointment_time)}
            </p>
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-blue-700">
              {order.pickup_appointment.status.replace(/_/g, " ")}
            </span>
          </div>
        )}

        <div className="card p-6 space-y-2">
          <h2 className="font-semibold text-gray-900">Timeline</h2>
          <div className="text-sm text-gray-500">
            <div className="flex justify-between py-1">
              <span>Created</span>
              <span>{formatDateTime(order.created_at)}</span>
            </div>
            <div className="flex justify-between py-1">
              <span>Last updated</span>
              <span>{formatDateTime(order.updated_at)}</span>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
