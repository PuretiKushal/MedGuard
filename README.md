# MedGuard

Medicine expiry and inventory management for hospitals and pharmacies, with a patient-facing medicine availability search for Visakhapatnam.

**Live app:** https://med-guard-platform.vercel.app

## What it does

### For hospitals and pharmacies
- Manage medicine batches, quantities, expiry dates and disposal status.
- Scan distributor invoices with Puter.js AI to extract medicine names, quantities, batch numbers and dates; review and edit the extracted rows before confirming inventory changes.
- Process incoming invoices to add stock and outgoing invoices to deduct stock from batches, prioritising medicines with earlier expiry dates. Manual stock deduction is also available from the inventory page.
- Track medicines nearing expiry and receive scheduled email/WhatsApp alerts when the corresponding integrations are configured.
- Generate PDF compliance reports.
- View inventory insights, including rule-based stockout estimates, supplier shelf-life summaries and possible cross-facility redistribution opportunities.
- Register facilities and submit proof documents for manual verification.

### For patients
- Scan typed/printed prescription images (JPG/PNG) with Puter AI to extract medicine names, then search availability at nearby verified facilities.
- View distance, available quantity, price (when provided), expiry status and directions.
- Filter results to government facilities and view generic alternatives when available.

## Tech stack

- **Frontend:** React, Vite, Tailwind CSS, Axios, Leaflet / React Leaflet
- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** PostgreSQL (Supabase)
- **AI:** Anthropic API for facility screening, medicine-name normalization and alert summaries; Puter AI is used by the browser-based invoice workflow
- **Deployment:** Vercel (frontend), Render (backend)

## Run locally

### 1. Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in `backend/` with the required configuration:

```env
DATABASE_URL=postgresql://...
SECRET_KEY=replace-with-a-random-secret-at-least-32-characters-long
ADMIN_SECRET_KEY=replace-with-a-different-random-secret-at-least-32-characters-long
ANTHROPIC_API_KEY=your-anthropic-api-key
```

Optional integrations:

```env
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_FROM=
SENDGRID_API_KEY=
SENDGRID_SENDER_EMAIL=
```

Start the API:

```bash
uvicorn main:app --reload
```

The API runs at `http://localhost:8000`; interactive API documentation is available at `http://localhost:8000/docs`.

### 2. Frontend

In a separate terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env` (or copy `.env.example`) and set the backend URL:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

## Notes

- Invoice and prescription image extraction use Puter.js AI in the browser. Invoice details must be checked and corrected before confirming inventory changes; prescription medicine names must be checked against the original prescription.
- Prescription scanning is AI-assisted and may misread medicine names; users must verify every detected name against the original prescription and consult a qualified professional before acting on it. Scanning does not recommend doses or substitute medicines.
- Restock notifications are not currently available.
- Stockout estimates are simple rule-based estimates, not demand forecasting.
- Facility proof documents are currently saved on the backend service's local filesystem; use persistent storage when deploying this workflow to an environment with ephemeral filesystems.
- Never put private API keys or server secrets in frontend environment variables: `VITE_*` values are exposed in browser builds.
