from datetime import datetime
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class FirebaseLoginRequest(BaseModel):
    id_token: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = Field(None, max_length=500)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class SendVerificationEmailRequest(BaseModel):
    email: EmailStr


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class MessageResponse(BaseModel):
    message: str


class PaginatedParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    is_active: bool = True


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductImageResponse(BaseModel):
    id: int
    product_id: int
    storage_key: str
    url: str
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: str = ""
    condition: str = "Used"
    category_id: Optional[int] = None
    sku: Optional[str] = Field(None, max_length=100)
    retail_price: Optional[int] = None


class ProductUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    condition: Optional[str] = None
    category_id: Optional[int] = None
    sku: Optional[str] = Field(None, max_length=100)
    retail_price: Optional[int] = None


class ProductResponse(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    condition: str
    category_id: Optional[int] = None
    category: Optional[CategoryResponse] = None
    sku: Optional[str] = None
    retail_price: Optional[int] = None
    images: list[ProductImageResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BidResponse(BaseModel):
    id: int
    auction_id: int
    user_id: int
    amount: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AuctionCreate(BaseModel):
    product_id: int
    start_time: datetime
    end_time: datetime
    starting_price: int = Field(..., ge=1)
    bid_increment: int = Field(..., ge=1)
    reserve_price: Optional[int] = Field(None, ge=1)


class AuctionUpdate(BaseModel):
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    starting_price: Optional[int] = Field(None, ge=1)
    bid_increment: Optional[int] = Field(None, ge=1)
    reserve_price: Optional[int] = Field(None, ge=1)
    status: Optional[str] = None


class AuctionResponse(BaseModel):
    id: int
    product_id: int
    product: Optional[ProductResponse] = None
    start_time: datetime
    end_time: datetime
    starting_price: int
    current_price: int
    bid_increment: int
    reserve_price: Optional[int] = None
    status: str
    winner_user_id: Optional[int] = None
    bids: list[BidResponse] = []
    bid_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PlaceBidRequest(BaseModel):
    amount: int = Field(..., ge=1)


class ShippingAddressCreate(BaseModel):
    address_line_1: str = Field(..., min_length=1, max_length=255)
    address_line_2: Optional[str] = Field(None, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    postal_code: str = Field(..., min_length=1, max_length=20)
    country: str = "US"


class ShippingAddressResponse(BaseModel):
    id: int
    user_id: int
    order_id: int
    address_line_1: str
    address_line_2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country: str

    model_config = {"from_attributes": True}


class PickupLocationResponse(BaseModel):
    id: int
    name: str
    address: str
    city: str
    state: str
    postal_code: str
    is_active: bool

    model_config = {"from_attributes": True}


class PickupAppointmentCreate(BaseModel):
    pickup_location_id: int
    appointment_time: datetime


class PickupAppointmentResponse(BaseModel):
    id: int
    order_id: int
    pickup_location_id: int
    pickup_location: Optional[PickupLocationResponse] = None
    appointment_time: datetime
    status: str

    model_config = {"from_attributes": True}


class CheckoutRequest(BaseModel):
    auction_id: int
    fulfillment_type: str = "SHIPPING"
    shipping_address: Optional[ShippingAddressCreate] = None
    pickup_location_id: Optional[int] = None
    appointment_time: Optional[datetime] = None


class OrderResponse(BaseModel):
    id: int
    user_id: int
    auction_id: int
    auction: Optional[AuctionResponse] = None
    fulfillment_type: Optional[str] = None
    status: str
    subtotal: int
    shipping_fee: int
    tax: int
    total: int
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    shipping_address: Optional[ShippingAddressResponse] = None
    pickup_appointment: Optional[PickupAppointmentResponse] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderUpdateRequest(BaseModel):
    status: Optional[str] = None
    shipping_fee: Optional[int] = None
    tax: Optional[int] = None
    carrier: Optional[str] = Field(None, max_length=100)
    tracking_number: Optional[str] = Field(None, max_length=255)


class PickupLocationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    address: str = Field(..., min_length=1, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    postal_code: str = Field(..., min_length=1, max_length=20)


class PickupLocationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    address: Optional[str] = Field(None, min_length=1, max_length=255)
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    state: Optional[str] = Field(None, min_length=1, max_length=100)
    postal_code: Optional[str] = Field(None, min_length=1, max_length=20)
    is_active: Optional[bool] = None


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: str = "USER"
    is_active: bool = True
    is_verified: bool = False


class AdminUserUpdateRequest(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)


class SavedAddressCreate(BaseModel):
    label: str = "Home"
    address_line_1: str = Field(..., min_length=1, max_length=255)
    address_line_2: Optional[str] = Field(None, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    postal_code: str = Field(..., min_length=1, max_length=20)
    country: str = "US"
    is_default: bool = False


class SavedAddressUpdate(BaseModel):
    label: Optional[str] = Field(None, min_length=1, max_length=100)
    address_line_1: Optional[str] = Field(None, min_length=1, max_length=255)
    address_line_2: Optional[str] = Field(None, max_length=255)
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    state: Optional[str] = Field(None, min_length=1, max_length=100)
    postal_code: Optional[str] = Field(None, min_length=1, max_length=20)
    country: Optional[str] = None
    is_default: Optional[bool] = None


class SavedAddressResponse(BaseModel):
    id: int
    user_id: int
    label: str
    address_line_1: str
    address_line_2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    id: int
    actor_user_id: Optional[int] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}
