# MedGuard

Medicine inventory and expiry management for hospitals and pharmacies, with a patient-facing medicine availability search for Visakhapatnam.

**Live application:** https://med-guard-platform.vercel.app  
**Backend API:** https://medguard-backend-43jo.onrender.com  
**API documentation:** https://medguard-backend-43jo.onrender.com/docs

## Overview

MedGuard brings facility inventory management and patient medicine discovery into one platform. Facilities can track medicine batches and expiry dates, process invoices, and monitor stock risks. Patients can search the inventory recorded by verified facilities or extract medicine names from a prescription image before searching.

> Availability and quantities shown to patients come from the inventory recorded in MedGuard. They are not a live feed from external pharmacy billing systems, so users should confirm availability with the facility before travelling.

## Features

### Facility dashboard

- Maintain medicine inventory with batch numbers, quantities, supplier details, manufacturing dates and expiry dates.
- Track expiry status using configurable categories: safe, warning, critical and expired.
- Upload invoice images and use browser-based AI extraction to identify medicine details.
- Review and edit extracted invoice rows before confirming them.
- Process incoming invoices to add stock and outgoing invoices to deduct stock, with outgoing deductions prioritising earlier-expiring batches.
- View expiry alerts, inventory statistics and PDF compliance reports.
- Review stockout estimates, supplier shelf-life summaries and potential cross-facility redistribution opportunities.
- Register facilities and submit proof documents for verification.

### Patient medicine search

- Search medicine availability across verified facilities in Visakhapatnam.
- Use browser-based AI to extract medicine names from JPG/PNG prescription images.
- Review the detected medicine names and search for each medicine.
- View listed quantity, price (when available), expiry information, facility details and distance.
- Filter results to government facilities and view generic alternatives when available.
- Open directions to a facility.

Prescription scanning identifies medicine names only. It does not interpret dosage instructions, recommend treatment or replace advice from a qualified healthcare professional. Always verify extracted names against the original prescription.

## Technology

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Axios |
| Maps and location | Leaflet, React Leaflet, browser geolocation |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL on Supabase |
| AI | Puter.js AI for browser-based invoice and prescription extraction; Anthropic API for selected backend-assisted tasks |
| Notifications | APScheduler, SendGrid and Twilio integrations |
| Deployment | Vercel (frontend), Render (backend) |

## Local setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- A PostgreSQL database
- API credentials for the optional AI and notification integrations you intend to use

### 1. Clone the repository

```bash
git clone https://github.com/PuretiKushal/MedGuard.git
cd MedGuard
```

### 2. Configure and run the backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment.

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file inside `backend/`:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE
SECRET_KEY=replace-with-a-long-random-secret
ADMIN_SECRET_KEY=replace-with-a-separate-random-secret
ANTHROPIC_API_KEY=your-anthropic-api-key
```

Optional notification configuration:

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

The backend runs at `http://localhost:8000`. Interactive API documentation is available at `http://localhost:8000/docs`.

### 3. Configure and run the frontend

Open a second terminal:

```bash
cd frontend
npm install
```

Create `.env` inside `frontend/`:

```env
VITE_API_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Vite will print the local frontend URL in the terminal (usually `http://localhost:5173`).

## Scheduled alerts

The backend schedules a daily expiry check at 08:00. It updates expiry statuses and can send email and WhatsApp alerts when the corresponding SendGrid/Twilio credentials and facility contact details are configured. Restock notifications are currently disabled.

## Important notes and limitations

- AI extraction can misread unclear images or handwriting. Review all extracted invoice fields before confirming stock changes, and verify prescription medicine names against the original image.
- Patient search uses MedGuard's recorded facility inventory. Stock may change after it is entered, so confirm with the facility before relying on a result.
- Restock notifications are disabled until phone-number ownership verification is implemented.
- Stockout estimates are rule-based estimates, not predictive demand forecasting.
- Facility proof documents are currently stored on the backend service's local filesystem. A persistent storage solution is needed for reliable file retention across deployments on ephemeral filesystems.
- Puter.js is loaded in the browser for AI extraction. Anthropic-backed features require `ANTHROPIC_API_KEY`.
- Never place private API keys or server secrets in frontend environment variables. Vite exposes variables prefixed with `VITE_` in the browser build.

## Repository

https://github.com/PuretiKushal/MedGuard
