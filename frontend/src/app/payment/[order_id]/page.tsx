"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Elements, PaymentElement, useStripe, useElements } from "@stripe/react-stripe-js";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { getStripe } from "@/lib/stripe";
import { formatCents } from "@/lib/utils";
import type { Order } from "@/types";

function PaymentForm({ orderId, amount }: { orderId: string; amount: number }) {
  const stripe = useStripe();
  const elements = useElements();
  const router = useRouter();
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!stripe || !elements) return;
    setProcessing(true);
    setError("");

    const { error: submitError } = await elements.submit();
    if (submitError) {
      setError(submitError.message || "Payment failed");
      setProcessing(false);
      return;
    }

    const { error: payError } = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: `${window.location.origin}/orders/${orderId}?payment=success`,
      },
      redirect: "if_required",
    });

    if (payError) {
      setError(payError.message || "Payment failed");
      setProcessing(false);
    } else {
      router.push(`/orders/${orderId}?payment=success`);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="card p-6 space-y-4">
      {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
      <div className="text-lg font-semibold text-gray-900">Pay {formatCents(amount)}</div>
      <PaymentElement />
      <button type="submit" className="btn-primary w-full" disabled={!stripe || processing}>
        {processing ? "Processing..." : "Pay Now"}
      </button>
    </form>
  );
}

export default function PaymentPage() {
  const { order_id } = useParams<{ order_id: string }>();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [clientSecret, setClientSecret] = useState("");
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
        const [orderRes, intentRes] = await Promise.all([
          api.get<Order>(`/api/v1/orders/${order_id}`),
          api.post<{ client_secret: string }>(`/api/v1/payments/create-payment-intent/${order_id}`),
        ]);
        setOrder(orderRes);
        setClientSecret(intentRes.client_secret);
      } catch {
        setError("Failed to initialize payment");
      } finally {
        setFetching(false);
      }
    }
    load();
  }, [user, order_id]);

  if (loading || !user) return null;

  return (
    <main className="min-h-screen">
      <section className="mx-auto max-w-md px-4 py-8 sm:px-6 lg:px-8 animate-fade-in">
        <Link href={`/orders/${order_id}`} className="text-sm text-primary-600 hover:underline">&larr; Back to order</Link>
        <h1 className="mt-4 text-2xl font-bold text-gray-900 mb-8">Payment</h1>

        {fetching ? (
          <div className="card p-6 space-y-3">
            <div className="h-6 w-1/2 bg-gray-100 rounded" />
            <div className="h-20 w-full bg-gray-100 rounded" />
          </div>
        ) : error ? (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</div>
        ) : clientSecret && order ? (
          <Elements stripe={getStripe()} options={{ clientSecret }}>
            <PaymentForm orderId={order_id} amount={order.total} />
          </Elements>
        ) : null}
      </section>
    </main>
  );
}
