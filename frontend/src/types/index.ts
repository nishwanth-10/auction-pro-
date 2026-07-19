export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string | null;
  avatar_url: string | null;
  role: "USER" | "ADMIN" | "STAFF";
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
}

export interface Product {
  id: number;
  title: string;
  slug: string;
  description: string;
  condition: string;
  category_id: number | null;
  category: Category | null;
  sku: string | null;
  retail_price: number | null;
  images: ProductImage[];
  created_at: string;
  updated_at: string;
}

export interface ProductImage {
  id: number;
  product_id: number;
  storage_key: string;
  url: string;
  sort_order: number;
  created_at: string;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export type AuctionStatus =
  | "DRAFT"
  | "SCHEDULED"
  | "LIVE"
  | "ENDED"
  | "CANCELLED"
  | "SETTLEMENT_PENDING"
  | "SOLD"
  | "UNSOLD";

export interface Bid {
  id: number;
  auction_id: number;
  user_id: number;
  amount: number;
  created_at: string;
}

export interface Auction {
  id: number;
  product_id: number;
  product?: Product;
  start_time: string;
  end_time: string;
  starting_price: number;
  current_price: number;
  bid_increment: number;
  reserve_price: number | null;
  status: AuctionStatus;
  winner_user_id: number | null;
  bids?: Bid[];
  bid_count: number;
  created_at: string;
  updated_at: string;
}

export type FulfillmentType = "SHIPPING" | "PICKUP";

export type OrderStatus =
  | "PAYMENT_PENDING"
  | "PAID"
  | "PROCESSING"
  | "READY_FOR_PICKUP"
  | "READY_TO_SHIP"
  | "SHIPPED"
  | "COMPLETED"
  | "CANCELLED"
  | "REFUNDED";

export interface ShippingAddress {
  id: number;
  user_id: number;
  order_id: number;
  address_line_1: string;
  address_line_2: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
}

export type PickupAppointmentStatus = "NOT_SCHEDULED" | "SCHEDULED" | "READY" | "COMPLETED" | "MISSED" | "CANCELLED";

export interface PickupAppointment {
  id: number;
  order_id: number;
  pickup_location_id: number;
  pickup_location: PickupLocation | null;
  appointment_time: string;
  status: PickupAppointmentStatus;
}

export interface Order {
  id: number;
  user_id: number;
  auction_id: number;
  auction?: Auction;
  fulfillment_type: FulfillmentType | null;
  status: OrderStatus;
  subtotal: number;
  shipping_fee: number;
  tax: number;
  total: number;
  carrier: string | null;
  tracking_number: string | null;
  shipping_address: ShippingAddress | null;
  pickup_appointment: PickupAppointment | null;
  created_at: string;
  updated_at: string;
}

export interface Payment {
  id: number;
  order_id: number;
  provider: string;
  provider_payment_id: string;
  amount: number;
  currency: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PickupLocation {
  id: number;
  name: string;
  address: string;
  city: string;
  state: string;
  postal_code: string;
  is_active: boolean;
}

export interface Notification {
  id: number;
  user_id: number;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface AppNotification {
  id: number;
  user_id: number;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLog {
  id: number;
  actor_user_id: number | null;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface SavedAddress {
  id: number;
  user_id: number;
  label: string;
  address_line_1: string;
  address_line_2: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  is_default: boolean;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
