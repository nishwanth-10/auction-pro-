import { api } from "@/lib/api";
import type { Auction, Bid, Category, Order, PaginatedResponse, Payment, PickupLocation, Product, SavedAddress, User } from "@/types";

export const authApi = {
  login: (data: { email: string; password: string }) => api.post("/api/v1/auth/login", data),
  register: (data: { email: string; password: string; confirm_password: string; first_name: string; last_name: string }) =>
    api.post("/api/v1/auth/register", data),
  refresh: (refresh_token: string) => api.post("/api/v1/auth/refresh", { refresh_token }),
  logout: (refresh_token: string) => api.post("/api/v1/auth/logout", { refresh_token }),
  me: () => api.get<User>("/api/v1/auth/me"),
  update: (data: Partial<User>) => api.patch<User>("/api/v1/auth/me", data),
  changePassword: (data: { current_password: string; new_password: string }) =>
    api.post("/api/v1/auth/change-password", data),
};

export const productsApi = {
  list: (params?: { category_id?: string; search?: string; page?: number }) => {
    const q = new URLSearchParams();
    if (params?.category_id) q.set("category_id", params.category_id);
    if (params?.search) q.set("search", params.search);
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Product>>(`/api/v1/products${qs ? `?${qs}` : ""}`);
  },
  get: (id: number) => api.get<Product>(`/api/v1/products/${id}`),
  bySlug: (slug: string) => api.get<Product>(`/api/v1/products/by-slug/${slug}`),
  create: (data: Partial<Product>) => api.post<Product>("/api/v1/products", data),
  update: (id: number, data: Partial<Product>) => api.patch<Product>(`/api/v1/products/${id}`, data),
  delete: (id: number) => api.delete(`/api/v1/products/${id}`),
  uploadImage: (productId: number, file: File) => api.uploadFile(`/api/v1/products/${productId}/images`, file),
  deleteImage: (productId: number, imageId: number) => api.delete(`/api/v1/products/${productId}/images/${imageId}`),
};

export const categoriesApi = {
  list: () => api.get<Category[]>("/api/v1/categories"),
  getAll: () => api.get<Category[]>("/api/v1/categories/all"),
  get: (id: number) => api.get<Category>(`/api/v1/categories/${id}`),
  create: (data: Partial<Category>) => api.post<Category>("/api/v1/categories", data),
  update: (id: number, data: Partial<Category>) => api.patch<Category>(`/api/v1/categories/${id}`, data),
  delete: (id: number) => api.delete(`/api/v1/categories/${id}`),
};

export const auctionsApi = {
  list: (params?: { status?: string; page?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status_filter", params.status);
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Auction>>(`/api/v1/auctions${qs ? `?${qs}` : ""}`);
  },
  get: (id: number) => api.get<Auction>(`/api/v1/auctions/${id}`),
  myBids: () => api.get<Auction[]>("/api/v1/auctions/my-bids"),
  watchlist: () => api.get<Auction[]>("/api/v1/auctions/watchlist"),
  create: (data: Partial<Auction>) => api.post<Auction>("/api/v1/auctions", data),
  update: (id: number, data: Partial<Auction>) => api.patch<Auction>(`/api/v1/auctions/${id}`, data),
  start: (id: number) => api.post<Auction>(`/api/v1/auctions/${id}/start`),
  end: (id: number) => api.post<Auction>(`/api/v1/auctions/${id}/end`),
  cancel: (id: number) => api.post<Auction>(`/api/v1/auctions/${id}/cancel`),
  delete: (id: number) => api.delete(`/api/v1/auctions/${id}`),
  placeBid: (auctionId: number, amount: number) =>
    api.post<Bid>(`/api/v1/auctions/${auctionId}/bid`, { amount }),
  toggleWatch: (auctionId: number) =>
    api.post<{ message: string }>(`/api/v1/auctions/${auctionId}/watch`),
};

export const bidsApi = {
  list: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Bid>>(`/api/v1/bids${qs ? `?${qs}` : ""}`);
  },
  auctionBids: (auctionId: number) => api.get<Bid[]>(`/api/v1/bids/auction/${auctionId}`),
  myBidAuctions: () => api.get<Auction[]>("/api/v1/bids/my-auctions"),
  delete: (bidId: number) => api.delete(`/api/v1/bids/${bidId}`),
};

export const ordersApi = {
  list: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Order>>(`/api/v1/orders${qs ? `?${qs}` : ""}`);
  },
  adminList: (params?: { status?: string; page?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status_filter", params.status);
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Order>>(`/api/v1/orders/admin${qs ? `?${qs}` : ""}`);
  },
  get: (id: number) => api.get<Order>(`/api/v1/orders/${id}`),
  checkout: (data: Record<string, unknown>) => api.post<Order>("/api/v1/orders/checkout", data),
  update: (id: number, data: Record<string, unknown>) => api.patch<Order>(`/api/v1/orders/${id}`, data),
};

export const paymentsApi = {
  list: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Payment>>(`/api/v1/payments${qs ? `?${qs}` : ""}`);
  },
  adminList: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Payment>>(`/api/v1/payments/admin${qs ? `?${qs}` : ""}`);
  },
  get: (id: number) => api.get<Payment>(`/api/v1/payments/${id}`),
  createPaymentIntent: (orderId: number) =>
    api.post<{ client_secret: string; payment_intent_id: string; amount: number }>(
      `/api/v1/payments/create-payment-intent/${orderId}`
    ),
};

export const notificationsApi = {
  list: (params?: { unread_only?: boolean; page_size?: number }) => {
    const q = new URLSearchParams();
    if (params?.unread_only) q.set("unread_only", "true");
    if (params?.page_size) q.set("page_size", String(params.page_size));
    const qs = q.toString();
    return api.get<PaginatedResponse<Notification>>(`/api/v1/notifications${qs ? `?${qs}` : ""}`);
  },
  unreadCount: () => api.get<{ count: number }>("/api/v1/notifications/unread-count"),
  markRead: (id: number) => api.patch(`/api/v1/notifications/${id}/read`),
  markAllRead: () => api.patch("/api/v1/notifications/read-all"),
};

export const pickupApi = {
  locations: () => api.get<PickupLocation[]>("/api/v1/orders/pickup-locations"),
  createLocation: (data: Partial<PickupLocation>) =>
    api.post<PickupLocation>("/api/v1/orders/pickup-locations", data),
  updateLocation: (id: number, data: Partial<PickupLocation>) =>
    api.patch<PickupLocation>(`/api/v1/orders/pickup-locations/${id}`, data),
  appointments: (params?: { status_filter?: string; page?: number }) => {
    const q = new URLSearchParams();
    if (params?.status_filter) q.set("status_filter", params.status_filter);
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<import("@/types").PickupAppointment>>(`/api/v1/orders/pickup-appointments${qs ? `?${qs}` : ""}`);
  },
  updateStatus: (orderId: number, status: string) =>
    api.patch<import("@/types").PickupAppointment>(`/api/v1/orders/${orderId}/pickup-status?status=${status}`),
};

export const addressesApi = {
  list: () => api.get<SavedAddress[]>("/api/v1/addresses"),
  create: (data: Partial<SavedAddress>) => api.post<SavedAddress>("/api/v1/addresses", data),
  update: (id: number, data: Partial<SavedAddress>) => api.patch<SavedAddress>(`/api/v1/addresses/${id}`, data),
  delete: (id: number) => api.delete(`/api/v1/addresses/${id}`),
};

export const adminApi = {
  stats: () => api.get<Record<string, number>>("/api/v1/admin/stats"),
  devops: () => api.get<Record<string, unknown>>("/api/v1/admin/devops"),
  auditLogs: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<Record<string, unknown>>>(`/api/v1/admin/audit-logs${qs ? `?${qs}` : ""}`);
  },
  users: (params?: { page?: number }) => {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    const qs = q.toString();
    return api.get<PaginatedResponse<User>>(`/api/v1/users${qs ? `?${qs}` : ""}`);
  },
  getUser: (id: number) => api.get<User>(`/api/v1/users/${id}`),
  createUser: (data: Record<string, unknown>) => api.post<User>("/api/v1/users", data),
  updateUser: (id: number, data: Record<string, unknown>) => api.patch<User>(`/api/v1/users/${id}`, data),
  deleteUser: (id: number) => api.delete(`/api/v1/users/${id}`),
};
