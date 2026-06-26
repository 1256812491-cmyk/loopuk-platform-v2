# Copy this file to production-config.ps1, fill in the secrets, then run it before server.py.
# Never commit the filled-in production-config.ps1 file.

# Public website URL used inside reminder emails.
$env:LOOPUK_PUBLIC_BASE_URL = "https://your-loopuk-domain.example"

# Real email through Resend SMTP.
$env:LOOPUK_MAIL_PROVIDER = "smtp"
$env:LOOPUK_MAIL_FROM = "LoopUK <notifications@your-domain.example>"
$env:LOOPUK_SMTP_HOST = "smtp.resend.com"
$env:LOOPUK_SMTP_PORT = "465"
$env:LOOPUK_SMTP_USERNAME = "resend"
$env:LOOPUK_SMTP_PASSWORD = "re_replace_with_your_resend_api_key"
$env:LOOPUK_SMTP_USE_SSL = "true"

# The default is 7200 seconds (two hours).
$env:LOOPUK_REMINDER_INTERVAL_SECONDS = "7200"

# Cloudflare R2 image storage.
$env:LOOPUK_STORAGE_PROVIDER = "r2"
$env:LOOPUK_R2_BUCKET = "loopuk-images"
$env:LOOPUK_R2_ENDPOINT = "https://YOUR_ACCOUNT_ID.r2.cloudflarestorage.com"
$env:LOOPUK_R2_ACCESS_KEY_ID = "replace_with_r2_access_key_id"
$env:LOOPUK_R2_SECRET_ACCESS_KEY = "replace_with_r2_secret_access_key"
$env:LOOPUK_R2_PUBLIC_URL = "https://images.your-domain.example"

python server.py
