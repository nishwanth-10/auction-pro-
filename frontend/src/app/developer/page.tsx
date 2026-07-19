"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { formatCents } from "@/lib/utils";
import { Skeleton } from "@/components/ui/Skeleton";

type DevopsData = {
  system: {
    app_name: string;
    app_version: string;
    debug: boolean;
    python_version: string;
    uptime_seconds: number;
  };
  infrastructure: {
    database: { connected: boolean; type: string };
    s3: { connected: boolean; bucket: string | null; region: string };
    stripe: { configured: boolean };
    email: { configured: boolean };
  };
  stats: {
    users: number;
    admins: number;
    products: number;
    auctions: number;
    live_auctions: number;
    bids: number;
    orders: number;
    revenue_cents: number;
  };
};

export default function DeveloperPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [data, setData] = useState<DevopsData | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  // Create user form
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [role, setRole] = useState("ADMIN");
  const [creating, setCreating] = useState(false);
  const [createResult, setCreateResult] = useState("");

  useEffect(() => {
    if (!loading && !user) router.push("/auth/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user || (user.role !== "ADMIN" && user.role !== "STAFF")) return;
    setFetching(true);
    api.get<DevopsData>("/api/v1/admin/devops")
      .then(setData)
      .catch(() => setError("Failed to load devops data"))
      .finally(() => setFetching(false));
  }, [user]);

  async function handleCreateUser(e: React.FormEvent) {
    e.preventDefault();
    setCreateResult("");
    setCreating(true);
    try {
      await api.post("/api/v1/users", {
        email, password, first_name: firstName, last_name: lastName, role, is_active: true, is_verified: true,
      });
      setCreateResult(`✅ User ${email} created successfully`);
      setEmail(""); setPassword(""); setFirstName(""); setLastName("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create user";
      setCreateResult(`❌ ${msg}`);
    } finally {
      setCreating(false);
    }
  }

  if (loading || !user) return null;

  function fmtUptime(sec: number) {
    const d = Math.floor(sec / 86400);
    const h = Math.floor((sec % 86400) / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return `${d}d ${h}h ${m}m`;
  }

  return (
    <main className="min-h-screen animate-fade-in">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Developer Console</h1>
          <p className="mt-1 text-sm text-gray-500">Infrastructure, analytics, and admin management</p>
        </div>

        {error && <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700 mb-6">{error}</div>}

        {fetching ? (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[...Array(8)].map((_, i) => <Skeleton key={i} className="h-24 rounded-xl" />)}
            </div>
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-64 rounded-xl" />
          </div>
        ) : data ? (
          <div className="space-y-8">
            {/* Infrastructure Status */}
            <section>
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <span className="text-xl">⚙️</span> Infrastructure
              </h2>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: "App Version", value: `v${data.system.app_version}`, icon: "📦", status: data.system.debug ? "warning" : "ok" },
                  { label: "Python", value: data.system.python_version, icon: "🐍", status: "ok" },
                  { label: "Uptime", value: fmtUptime(data.system.uptime_seconds), icon: "⏱️", status: "ok" },
                  { label: "Debug Mode", value: data.system.debug ? "ON" : "OFF", icon: "🔧", status: data.system.debug ? "warning" : "ok" },
                  { label: "Database", value: data.infrastructure.database.connected ? "Connected" : "Disconnected", icon: "🗄️", status: data.infrastructure.database.connected ? "ok" : "error" },
                  { label: "S3 Storage", value: data.infrastructure.s3.connected ? "Connected" : "Disconnected", icon: "☁️", status: data.infrastructure.s3.connected ? "ok" : "error" },
                  { label: "Stripe", value: data.infrastructure.stripe.configured ? "Configured" : "Not configured", icon: "💳", status: data.infrastructure.stripe.configured ? "ok" : "warning" },
                  { label: "Email", value: data.infrastructure.email.configured ? "Configured" : "Not configured", icon: "📧", status: data.infrastructure.email.configured ? "ok" : "warning" },
                ].map((item) => (
                  <div key={item.label} className={`relative rounded-xl border p-5 shadow-sm ${
                    item.status === "error" ? "bg-red-50 border-red-200" :
                    item.status === "warning" ? "bg-amber-50 border-amber-200" :
                    "bg-white"
                  }`}>
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-gray-500">{item.label}</p>
                      <span className="text-xl">{item.icon}</span>
                    </div>
                    <p className={`mt-1 font-semibold ${
                      item.status === "error" ? "text-red-700" :
                      item.status === "warning" ? "text-amber-700" :
                      "text-gray-900"
                    }`}>{item.value}</p>
                  </div>
                ))}
              </div>
            </section>

            {/* Analytics */}
            <section>
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <span className="text-xl">📊</span> Platform Analytics
              </h2>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: "Total Users", value: data.stats.users, icon: "👥", color: "from-blue-500 to-blue-600" },
                  { label: "Admins", value: data.stats.admins, icon: "🛡️", color: "from-purple-500 to-purple-600" },
                  { label: "Products", value: data.stats.products, icon: "📦", color: "from-emerald-500 to-emerald-600" },
                  { label: "Auctions", value: data.stats.auctions, icon: "🔨", color: "from-orange-500 to-orange-600" },
                  { label: "Live Now", value: data.stats.live_auctions, icon: "🔴", color: "from-red-500 to-red-600" },
                  { label: "Total Bids", value: data.stats.bids, icon: "📈", color: "from-cyan-500 to-cyan-600" },
                  { label: "Orders", value: data.stats.orders, icon: "📋", color: "from-indigo-500 to-indigo-600" },
                  { label: "Revenue", value: formatCents(data.stats.revenue_cents), icon: "💰", color: "from-green-500 to-green-600" },
                ].map((stat) => (
                  <div key={stat.label} className="relative overflow-hidden rounded-xl bg-white border p-5 shadow-sm">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm text-gray-500">{stat.label}</p>
                        <p className="mt-1 text-2xl font-bold text-gray-900">{stat.value}</p>
                      </div>
                      <div className={`flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br ${stat.color} text-xl shadow-sm`}>
                        {stat.icon}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Create Admin User */}
            <section>
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <span className="text-xl">👤</span> Create Admin User
              </h2>
              <div className="card p-6 max-w-lg">
                <form onSubmit={handleCreateUser} className="space-y-4">
                  {createResult && (
                    <div className={`rounded-lg p-3 text-sm ${createResult.startsWith("✅") ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
                      {createResult}
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="label">First Name</label>
                      <input className="input" value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
                    </div>
                    <div>
                      <label className="label">Last Name</label>
                      <input className="input" value={lastName} onChange={(e) => setLastName(e.target.value)} required />
                    </div>
                  </div>

                  <div>
                    <label className="label">Email</label>
                    <input type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required />
                  </div>

                  <div>
                    <label className="label">Password</label>
                    <input type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
                  </div>

                  <div>
                    <label className="label">Role</label>
                    <select className="input" value={role} onChange={(e) => setRole(e.target.value)}>
                      <option value="ADMIN">Admin</option>
                      <option value="STAFF">Staff</option>
                      <option value="USER">User</option>
                    </select>
                  </div>

                  <button type="submit" className="btn-primary" disabled={creating}>
                    {creating ? "Creating..." : "Create User"}
                  </button>
                </form>
              </div>
            </section>
          </div>
        ) : null}
      </div>
    </main>
  );
}
