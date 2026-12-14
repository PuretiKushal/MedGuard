# MedGuard – Medicine Inventory & Availability Platform

**Simplifying medicine inventory management and helping patients find medicines across healthcare facilities.**

<p align="center">
  <a href="https://med-guard-platform.vercel.app/">
    <img src="https://img.shields.io/badge/Live%20Demo-Visit%20MedGuard-2ea44f?style=for-the-badge" alt="Live Demo"/>
  </a>
</p>

## About the Project

MedGuard is a web-based platform that brings medicine inventory management and patient-facing medicine discovery together.

Healthcare facilities can manage medicine stock, monitor batch expiry dates, process invoices, and review inventory risks. Patients can search for medicines across verified facilities in Visakhapatnam or scan a prescription image to extract medicine names and search for them.

The platform aims to make inventory tracking more organized for facilities while making medicine availability information easier for patients to access.

## Key Features

### 1. Medicine Inventory Management
- Maintain medicine records with batch numbers, quantities, supplier details, manufacturing dates, and expiry dates.
- Track medicine stock and monitor expiry status.
- View inventory statistics and medicine-level details.

### 2. Invoice Processing
- Upload invoice images and use AI-assisted extraction to identify medicine details.
- Review and edit extracted invoice entries before confirmation.
- Process incoming invoices to add stock and outgoing invoices to deduct stock.
- Prioritize earlier-expiring batches during outgoing stock deductions.

### 3. Expiry & Inventory Monitoring
- Categorize medicines by expiry status: safe, warning, critical, and expired.
- View expiry alerts and inventory reports.
- Review stockout estimates, supplier shelf-life summaries, and potential cross-facility redistribution opportunities.

### 4. Patient Medicine Search
- Search medicine availability across verified facilities in Visakhapatnam.
- View listed quantity, price (when available), facility details, expiry information, and distance.
- Filter results to government facilities and explore generic alternatives when available.
- Open directions to a facility.

### 5. Prescription Scanning
- Upload JPG/PNG prescription images.
- Use browser-based AI to extract medicine names.
- Review detected names and search for medicines individually.

Prescription scanning extracts medicine names only. It does not interpret dosage instructions or recommend treatment. Always verify extracted names against the original prescription.

### 6. Facility Verification & Reports
- Register healthcare facilities and submit proof documents for verification.
- Generate PDF compliance reports.
- Review inventory and expiry-related information through the facility dashboard.

## How It Works

1. Facilities maintain their medicine inventory and batch details on MedGuard.
2. Invoice images can be processed to extract medicine information for review.
3. Inventory records are updated after invoice confirmation.
4. Expiry monitoring helps facilities identify medicines that need attention.
5. Patients search the recorded inventory by medicine name or scan a prescription to identify medicines.
6. Patients can review matching facility listings and get directions.

## Tech Stack

| Category | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Axios |
| Maps & Location | Leaflet, React Leaflet, OpenStreetMap, browser geolocation |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL, Supabase |
| AI | Puter.js AI for browser-based invoice and prescription extraction; Anthropic API for selected backend-assisted tasks |
| Notifications | APScheduler, SendGrid, Twilio integrations |
| Deployment | Vercel (frontend), Render (backend) |

## Important Notes

- Patient-facing availability and quantities are based on inventory recorded in MedGuard; they are not a live feed from external pharmacy billing systems. Confirm availability with the facility before travelling.
- AI extraction may misread unclear images or handwriting. Review extracted invoice details before confirming stock changes and verify prescription medicine names against the original image.
- Stockout estimates are rule-based estimates, not predictive demand forecasts.
- Restock notifications are currently disabled.

## Project

**Live Application:** https://med-guard-platform.vercel.app/  
**Backend API:** https://medguard-backend-43jo.onrender.com  
**API Documentation:** https://medguard-backend-43jo.onrender.com/docs  
**GitHub Repository:** https://github.com/PuretiKushal/MedGuard
