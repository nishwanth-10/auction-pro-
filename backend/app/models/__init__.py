import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    USER = "USER"
    ADMIN = "ADMIN"
    STAFF = "STAFF"


class AuctionStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    LIVE = "LIVE"
    ENDED = "ENDED"
    CANCELLED = "CANCELLED"
    SETTLEMENT_PENDING = "SETTLEMENT_PENDING"
    SOLD = "SOLD"
    UNSOLD = "UNSOLD"


class FulfillmentType(str, enum.Enum):
    SHIPPING = "SHIPPING"
    PICKUP = "PICKUP"


class OrderStatus(str, enum.Enum):
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAID = "PAID"
    PROCESSING = "PROCESSING"
    READY_FOR_PICKUP = "READY_FOR_PICKUP"
    READY_TO_SHIP = "READY_TO_SHIP"
    SHIPPED = "SHIPPED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"


class PickupAppointmentStatus(str, enum.Enum):
    NOT_SCHEDULED = "NOT_SCHEDULED"
    SCHEDULED = "SCHEDULED"
    READY = "READY"
    COMPLETED = "COMPLETED"
    MISSED = "MISSED"
    CANCELLED = "CANCELLED"


class PaymentStatus(str, enum.Enum):
    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    firebase_uid: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True, index=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    bids = relationship("Bid", back_populates="user", lazy="selectin")
    orders = relationship("Order", back_populates="user", lazy="selectin")
    notifications = relationship("Notification", back_populates="user", lazy="selectin")
    watchlists = relationship("Watchlist", back_populates="user", lazy="selectin")
    shipping_addresses = relationship("ShippingAddress", back_populates="user", lazy="selectin")
    saved_addresses = relationship("SavedAddress", back_populates="user", lazy="selectin")

    def __repr__(self) -> str:
        return f"<User {self.id}: {self.email}>"


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    products = relationship("Product", back_populates="category", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Category {self.id}: {self.name}>"


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    condition: Mapped[str] = mapped_column(String(50), nullable=False, default="Used")
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    sku: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True)
    retail_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="Price in cents")

    category = relationship("Category", back_populates="products", lazy="selectin")
    images = relationship(
        "ProductImage", back_populates="product", lazy="selectin", order_by="ProductImage.sort_order"
    )
    auctions = relationship("Auction", back_populates="product", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Product {self.id}: {self.title}>"


class ProductImage(Base, TimestampMixin):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    product = relationship("Product", back_populates="images")

    __table_args__ = (
        Index("ix_product_images_product_id", "product_id"),
    )

    def __repr__(self) -> str:
        return f"<ProductImage {self.id} for Product {self.product_id}>"


class Auction(Base, TimestampMixin):
    __tablename__ = "auctions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    starting_price: Mapped[int] = mapped_column(Integer, nullable=False, comment="Price in cents")
    current_price: Mapped[int] = mapped_column(Integer, nullable=False, comment="Price in cents")
    bid_increment: Mapped[int] = mapped_column(Integer, nullable=False, comment="Increment in cents")
    reserve_price: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Reserve price in cents"
    )
    status: Mapped[AuctionStatus] = mapped_column(
        Enum(AuctionStatus), default=AuctionStatus.DRAFT, nullable=False, index=True
    )
    winner_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    product = relationship("Product", back_populates="auctions", lazy="selectin")
    winner = relationship("User", lazy="selectin")
    bids = relationship("Bid", back_populates="auction", lazy="selectin", order_by="Bid.created_at.desc()")
    order = relationship("Order", back_populates="auction", uselist=False, lazy="selectin")

    __table_args__ = (
        Index("ix_auctions_status_end_time", "status", "end_time"),
        Index("ix_auctions_start_time", "start_time"),
    )

    def __repr__(self) -> str:
        return f"<Auction {self.id}: {self.status} ({self.start_time} - {self.end_time})>"


class Bid(Base, TimestampMixin):
    __tablename__ = "bids"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    auction_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("auctions.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False, comment="Bid amount in cents")

    auction = relationship("Auction", back_populates="bids")
    user = relationship("User", back_populates="bids")

    __table_args__ = (
        Index("ix_bids_auction_id_amount", "auction_id", "amount"),
        Index("ix_bids_user_id", "user_id"),
    )

    def __repr__(self) -> str:
        return f"<Bid {self.id}: {self.amount}c on Auction {self.auction_id}>"


class Order(Base, TimestampMixin):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    auction_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("auctions.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    fulfillment_type: Mapped[Optional[FulfillmentType]] = mapped_column(
        Enum(FulfillmentType), nullable=True
    )
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.PAYMENT_PENDING, nullable=False, index=True
    )
    subtotal: Mapped[int] = mapped_column(Integer, nullable=False, comment="Price in cents")
    shipping_fee: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Price in cents")
    tax: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Price in cents")
    total: Mapped[int] = mapped_column(Integer, nullable=False, comment="Price in cents")
    carrier: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tracking_number: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    user = relationship("User", back_populates="orders")
    auction = relationship("Auction", back_populates="order")
    payments = relationship("Payment", back_populates="order", lazy="selectin")
    shipping_address = relationship("ShippingAddress", back_populates="order", uselist=False, lazy="selectin")
    pickup_appointment = relationship("PickupAppointment", back_populates="order", uselist=False, lazy="selectin")

    def __repr__(self) -> str:
        return f"<Order {self.id}: {self.status}>"


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_payment_id: Mapped[str] = mapped_column(String(500), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False, comment="Price in cents")
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False
    )

    order = relationship("Order", back_populates="payments")

    __table_args__ = (
        Index("ix_payments_provider_id", "provider", "provider_payment_id"),
    )

    def __repr__(self) -> str:
        return f"<Payment {self.id}: {self.status}>"


class SavedAddress(Base, TimestampMixin):
    __tablename__ = "saved_addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(100), nullable=False, default="Home")
    address_line_1: Mapped[str] = mapped_column(String(255), nullable=False)
    address_line_2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(100), default="US", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User")

    def __repr__(self) -> str:
        return f"<SavedAddress {self.id}: {self.label} ({self.city})>"


class ShippingAddress(Base):
    __tablename__ = "shipping_addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    address_line_1: Mapped[str] = mapped_column(String(255), nullable=False)
    address_line_2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(100), default="US", nullable=False)

    user = relationship("User", back_populates="shipping_addresses")
    order = relationship("Order", back_populates="shipping_address")

    def __repr__(self) -> str:
        return f"<ShippingAddress {self.id}: {self.city}, {self.state}>"


class PickupLocation(Base, TimestampMixin):
    __tablename__ = "pickup_locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    appointments = relationship("PickupAppointment", back_populates="pickup_location", lazy="selectin")

    def __repr__(self) -> str:
        return f"<PickupLocation {self.id}: {self.name}, {self.city}>"


class PickupAppointment(Base, TimestampMixin):
    __tablename__ = "pickup_appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    pickup_location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pickup_locations.id", ondelete="RESTRICT"), nullable=False
    )
    appointment_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[PickupAppointmentStatus] = mapped_column(
        Enum(PickupAppointmentStatus), default=PickupAppointmentStatus.SCHEDULED, nullable=False
    )

    order = relationship("Order", back_populates="pickup_appointment")
    pickup_location = relationship("PickupLocation", back_populates="appointments")

    def __repr__(self) -> str:
        return f"<PickupAppointment {self.id}: {self.status}>"


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    user = relationship("User", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification {self.id}: {self.type}>"


class Watchlist(Base, TimestampMixin):
    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    auction_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("auctions.id", ondelete="CASCADE"), nullable=False
    )

    user = relationship("User", back_populates="watchlists")
    auction = relationship("Auction")

    __table_args__ = (
        UniqueConstraint("user_id", "auction_id", name="uq_watchlist_user_auction"),
        Index("ix_watchlists_user_id", "user_id"),
    )

    def __repr__(self) -> str:
        return f"<Watchlist {self.id}: User {self.user_id} -> Auction {self.auction_id}>"


class RefreshToken(Base, TimestampMixin):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user = relationship("User")

    __table_args__ = (
        Index("ix_refresh_tokens_token_hash", "token_hash"),
        Index("ix_refresh_tokens_user_id", "user_id"),
    )

    def __repr__(self) -> str:
        return f"<RefreshToken {self.id}: User {self.user_id} {'revoked' if self.is_revoked else 'active'}>"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    details: Mapped[Optional[dict]] = mapped_column("metadata_", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        Index("ix_audit_logs_entity", "entity_type", "entity_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.id}: {self.action} on {self.entity_type}#{self.entity_id}>"
