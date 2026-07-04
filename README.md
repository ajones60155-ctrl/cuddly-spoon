# Digital Marketplace + PayPal Revenue Stack

This project is now a full digital product marketplace with:

- Product catalog and per-product pricing
- PayPal checkout links routed to `ajones60155@gmail.com`
- PayPal IPN verification endpoint (server)
- Paid order ledger
- Automatic delivery emails (SMTP)
- Owner sales dashboard API + frontend panel
- Affiliate click tracking with referral attribution
- Reseller commission tracking for referral-tagged sales
- CSV exports for orders, leads, and affiliate performance
- Manual sequence email sender endpoint (welcome, recovery, ascension)

## Quick Start

1. Install dependencies:

```bash
npm install
```

2. Create your environment file:

```bash
cp .env.example .env
```

3. Update `.env` values:

- `PAYPAL_MODE=sandbox` for testing, `live` for production
- `PAYPAL_BUSINESS_EMAIL=ajones60155@gmail.com`
- `ADMIN_TOKEN` to a strong private token
- `ADMIN_OWNER_NAME` and `VITE_ADMIN_OWNER_USERNAME` set to your admin display name
- `OWNER_RESELL_COMMISSION_RATE` to your desired commission percentage on reseller-tagged sales (default `20`)
- SMTP values for delivery emails (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`)
- Optional tracking IDs: `VITE_GA_MEASUREMENT_ID` and `VITE_META_PIXEL_ID`

4. Start web + API together:

```bash
npm start
```

Frontend runs on `http://localhost:3000` and API runs on `http://localhost:8787`.

## Important PayPal Setup

To receive confirmed payments in your backend:

1. In PayPal, ensure IPN is enabled for your account.
2. Use a public HTTPS URL for IPN in production (not localhost).
3. Point notifications to:

```text
https://your-domain.com/api/paypal/ipn
```

In local development, use a tunnel service and set:

- `VITE_API_BASE_URL` to the public tunnel URL
- PayPal IPN destination to the same public URL

## Admin Dashboard API

Protected endpoints (token required via `?token=` or `x-admin-token`):

- `GET /api/admin/auth/check`
- `GET /api/admin/metrics`
- `GET /api/admin/orders`
- `GET /api/admin/funnel`
- `GET /api/admin/leads`
- `GET /api/admin/affiliate-clicks`
- `GET /api/admin/reseller-commissions`

Example:

```bash
curl "http://localhost:8787/api/admin/metrics?token=change-me-now"
```

## Accept Payments From Other Platforms Automatically

Use the platform payment API to generate secure PayPal checkout links for external platforms.

Endpoint:

- `POST /api/payments/platform-link`
- Header: `x-platform-key: YOUR_PLATFORM_API_KEY`

Request body:

```json
{
	"platform": "shopify",
	"itemName": "Starter Digital Bundle",
	"itemNumber": "starter-bundle-001",
	"amount": 29,
	"currency": "USD",
	"notifyUrl": "https://your-domain.com/api/paypal/ipn",
	"returnUrl": "https://your-store.com/success",
	"cancelUrl": "https://your-store.com/cancel"
}
```

Example call:

```bash
curl -X POST "http://localhost:8787/api/payments/platform-link" \
	-H "Content-Type: application/json" \
	-H "x-platform-key: change-platform-key" \
	-d '{
		"platform": "linktree",
		"itemName": "Creator Bundle",
		"itemNumber": "creator-bundle-01",
		"amount": 19,
		"currency": "USD",
		"notifyUrl": "https://your-domain.com/api/paypal/ipn"
	}'
```

Use the returned `paypalUrl` on any platform button/link. Payments then flow into your PayPal account and IPN confirmations are tracked by your backend.

Optional request field for reseller attribution:

```json
{
	"refCode": "RESELLER01"
}
```

When `refCode` is included, backend stores the reseller tag on paid orders and calculates owner commission using `OWNER_RESELL_COMMISSION_RATE`.

## Affiliate Click Tracking

Track referral link visits:

- `POST /api/affiliate/click`

Body:

```json
{
	"code": "PARTNER01",
	"page": "/",
	"source": "instagram"
}
```

Referral sales are automatically attributed when checkout URLs include `?ref=CODE`.

## Reseller Commission Model

- Your commission is calculated only for sales that include a reseller reference code (`ref=CODE` in checkout custom payload).
- Commission per order uses:

$$
	ext{ownerCommission} = \text{orderAmount} \times \frac{\text{OWNER\_RESELL\_COMMISSION\_RATE}}{100}
$$

- View totals and per-reseller commission due via:

```bash
curl "http://localhost:8787/api/admin/reseller-commissions?token=change-me-now"
```

Important: To enforce commission reliably, reseller transactions must use your tracked checkout links so the referral code is included.

## Email Sequence Sender

Send sequence emails from backend SMTP:

- `POST /api/email/sequence/send?token=YOUR_ADMIN_TOKEN`

Body:

```json
{
	"toEmail": "buyer@example.com",
	"sequenceId": "welcome-sequence",
	"firstName": "Alex"
}
```

Supported `sequenceId` values:

- `welcome-sequence`
- `cart-recovery`
- `buyer-ascension`

## Deploy On Render

This repo includes [render.yaml](render.yaml) for a one-service deploy:

1. Push this repo to GitHub.
2. In Render, create a new Blueprint and select this repo.
3. Confirm environment variables:
	1. `PAYPAL_MODE` (`sandbox` first, then `live`)
	2. `PAYPAL_BUSINESS_EMAIL` (`ajones60155@gmail.com`)
	3. `ADMIN_TOKEN` (strong secret)
	4. SMTP credentials (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`)
4. Deploy and verify `https://your-render-domain/api/health`.
5. Set PayPal IPN notify URL to:

```text
https://your-render-domain/api/paypal/ipn
```

## Deploy On Railway

This repo includes [railway.json](railway.json).

1. Create a Railway project from this repo.
2. Add required environment variables from [.env.example](.env.example).
3. Deploy and verify `https://your-railway-domain/api/health`.
4. Set PayPal IPN notify URL to:

```text
https://your-railway-domain/api/paypal/ipn
```

## Production Notes

- API and frontend are served by the same Express process in production.
- Frontend falls back to same-origin API calls automatically when hosted outside localhost.
- Mutable API data is stored in `DATA_DIR` (defaults to `server/runtime-data`) and initialized from `server/data` seed files on first boot.
- Keep `ADMIN_TOKEN` private.
- Keep `PLATFORM_API_KEY` private.
- Replace placeholder download URLs in [server/catalog.js](server/catalog.js).

## Testing and Build

```bash
npm test -- --run
npm run build
```

## Security Notes

- Keep `ADMIN_TOKEN` secret.
- Use PayPal sandbox before going live.
- Use app passwords for Gmail SMTP.
- Replace placeholder download URLs in `server/catalog.js` with your real files.
