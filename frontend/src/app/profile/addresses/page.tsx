"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { addressesApi } from "@/services/api";
import type { SavedAddress } from "@/types";

export default function AddressBookPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [addresses, setAddresses] = useState<SavedAddress[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<SavedAddress | null>(null);
  const [form, setForm] = useState({
    label: "Home", address_line_1: "", address_line_2: "",
    city: "", state: "", postal_code: "", country: "US", is_default: false,
  });

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  async function load() {
    setFetching(true);
    try {
      const items = await addressesApi.list();
      setAddresses(items);
    } catch {
      setError("Failed to load addresses");
    } finally {
      setFetching(false);
    }
  }

  useEffect(() => { if (user) load(); }, [user]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    try {
      if (editing) {
        await addressesApi.update(editing.id, form);
      } else {
        await addressesApi.create(form);
      }
      setShowForm(false);
      setEditing(null);
      setForm({ label: "Home", address_line_1: "", address_line_2: "", city: "", state: "", postal_code: "", country: "US", is_default: false });
      await load();
    } catch {
      setError("Failed to save address");
    }
  }

  async function handleDelete(id: number) {
    if (!confirm("Delete this address?")) return;
    try {
      await addressesApi.delete(id);
      await load();
    } catch {
      setError("Failed to delete address");
    }
  }

  function startEdit(addr: SavedAddress) {
    setEditing(addr);
    setForm({
      label: addr.label, address_line_1: addr.address_line_1,
      address_line_2: addr.address_line_2 || "", city: addr.city,
      state: addr.state, postal_code: addr.postal_code,
      country: addr.country, is_default: addr.is_default,
    });
    setShowForm(true);
  }

  if (loading || !user) return null;

  return (
    <main className="min-h-screen max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Address Book</h1>

      {error && <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">{error}</div>}

      <button onClick={() => { setShowForm(!showForm); setEditing(null); setForm({ label: "Home", address_line_1: "", address_line_2: "", city: "", state: "", postal_code: "", country: "US", is_default: false }); }}
        className="mb-6 px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700">
        {showForm ? "Cancel" : "Add Address"}
      </button>

      {showForm && (
        <form onSubmit={handleSubmit} className="card p-6 mb-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Label</label>
              <input value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Country</label>
              <input value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" required />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Address Line 1</label>
            <input value={form.address_line_1} onChange={(e) => setForm({ ...form, address_line_1: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Address Line 2</label>
            <input value={form.address_line_2} onChange={(e) => setForm({ ...form, address_line_2: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">City</label>
              <input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">State</label>
              <input value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Postal Code</label>
              <input value={form.postal_code} onChange={(e) => setForm({ ...form, postal_code: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" required />
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.is_default}
              onChange={(e) => setForm({ ...form, is_default: e.target.checked })} />
            Set as default address
          </label>
          <button type="submit" className="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700">
            {editing ? "Update" : "Save"} Address
          </button>
        </form>
      )}

      {fetching ? (
        <div className="space-y-4">
          {[...Array(3)].map((_, i) => <div key={i} className="card p-4 h-24"><div className="h-4 w-2/3 bg-gray-100 rounded" /></div>)}
        </div>
      ) : addresses.length === 0 ? (
        <div className="text-center py-16 text-gray-500">No saved addresses</div>
      ) : (
        <div className="space-y-4">
          {addresses.map((a) => (
            <div key={a.id} className="card p-4 flex justify-between items-start">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium text-gray-900">{a.label}</span>
                  {a.is_default && <span className="text-xs bg-primary-100 text-primary-700 px-2 py-0.5 rounded-full">Default</span>}
                </div>
                <p className="text-sm text-gray-600">{a.address_line_1}{a.address_line_2 ? `, ${a.address_line_2}` : ""}</p>
                <p className="text-sm text-gray-600">{a.city}, {a.state} {a.postal_code}</p>
                <p className="text-sm text-gray-500">{a.country}</p>
              </div>
              <div className="flex gap-2">
                <button onClick={() => startEdit(a)} className="text-sm text-primary-600 hover:text-primary-700">Edit</button>
                <button onClick={() => handleDelete(a.id)} className="text-sm text-red-600 hover:text-red-700">Delete</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
