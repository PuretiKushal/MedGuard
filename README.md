# MedGuard – Medicine Inventory & Availability Platform

**Helping healthcare facilities manage medicine inventory while making recorded medicine availability easier for patients to find.**

<p align="center">
  <a href="https://med-guard-platform.vercel.app/">
    <img src="https://img.shields.io/badge/Live%20Demo-Visit%20MedGuard-2ea44f?style=for-the-badge" alt="Live Demo"/>
  </a>
  <a href="https://medguard-backend-43jo.onrender.com">
    <img src="https://img.shields.io/badge/Backend%20API-View%20API-0078D4?style=for-the-badge" alt="Backend API"/>
  </a>
  <a href="https://medguard-backend-43jo.onrender.com/docs">
    <img src="https://img.shields.io/badge/API%20Docs-Explore%20Docs-6f42c1?style=for-the-badge" alt="API Documentation"/>
  </a>
</p>

## About the Project

MedGuard is a medicine inventory and availability platform that brings facility-side stock management and patient-facing medicine discovery into one application.

Healthcare facilities can maintain medicine and batch records, process invoices, monitor expiry dates, and review inventory reports. Patients can search for listed medicines across facilities in Visakhapatnam or scan a prescription image to extract medicine names and look them up.

The project was developed as part of our college **Community Service Project (CSP) during Summer 2026**. It was designed around two United Nations Sustainable Development Goals:

- **SDG 3 – Good Health and Well-being:** improving access to medicine availability information.
- **SDG 12 – Responsible Consumption and Production:** supporting better stock and expiry management to help reduce avoidable medicine waste.

As part of the community engagement, we demonstrated the project to local pharmacies and gained practical exposure to the problem. The platform was not fully field-tested or adopted as a live pharmacy system; its features and workflows should be understood as a project implementation and demonstration.

## Key Features

### 1. Medicine Inventory Management
- Maintain medicine records with batch numbers, quantities, supplier details, manufacturing dates, and expiry dates.
- Track stock levels and view medicine-level inventory information.
- Monitor expiry status across inventory.

### 2. AI-Assisted Invoice Processing
- Upload invoice images and use AI-assisted extraction to identify medicine details.
- Review and edit extracted entries before confirming them.
- Process incoming invoices to add stock and outgoing invoices to deduct stock.
- Prioritize earlier-expiring batches during outgoing stock deductions.

### 3. Expiry and Inventory Monitoring
- Categorize medicines as safe, warning, critical, or expired.
- View expiry alerts and inventory reports.
- Review stockout estimates, supplier shelf-life summaries, and potential cross-facility redistribution opportunities.

### 4. Patient Medicine Search
- Search recorded medicine availability across listed facilities in Visakhapatnam.
- View available quantities, prices when provided, facility details, expiry information, and distance.
- Filter results to government facilities and explore generic alternatives when available.
- Open directions to a facility.

### 5. Prescription Scanning
- Upload JPG or PNG prescription images.
- Use browser-based AI to extract medicine names.
- Review detected names and search for medicines individually.

Prescription scanning extracts medicine names only. It does not interpret dosage instructions or recommend treatment. Extracted names should always be checked against the original prescription.

### 6. Facility Verification and Reports
- Register healthcare facilities and submit proof documents for verification.
- Generate PDF compliance reports.
- Review inventory and expiry information through the facility dashboard.

## How It Works

1. A facility maintains its medicine inventory and batch details.
2. Invoice images can be processed to extract medicine information for review.
3. Inventory records are updated after invoice confirmation.
4. Expiry monitoring helps identify medicines that need attention.
5. Patients search the recorded inventory by medicine name or scan a prescription to identify medicines.
6. Patients can review matching facility listings and get directions.

## Tech Stack

| Category | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Axios |
| Maps and Location | Leaflet, React Leaflet, OpenStreetMap, browser geolocation |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL, Supabase |
| AI-Assisted Processing | Puter.js AI for browser-based invoice and prescription extraction; Anthropic API for selected backend-assisted tasks |
| Notifications and Scheduling | APScheduler, SendGrid, Twilio integrations |
| Deployment | Vercel (frontend), Render (backend) |

## Development Context

MedGuard was developed as part of a **Community Service Project (CSP) during Summer 2026** at our college.

The project focused on medicine availability and inventory-related challenges, with the aim of exploring how a digital platform could support pharmacies and improve access to recorded medicine information. As part of the project, we demonstrated the platform to local pharmacies.

The implementation was completed as a student project and was not fully tested or adopted in live pharmacy operations.

## Team Members

This project was developed collaboratively by:

| Team Member | GitHub Profile |
|---|---|
| Kushal Pureti | [@PuretiKushal](https://github.com/PuretiKushal) |
| Pravallika Sunkari | [@notpravi25](https://github.com/notpravi25) |
| Sathivada Madhu Kumar | [@saimadhukumar-ui](https://github.com/saimadhukumar-ui) |
| Vinjamuri Lahari | [@vinjamurilahari-creator](https://github.com/vinjamurilahari-creator) |

## Important Notes

- Patient-facing availability and quantities come from inventory recorded in MedGuard. They are not a live feed from external pharmacy billing systems. Patients should confirm availability with the facility before travelling.
- AI extraction can misread unclear images or handwriting. Invoice details must be reviewed before confirming stock changes, and prescription medicine names must be verified against the original image.
- Stockout estimates are rule-based estimates, not predictive demand forecasts.
- Restock notifications are currently disabled.
- The project was demonstrated to local pharmacies but has not undergone complete real-world field testing. It should not be treated as a validated production healthcare or pharmacy system.

---

*MedGuard is a collaborative student project developed as part of a Community Service Project.* 
