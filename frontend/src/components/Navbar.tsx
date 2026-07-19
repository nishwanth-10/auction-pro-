"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import { useAuth } from "@/lib/auth";
import { NotificationBell } from "./NotificationBell";

export function Navbar() {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname.startsWith(href);

  const navLink = (href: string, label: string) => (
    <Link
      key={href}
      href={href}
      className={`text-sm font-medium transition-colors duration-150 ${
        isActive(href)
          ? "text-primary-600"
          : "text-gray-600 hover:text-gray-900"
      }`}
    >
      {label}
    </Link>
  );

  return (
    <header className="sticky top-0 z-40 border-b bg-white/80 backdrop-blur-xl">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 items-center justify-between">
          <div className="flex items-center gap-8">
            <Link href="/" className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600 text-sm font-bold text-white">
                A
              </div>
              <span className="text-lg font-bold text-gray-900 hidden sm:block">Auction</span>
            </Link>
            <nav className="hidden md:flex items-center gap-6">
              {navLink("/auctions", "Auctions")}
              {navLink("/products", "Products")}
              {user && navLink("/dashboard", "Dashboard")}
              {user && navLink("/my-bids", "My Bids")}
              {(user?.role === "ADMIN" || user?.role === "STAFF") && navLink("/admin", "Admin")}

            </nav>
          </div>

          <div className="hidden md:flex items-center gap-3">
            {loading ? null : user ? (
              <>
                <NotificationBell />
                <Link
                  href="/profile"
                  className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-100 transition-colors"
                >
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary-100 text-xs font-semibold text-primary-700">
                    {user.first_name?.[0]?.toUpperCase() || user.email[0].toUpperCase()}
                  </div>
                  <span className="hidden lg:block">{user.first_name}</span>
                </Link>
                <button onClick={logout} className="btn-ghost btn-sm">
                  Sign out
                </button>
              </>
            ) : (
              <div className="flex items-center gap-2">
                <Link href="/auth/login" className="btn-ghost btn-sm">
                  Sign in
                </Link>
                <Link href="/auth/register" className="btn-primary btn-sm">
                  Get Started
                </Link>
              </div>
            )}
          </div>

          <button
            className="md:hidden p-2 rounded-lg hover:bg-gray-100 transition-colors"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle menu"
          >
            {mobileOpen ? (
              <svg className="h-5 w-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            ) : (
              <svg className="h-5 w-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            )}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="md:hidden border-t bg-white animate-fade-in">
          <div className="space-y-1 px-4 py-3">
            {[
              ["/auctions", "Auctions"],
              ["/products", "Products"],
              ...(user ? [
                ["/dashboard", "Dashboard"],
                ["/my-bids", "My Bids"],
                ["/watchlist", "Watchlist"],
                ["/notifications", "Notifications"],
                ["/orders", "Orders"],
                ["/profile", "Profile"],
                ...((user.role === "ADMIN" || user.role === "STAFF") ? [["/admin", "Admin Panel"]] : []),

              ] : []),
            ].map(([href, label]) => (
              <Link
                key={href}
                href={href}
                className={`block rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive(href)
                    ? "bg-primary-50 text-primary-700"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
                }`}
              >
                {label}
              </Link>
            ))}
          </div>
          <div className="border-t px-4 py-3">
            {user ? (
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-100 text-xs font-semibold text-primary-700">
                    {user.first_name?.[0]?.toUpperCase() || user.email[0].toUpperCase()}
                  </div>
                  <div>
                    <div className="text-sm font-medium text-gray-900">{user.first_name} {user.last_name}</div>
                    <div className="text-xs text-gray-500">{user.email}</div>
                  </div>
                </div>
                <button onClick={logout} className="text-sm text-red-600 hover:text-red-700 font-medium">
                  Sign out
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <Link href="/auth/login" className="btn-secondary flex-1 text-center">Sign in</Link>
                <Link href="/auth/register" className="btn-primary flex-1 text-center">Get Started</Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
