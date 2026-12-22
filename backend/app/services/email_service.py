
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

import aiosmtplib

from app.core.config import settings


async def send_verification_email(
    to_email: str,
    full_name: str,
    verification_url: str,
) -> None:
    """Send an account verification email using the configured SMTP server."""

    message = EmailMessage()

    message["Subject"] = "Verify your PlacementPilot account"
    message["From"] = formataddr(
        (settings.SMTP_FROM_NAME, settings.SMTP_FROM_EMAIL)
    )
    message["To"] = to_email

    safe_name = escape(full_name)
    safe_url = escape(verification_url, quote=True)

    message.set_content(
        f"""Hello {full_name},

Thank you for registering with PlacementPilot.

Please verify your email address by opening this link:

{verification_url}

This verification link expires in
{settings.EMAIL_VERIFICATION_EXPIRE_HOURS} hours.

If you did not create this account, you can ignore this email.

Regards,
PlacementPilot Team
"""
    )

    message.add_alternative(
        f"""
        <html>
            <body>
                <h2>Welcome to PlacementPilot!</h2>
                <p>Hello {safe_name},</p>
                <p>Thank you for registering.</p>
                <p>Please click the button below to verify your email:</p>
                <p>
                    <a href="{safe_url}"
                       style="background-color:#2563eb;color:white;
                       padding:12px 20px;text-decoration:none;
                       border-radius:6px;display:inline-block;">
                        Verify Email
                    </a>
                </p>
                <p>
                    This link expires in
                    {settings.EMAIL_VERIFICATION_EXPIRE_HOURS} hours.
                </p>
                <p>If you did not create this account, ignore this email.</p>
                <p>Regards,<br>PlacementPilot Team</p>
            </body>
        </html>
        """,
        subtype="html",
    )

    await aiosmtplib.send(
        message,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        start_tls=True,
        username=settings.SMTP_USERNAME,
        password=settings.SMTP_PASSWORD,
    )


async def send_password_reset_email(
    to_email: str,
    full_name: str,
    reset_url: str,
) -> None:
    """Send a password reset email using the configured SMTP server."""

    message = EmailMessage()

    message["Subject"] = "Reset your PlacementPilot password"
    message["From"] = formataddr(
        (settings.SMTP_FROM_NAME, settings.SMTP_FROM_EMAIL)
    )
    message["To"] = to_email

    safe_name = escape(full_name)
    safe_url = escape(reset_url, quote=True)

    message.set_content(
        f"""Hello {full_name},

We received a request to reset your PlacementPilot password.

Open the following link to reset your password:

{reset_url}

This link expires in
{settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes.

If you did not request a password reset, you can ignore this email.

Regards,
PlacementPilot Team
"""
    )

    message.add_alternative(
        f"""
        <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>Hello {safe_name},</p>
                <p>
                    We received a request to reset your
                    PlacementPilot password.
                </p>
                <p>
                    <a href="{safe_url}"
                       style="background-color:#2563eb;color:white;
                       padding:12px 20px;text-decoration:none;
                       border-radius:6px;display:inline-block;">
                        Reset Password
                    </a>
                </p>
                <p>
                    This link expires in
                    {settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes.
                </p>
                <p>
                    If you did not request this, you can ignore this email.
                </p>
                <p>Regards,<br>PlacementPilot Team</p>
            </body>
        </html>
        """,
        subtype="html",
    )

    await aiosmtplib.send(
        message,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        start_tls=True,
        username=settings.SMTP_USERNAME,
        password=settings.SMTP_PASSWORD,
    )
