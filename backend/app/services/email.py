import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from app.core.config import settings


def send_email(to: str, subject: str, html_body: str, text_body: Optional[str] = None) -> None:
    if not settings.SMTP_HOST or not settings.EMAIL_FROM:
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to

    msg.attach(MIMEText(text_body or "", "plain"))
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(settings.EMAIL_FROM, [to], msg.as_string())


BTN_STYLE = (  # noqa: E501
    "background-color:#1a1a2e;color:#fff;padding:14px 32px;"
    "border-radius:8px;text-decoration:none;font-weight:600;display:inline-block;"
)


def render_verify_email_template(verify_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
<div style="text-align:center;margin-bottom:24px;">
<h1 style="color:#1a1a2e;">Verify Your Email</h1>
</div>
<p>Thanks for creating an account. Click the button below to verify your email address.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{verify_url}" style="{BTN_STYLE}">Verify Email</a>
</div>
<p>Or copy this link into your browser:</p>
<p style="word-break:break-all;color:#666;">{verify_url}</p>
<p style="color:#999;font-size:12px;margin-top:32px;">
If you did not create this account, you can safely ignore this email.
</p>
</body>
</html>"""


def render_reset_password_template(reset_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
<div style="text-align:center;margin-bottom:24px;">
<h1 style="color:#1a1a2e;">Reset Your Password</h1>
</div>
<p>We received a request to reset your password. Click the button below to set a new password.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{reset_url}" style="{BTN_STYLE}">Reset Password</a>
</div>
<p>Or copy this link into your browser:</p>
<p style="word-break:break-all;color:#666;">{reset_url}</p>
<p style="color:#999;font-size:12px;margin-top:32px;">
If you did not request a password reset, you can safely ignore this email.
</p>
</body>
</html>"""


def _header(title: str) -> str:
    return f"""<div style="text-align:center;margin-bottom:24px;">
<h1 style="color:#1a1a2e;">{title}</h1>
</div>"""


def _footer() -> str:
    return """<p style="color:#999;font-size:12px;margin-top:32px;">
If you did not request this email, you can safely ignore it.
</p>"""


def render_outbid_template(user_name: str, auction_title: str, new_amount: str, auction_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("You've Been Outbid!")}
<p>Hi {user_name},</p>
<p>Someone placed a higher bid of <strong>{new_amount}</strong> on <strong>{auction_title}</strong>.</p>
<p>If you want to win this item, place a new bid before the auction ends.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{auction_url}" style="{BTN_STYLE}">View Auction</a>
</div>
{_footer()}
</body>
</html>"""


def render_auction_won_template(user_name: str, auction_title: str, amount: str, checkout_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("Congratulations — You Won!")}
<p>Hi {user_name},</p>
<p>You won <strong>{auction_title}</strong> for <strong>{amount}</strong>!</p>
<p>Please complete your purchase by choosing shipping or local pickup.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{checkout_url}" style="{BTN_STYLE}">Checkout Now</a>
</div>
{_footer()}
</body>
</html>"""


def render_auction_lost_template(user_name: str, auction_title: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("Auction Update")}
<p>Hi {user_name},</p>
<p>Unfortunately, you did not win <strong>{auction_title}</strong>.</p>
<p>Don't worry — there are plenty more auctions available. Browse our current listings to find your next item.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{settings.FRONTEND_URL}/auctions" style="{BTN_STYLE}">Browse Auctions</a>
</div>
{_footer()}
</body>
</html>"""


def render_payment_received_template(user_name: str, amount: str, order_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("Payment Confirmed")}
<p>Hi {user_name},</p>
<p>Your payment of <strong>{amount}</strong> has been confirmed.</p>
<p>We'll notify you when your order ships or is ready for pickup.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{order_url}" style="{BTN_STYLE}">View Order</a>
</div>
{_footer()}
</body>
</html>"""


def render_shipping_update_template(user_name: str, order_id: str, status: str, tracking: str, order_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("Shipping Update")}
<p>Hi {user_name},</p>
<p>Your order <strong>#{order_id}</strong> status has been updated to: <strong>{status}</strong></p>
<p>Tracking number: <strong>{tracking}</strong></p>
<div style="text-align:center;margin:32px 0;">
<a href="{order_url}" style="{BTN_STYLE}">Track Order</a>
</div>
{_footer()}
</body>
</html>"""


def render_pickup_ready_template(user_name: str, order_id: str, location_name: str, order_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:sans-serif;padding:24px;max-width:600px;margin:0 auto;">
{_header("Ready for Pickup!")}
<p>Hi {user_name},</p>
<p>Your order <strong>#{order_id}</strong> is ready for pickup at <strong>{location_name}</strong>.</p>
<p>Please bring your order ID and a valid ID to collect your item.</p>
<div style="text-align:center;margin:32px 0;">
<a href="{order_url}" style="{BTN_STYLE}">View Order</a>
</div>
{_footer()}
</body>
</html>"""


from app.core.config import settings
