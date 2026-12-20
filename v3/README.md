# Portfolio V3 — private preview only

This branch contains a standalone preview based on the actual production archive. The original website.zip is untouched. Do not merge or change production settings.

Run `python test_preview.py` for isolated API tests. To start, set two distinct strong environment variables PREVIEW_PASSWORD and ADMIN_PASSWORD (minimum 16 characters) and run `python server.py`. Preview user: preview. Admin user: admin at /admin.html. Use a separate browser profile for each. No passwords are committed. Local default bind is 127.0.0.1; hosted preview set HOST=0.0.0.0, HTTPS_ONLY=1, and use TLS termination. Health endpoint /healthz exposes no data. All other pages require Basic authentication; noindex and no-store headers are applied.

Chat uses polling and SQLite test storage. Enquiries and bookings are saved to admin inbox. SMTP notification is optional (SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER, SMTP_PASSWORD, OWNER_EMAIL); external calendar is not integrated. Availability is demonstration UTC weekday slots, not verified owner availability. Do not use real customer data. Analytics remain isolated and not retained. Free hosting local disk can be lost on restart; persistent database, stronger production authentication/session controls, abuse controls, retention policy, owner calendar availability and mail configuration are prerequisites for production.

Tests: five API integration cases pass locally (authentication, chat and reply isolation, CSRF header, enquiry validation, duplicate booking, privacy headers). JS syntax checks passed. Chromium executable missing, visual/browser test pending. No real client testimonials or project metrics invented.
