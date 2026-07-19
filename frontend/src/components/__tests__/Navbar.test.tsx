import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({
    user: { id: 1, email: "test@test.com", first_name: "Test", last_name: "User", role: "USER" },
    loading: false,
    logout: vi.fn(),
  }),
}));

vi.mock("@/components/NotificationBell", () => ({
  NotificationBell: () => null,
}));

import { Navbar } from "@/components/Navbar";

describe("Navbar", () => {
  beforeEach(() => {
    render(<Navbar />);
  });

  it("renders the brand name", () => {
    expect(screen.getByText("Auction")).toBeInTheDocument();
  });

  it("shows link to Auctions for logged-in users", () => {
    expect(screen.getByText("Auctions")).toBeInTheDocument();
  });

  it("shows link to Products", () => {
    expect(screen.getByText("Products")).toBeInTheDocument();
  });

  it("shows link to Dashboard", () => {
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
  });

  it("shows sign out button for logged-in users", () => {
    expect(screen.getByText("Sign out")).toBeInTheDocument();
  });
});
