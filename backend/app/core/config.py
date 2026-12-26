from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "Crosslore API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./crosslore.db"
    jwt_secret: str = "change-this-development-secret-before-deploying"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 43200
    frontend_url: str = "http://localhost:3000"
    # Public address of this API. Used in email headers that mail apps call directly (one-click unsubscribe).
    backend_url: str = "https://professional-network-mvp.onrender.com"
    gemini_api_key: str = ""
    # Comma-separated account emails allowed to review verification requests.
    verification_admin_emails: str = ""
    # Comma-separated account emails allowed to review course provider and listing applications.
    learning_admin_emails: str = ""
    rate_limit_enabled: bool = True
    # Google sign-in. Leave empty to hide the "Continue with Google" button.
    google_client_id: str = ""
    # Optional SMTP settings for verification and password-reset emails.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "Crosslore <no-reply@crosslore.app>"
    # Shared secret that lets an external scheduler call POST /engage/digest/run. Empty disables it.
    digest_secret: str = ""
    # Lets the founder read investor enquiries via GET /public/investor-interest (header X-Admin-Secret). Empty disables it.
    admin_secret: str = ""
    # Comma-separated account emails allowed to use the /admin moderation and metrics tools.
    admin_emails: str = ""
    # Web push (installed-app notifications). Generate with: python scripts/generate_vapid.py. Empty disables push.
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:agarwalvaibhav2801@gmail.com"
    # Razorpay payments. Empty key id/secret disables checkout (the site then shows the waitlist instead).
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    # Shown on receipts. Set the GSTIN only if the business is GST-registered (then receipts say amounts include applicable tax).
    business_name: str = "Crosslore"
    business_address: str = ""
    business_gstin: str = ""
    # Share of each paid mentor session that Crosslore keeps, in whole percent. 0 means mentors get everything they charge.
    mentor_fee_percent: int = 0
    redis_url: str = ""
    sentry_dsn: str = ""
    # Optional S3-compatible object storage (AWS S3, Cloudflare R2, or MinIO).
    object_storage_endpoint: str = ""
    object_storage_bucket: str = ""
    object_storage_region: str = "auto"
    object_storage_access_key: str = ""
    object_storage_secret_key: str = ""
    object_storage_public_base_url: str = ""
    jitsi_domain: str = "meet.jit.si"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
