"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents } from "@/lib/utils";
import type { Auction, Order, PickupLocation } from "@/types";

export default function CheckoutPage() {
  const { auction_id } = useParams<{ auction_id: string }>();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [auction, setAuction] = useState<Auction | null>(null);
  const [pickupLocations, setPickupLocations] = useState<PickupLocation[]>([]);
  const [fulfillment, setFulfillment] = useState<"SHIPPING" | "PICKUP">("SHIPPING");
  const [address1, setAddress1] = useState("");
  const [address2, setAddress2] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [pickupLocationId, setPickupLocationId] = useState("");
  const [appointmentTime, setAppointmentTime] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    const u = user;
    if (!u) return;
    async function load() {
      try {
        const [auc, locs] = await Promise.all([
          api.get<Auction>(`/api/v1/auctions/${auction_id}`),
          api.get<PickupLocation[]>("/api/v1/orders/pickup-locations"),
        ]);
        setAuction(auc);
        setPickupLocations(locs);

        if (auc.status !== "SOLD") {
          setError("This auction is not available for checkout");
        }
        if (auc.winner_user_id !== u!.id) {
          setError("Only the winning bidder can checkout");
        }
      } catch {
        setError("Failed to load auction");
      }
    }
    load();
  }, [user, auction_id]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const body: Record<string, unknown> = {
        auction_id: parseInt(auction_id),
        fulfillment_type: fulfillment,
      };

      if (fulfillment === "SHIPPING") {
        body.shipping_address = {
          address_line_1: address1,
          address_line_2: address2 || null,
          city,
          state,
          postal_code: postalCode,
          country: "US",
        };
      } else {
        body.pickup_location_id = parseInt(pickupLocationId);
        body.appointment_time = new Date(appointmentTime).toISOString();
      }

      await api.post<Order>("/api/v1/orders/checkout", body);
      router.push("/orders");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Checkout failed";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading || !user) return null;

  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 16);

  return (
    <main className="min-h-screen">
      <section className="mx-auto max-w-2xl px-4 py-8 sm:px-6 lg:px-8 animate-fade-in">
        <Link href={`/auctions/${auction_id}`} className="text-sm text-primary-600 hover:underline">&larr; Back to auction</Link>
        <h1 className="mt-4 text-2xl font-bold text-gray-900">Checkout</h1>

        {auction && (
          <div className="card p-4 my-6 flex items-center justify-between">
            <div>
              <p className="font-medium text-gray-900">{auction.product?.title || `Auction #${auction.id}`}</p>
              <p className="text-sm text-gray-500">Winning bid</p>
            </div>
            <span className="text-lg font-bold text-gray-900">{formatCents(auction.current_price)}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="card p-6 space-y-4">
          {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

          <div>
            <label className="label">Fulfillment Method</label>
            <div className="flex gap-4 mt-1">
              <label className="flex items-center gap-2 text-sm">
                <input type="radio" name="fulfillment" value="SHIPPING" checked={fulfillment === "SHIPPING"} onChange={() => setFulfillment("SHIPPING")} />
                Shipping
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="radio" name="fulfillment" value="PICKUP" checked={fulfillment === "PICKUP"} onChange={() => setFulfillment("PICKUP")} />
                Pickup
              </label>
            </div>
          </div>

          {fulfillment === "SHIPPING" ? (
            <>
              <div>
                <label htmlFor="addr1" className="label">Address Line 1</label>
                <input id="addr1" className="input" value={address1} onChange={(e) => setAddress1(e.target.value)} required />
              </div>
              <div>
                <label htmlFor="addr2" className="label">Address Line 2</label>
                <input id="addr2" className="input" value={address2} onChange={(e) => setAddress2(e.target.value)} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label htmlFor="city" className="label">City</label>
                  <input id="city" className="input" value={city} onChange={(e) => setCity(e.target.value)} required />
                </div>
                <div>
                  <label htmlFor="state" className="label">State</label>
                  <input id="state" className="input" value={state} onChange={(e) => setState(e.target.value)} required />
                </div>
              </div>
              <div>
                <label htmlFor="zip" className="label">Postal Code</label>
                <input id="zip" className="input" value={postalCode} onChange={(e) => setPostalCode(e.target.value)} required />
              </div>
            </>
          ) : (
            <>
              <div>
                <label htmlFor="pickupLoc" className="label">Pickup Location</label>
                <select id="pickupLoc" className="input" value={pickupLocationId} onChange={(e) => setPickupLocationId(e.target.value)} required>
                  <option value="">Select location</option>
                  {pickupLocations.map((loc) => (
                    <option key={loc.id} value={loc.id}>{loc.name} — {loc.city}, {loc.state}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="aptTime" className="label">Appointment Time</label>
                <input id="aptTime" type="datetime-local" className="input" value={appointmentTime || tomorrow} onChange={(e) => setAppointmentTime(e.target.value)} required />
              </div>
            </>
          )}

          <button type="submit" className="btn-primary w-full" disabled={submitting || !!error}>
            {submitting ? "Processing..." : `Place Order — ${auction ? formatCents(auction.current_price) : ""}`}
          </button>
        </form>
      </section>
    </main>
  );
}
