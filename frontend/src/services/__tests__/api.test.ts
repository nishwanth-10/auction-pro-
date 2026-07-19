import { describe, it, expect, vi, beforeEach } from "vitest";

const mockLocalStorage = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] ?? null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
    get length() { return Object.keys(store).length; },
    key: (index: number) => Object.keys(store)[index] ?? null,
  };
})();
Object.defineProperty(global, "localStorage", { value: mockLocalStorage });
Object.defineProperty(global, "window", { value: { location: { href: "" } }, writable: true, configurable: true });

const mockFetch = vi.fn();
global.fetch = mockFetch;

beforeEach(() => {
  mockFetch.mockReset();
  mockLocalStorage.clear();
});

describe("api client", () => {
  it("should make a GET request with auth header", async () => {
    localStorage.setItem("access_token", "test-token");
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ id: 1, email: "test@test.com" }),
    });

    const { api } = await import("@/lib/api");
    const result = await api.get("/api/v1/auth/me");

    expect(result).toEqual({ id: 1, email: "test@test.com" });
    expect(mockFetch).toHaveBeenCalledTimes(1);

    const callUrl = mockFetch.mock.calls[0][0];
    const callOptions = mockFetch.mock.calls[0][1];
    expect(callUrl).toContain("/api/v1/auth/me");
    expect(callOptions.headers.Authorization).toBe("Bearer test-token");
  });

  it("should throw ApiError on failed request", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ detail: "Not found" }),
    });

    const { api, ApiError } = await import("@/lib/api");

    await expect(api.get("/api/v1/products/999")).rejects.toThrow(ApiError);
  });

  it("should refresh token on 401 and retry", async () => {
    localStorage.setItem("access_token", "expired-token");
    localStorage.setItem("refresh_token", "valid-refresh");

    mockFetch
      .mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: () => Promise.resolve({ detail: "Unauthorized" }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () =>
          Promise.resolve({
            access_token: "new-access",
            refresh_token: "new-refresh",
          }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ id: 1, email: "test@test.com" }),
      });

    const { api } = await import("@/lib/api");
    const result = await api.get("/api/v1/auth/me");

    expect(result).toEqual({ id: 1, email: "test@test.com" });
    expect(mockFetch).toHaveBeenCalledTimes(3);
    expect(localStorage.getItem("access_token")).toBe("new-access");
    expect(localStorage.getItem("refresh_token")).toBe("new-refresh");
  });
});

describe("API services", () => {
  it("should have auctionsApi with placeBid", async () => {
    const { auctionsApi } = await import("@/services/api");
    expect(auctionsApi.placeBid).toBeDefined();
  });

  it("should have paymentsApi", async () => {
    const { paymentsApi } = await import("@/services/api");
    expect(paymentsApi.createPaymentIntent).toBeDefined();
  });

  it("should have bidsApi", async () => {
    const { bidsApi } = await import("@/services/api");
    expect(bidsApi.list).toBeDefined();
    expect(bidsApi.delete).toBeDefined();
  });

  it("should have adminApi with user management", async () => {
    const { adminApi } = await import("@/services/api");
    expect(adminApi.createUser).toBeDefined();
    expect(adminApi.users).toBeDefined();
  });

  it("should have addressesApi", async () => {
    const { addressesApi } = await import("@/services/api");
    expect(addressesApi.list).toBeDefined();
    expect(addressesApi.create).toBeDefined();
    expect(addressesApi.delete).toBeDefined();
  });
});
