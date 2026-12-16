<div align="center">
  <h1>💼 Smart Business & GST Tracker</h1>
  <p>
    <em>A full-stack digital ledger, inventory, billing, and GST compliance assistant for modern Indian SMEs, retailers, and freelancers.</em>
  </p>

  [![Python](https://img.shields.io/badge/Python-3.8+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](#)
  [![Flask](https://img.shields.io/badge/Flask-2.0+-black.svg?style=for-the-badge&logo=flask&logoColor=white)](#)
  [![SQLite](https://img.shields.io/badge/SQLite-Database-003B57.svg?style=for-the-badge&logo=sqlite&logoColor=white)](#)
  [![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-UI-38B2AC.svg?style=for-the-badge&logo=tailwind-css&logoColor=white)](#)
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](#)

  <br><br>
  🚀 **[Live Demo Link](https://smart-business-gst-tracker.vercel.app)**
</div>

<hr>

## 📑 Table of Contents
1. [Project Report: Need, Objectives & Use Cases](#-project-report-need-objectives--use-cases)
2. [Key Features & Module Walkthrough](#-key-features--module-walkthrough)
3. [System Architecture & Tech Stack](#-system-architecture--tech-stack)
4. [Database Schema & Data Models](#-database-schema--data-models)
5. [REST API Reference](#-rest-api-reference)
6. [Detailed Website Presentation (Slide-by-Slide)](#-detailed-website-presentation-slide-by-slide)
7. [Getting Started Locally & Deployment](#-getting-started-locally--deployment)

---

## 📋 Project Report: Need, Objectives & Use Cases

### 1. Executive Summary
**Smart Business & GST Tracker** is a full-stack web application designed to replace scattered paper ledgers (*bahi-khata* / *roz-namcha*), manual calculators, and error-prone spreadsheets for small and medium enterprises (SMEs), kirana stores, wholesalers, and independent freelancers. Built with **Python (Flask)**, **SQLAlchemy / SQLite**, **Tailwind CSS**, **Chart.js**, and **FPDF2**, it brings daily sales, GST tax computation, PDF/email invoicing, customer credit (*udhari*) tracking, inventory stock alerts, expense logging, cashbook balancing, and payment reminders into a single accessible interface with **Light & Dark Mode** support.

### 2. Problem Statement & Real-World Need
Small businesses and self-employed professionals in India face recurring operational and tax compliance challenges:
- ❌ **Complex & Expensive Accounting Suites:** Traditional ERP/accounting software often requires formal accounting training and costly recurring subscriptions.
- ❌ **Missed GST Deadlines & Late Penalties:** Forgetting monthly GSTR-1 (11th) or GSTR-3B (20th) deadlines results in statutory late fees (`₹50/day`) plus `18% p.a.` interest on unpaid tax.
- ❌ **Untracked Customer Credit (*Udhari*):** Recording credit sales on paper notebooks frequently leads to disputed balances, forgotten follow-ups, and working-capital leakage.
- ❌ **Unexpected Stockouts:** Without minimum-threshold monitoring and stock-in/stock-out logs, fast-moving items run out unexpectedly.
- ❌ **Time-Consuming Billing:** Generating GST-compliant invoices with HSN/SAC codes, taxable totals, amount in words, PDFs, and email attachments manually wastes productive hours.
- ❌ **Lack of Real-Time Profitability Visibility:** Business owners often know daily cash in hand but do not see true monthly **Net Profit** (`Sales − Expenses − GST`).

### 3. Project Objectives
1. **Simplify GST Compliance:** Auto-fill HSN codes and GST rates (`0%`, `5%`, `12%`, `18%`, `28%`), monitor upcoming GSTR-3B due dates, check GST registration & Composition Scheme eligibility, and compute late filing penalties.
2. **Centralize Daily Bookkeeping:** Unify Sales, Expenses, Daily Cash Book (`Cash In` / `Cash Out` across Cash, UPI, Card, Cheque), and Profit & Loss reporting.
3. **Eliminate *Udhari* Leakage:** Maintain per-customer ledgers (credit sales vs. payments received), link GSTIN/contact details, and track overdue payment reminders.
4. **Automate Professional Invoicing:** Provide a live A4 Tax Invoice preview with **one-click PDF download**, **clean print layout**, and **direct SMTP / email-app delivery**.
5. **Deliver Modern UX Accessibility:** Support responsive desktop/mobile navigation and persistent **Dark & Light Mode** across every view, plus a **1-click Demo Account** and **Demo Customers** loader for instant evaluation.

### 4. Target Users & Practical Use Cases

| User Persona | Real-World Use Case | Modules Used |
| :--- | :--- | :--- |
| **Retail / Kirana Shop Owner** | Record daily counter sales with auto HSN lookup, track *udhari* owed by neighborhood buyers, log daily Cash/UPI roz-namcha, and watch low-stock alerts. | Dashboard, Add Sale, Customers, Cash Book, Inventory, Reminders |
| **Wholesaler / Distributor** | Issue itemized B2B Tax Invoices with buyer & seller GSTINs, download PDFs or email them to buyers, and track credit settlements. | Invoice Generator, Customers, Inventory, Profit & Loss |
| **Freelancer / Service Provider** | Check whether annual turnover crosses the ₹20L services GST threshold, issue SAC-coded service invoices, and compute monthly net earnings. | GST Eligibility, Invoice Generator, Monthly Summary, Profit & Loss |
| **Small Manufacturer / Trader** | Categorize operational expenses (Rent, Electricity, Salary, Packaging, Stock Purchase), track stock movements, and review 6-month revenue vs. expense trends. | Expenses, Inventory, Profit & Loss, Monthly Summary |

---

## ✨ Key Features & Module Walkthrough

| Module | Route | Capabilities |
| :--- | :--- | :--- |
| **Auth & Demo Access** | `/` | Email/password registration with `werkzeug` password hashing, case-insensitive login, **1-click Demo Account** (`demo@gsttracker.in`), and theme toggle. |
| **Real-Time Dashboard** | `/dashboard` | Monthly sales, GST collected, Net Profit (`Sales − Expenses − GST`), today's cashbook closing balance, total *udhari* outstanding, low/out-of-stock count, overdue/due-today alert banners, GSTR-3B countdown, top debtors, and recent sales. |
| **Add Sale & HSN Search** | `/sales` | Live debounced HSN/SAC autocomplete (`30` seeded common items), instant GST preview, and full **Sales History** table with delete support. |
| **Customer & *Udhari* Manager** | `/customers` | Full customer directory (Name, Phone, Email, Address, GSTIN), **Load Demo Customers** action, per-customer ledger, **Add Credit Sale** & **Record Payment** modals, and automatic balance calculation. |
| **Inventory / Stock Tracker** | `/inventory` | Product catalog with HSN, unit, min threshold, purchase & selling price; color-coded stock status; **Stock In**, **Stock Out** (prevents negative stock), movement **History** log, and low-stock alert banner. |
| **Expense Tracker** | `/expenses` | Categorized expense logging (`Stock Purchase`, `Shop Rent`, `Electricity Bill`, `Transport / Delivery`, `Employee Salary`, `Equipment`, `Packaging`, `Miscellaneous`) with month & category filters. |
| **Daily Cash Book** | `/cashbook` | Digital *roz-namcha* with quick `+ Cash In` / `− Cash Out` modals, payment modes (`Cash`, `UPI`, `Card`, `Cheque`), date filter, and live closing balance. |
| **GST Invoice Generator** | `/invoice` | Live Tax Invoice preview, saved customer auto-fill, multi-item GST breakdown, Indian Rupee **Amount in Words**, **Generate PDF** (`fpdf2`/`pdfkit`), **Print** (`@media print` A4 formatting), and **Send Email** (SMTP with PDF attachment + `mailto:` fallback). |
| **Profit & Loss Statement** | `/profit-loss` | Monthly Income vs. category-wise Expenses breakdown, Gross Profit, GST Payable, Net Profit/Loss banner, 6-month Chart.js comparison, and print view. |
| **Payment Reminders** | `/reminders` | Customer-linked due dates, automatic `overdue` status detection, color-coded urgency (`6+ days`, `1-5 days`, `Overdue`), and **Mark Paid** action. |
| **Monthly Summary & Penalty** | `/summary` | Monthly gross sales, GST collected, transaction count, 6-month revenue & tax Chart.js bar chart, printable report header, and live **Late Fee & Penalty Calculator** (`₹50/day + 18% p.a. interest`). |
| **GST Eligibility Checker** | `/checker` | Evaluates mandatory registration (`> ₹40L` Goods / `> ₹20L` Services), Composition Scheme eligibility (`≤ ₹1.5 Cr`), and required KYC/registration documents. |
| **Light & Dark Mode** | All Pages | Persistent theme toggle (`localStorage: gst_theme`) across sidebar, mobile bar, and login screen; adapts charts and tables while keeping printable invoices crisp white. |

---

## 🏗️ System Architecture & Tech Stack

### Architecture Overview
The project uses a clean, flat Flask architecture designed for easy local setup and serverless/PaaS deployment (**Vercel** and **Render**):

```text
┌───────────────────────────────────────────────────────────────────────────┐
│                         Client Browser (UI Layer)                         │
│   Jinja2 Templates + Tailwind CSS CDN + Phosphor Icons + Chart.js        │
│   Theme Engine (Light/Dark via localStorage) + Fetch API (static/script.js)│
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │ HTTP / JSON
                                    ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                      Flask Application Server (app.py)                    │
│  • UI Page Routes (/dashboard, /sales, /invoice, /customers, ...)        │
│  • REST API Endpoints (/api/*) with input parsing & validation           │
│  • PDF Engine: fpdf2 (_generate_fpdf_invoice) + pdfkit fallback          │
│  • Email Engine: email_helper.py (SMTP TLS/SSL + MIME PDF attachment)    │
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │ SQLAlchemy ORM
                                    ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                      SQLite Database (gst_tracker.db)                     │
│  Local: instance/gst_tracker.db   |   Vercel: /tmp/gst_tracker.db        │
└───────────────────────────────────────────────────────────────────────────┘
```

### Project Directory Structure
```text
📁 Smart-Business-GST-Tracker
├── app.py               # Core Flask app, 12 SQLAlchemy models, UI & REST API routes, PDF generator
├── email_helper.py      # SMTP email delivery module (TLS/SSL) with PDF attachment support
├── requirements.txt     # Python dependencies (Flask, SQLAlchemy, CORS, dotenv, pdfkit, fpdf2, gunicorn)
├── .env.example         # Template for SMTP environment variables
├── vercel.json          # Vercel serverless Python deployment config
├── render.yaml          # Render web service deployment config
├── 📁 static/
│   ├── script.js        # Auth helpers, INR formatting, XSS-safe escaping, date formatting, theme toggle
│   └── style.css        # Toast notifications, CSS tooltips, and comprehensive Dark Mode styles
├── 📁 templates/
│   ├── _tailwind.html   # Tailwind CDN config (darkMode: 'class'), theme pre-loader, shared component styles
│   ├── base.html        # Responsive sidebar, mobile header, dark mode toggle, auth guard
│   ├── index.html       # Login, Registration & 1-click Demo Account screen
│   ├── dashboard.html   # Real-time business & compliance overview
│   ├── sales.html       # Sale entry with HSN autocomplete & Sales History table
│   ├── customers.html   # Customer directory, demo loader, credit sales & payment ledger
│   ├── inventory.html   # Stock items, Stock In/Out modals, movement history & low-stock alerts
│   ├── expenses.html    # Business expense entry, category/month filters & deletion
│   ├── cashbook.html    # Daily Cash In / Cash Out ledger across payment modes
│   ├── invoice.html     # Tax Invoice builder, live A4 preview, PDF download, Print & Email modal
│   ├── profit_loss.html # Monthly P&L statement & 6-month income vs. expense chart
│   ├── reminders.html   # Customer payment due-date tracker
│   ├── summary.html     # Monthly GST summary, 6-month chart & Late Fee Penalty Calculator
│   └── checker.html     # GST registration & Composition Scheme eligibility checker
└── 📁 instance/         # Local SQLite database storage (gitignored)
```

---

## 🗄️ Database Schema & Data Models

Defined in `app.py` via Flask-SQLAlchemy (`12` relational tables):
1. **`User` (`users`)**: Business owner profile (`user_id`, `name`, `email`, hashed `password`, `business_name`, `business_type`, `turnover`, `gst_number`).
2. **`Sale` (`sales`)**: Sales transactions (`product`, `hsn_code`, `amount`, `gst_rate`, `gst_amount`, `total`, `sale_date`).
3. **`Invoice` (`invoices`)** & **`InvoiceItem` (`invoice_items`)**: Saved tax invoices (seller/buyer metadata, GSTINs, subtotal, GST, grand total, HTML snapshot, and line items).
4. **`HsnProduct` (`hsn_products`)**: Pre-seeded HSN/SAC product catalog with GST rates and exemption flags.
5. **`Deadline` (`deadlines`)**: Pre-seeded GST statutory return schedules (`GSTR-1`, `GSTR-3B`, `GSTR-9`, `CMP-08`).
6. **`PenaltyLog` (`penalty_logs`)**: History of late-fee and interest calculations.
7. **`Expense` (`expenses`)**: Categorized business expenses (`category`, `description`, `amount`, `expense_date`).
8. **`Customer` (`customers`)** & **`CustomerTransaction` (`customer_transactions`)**: Customer profiles and `sale` / `payment_received` *udhari* entries.
9. **`StockItem` (`stock_items`)** & **`StockMovement` (`stock_movements`)**: Inventory catalog with min thresholds and `stock_in` / `stock_out` audit logs.
10. **`CashBook` (`cashbook`)**: Daily `cash_in` / `cash_out` records with payment mode (`cash`, `upi`, `card`, `cheque`).
11. **`PaymentReminder` (`payment_reminders`)**: Scheduled payment follow-ups (`pending`, `overdue`, `paid`).

---

## 🔌 REST API Reference

| Category | Endpoints |
| :--- | :--- |
| **Auth** | `POST /api/register`, `POST /api/login` |
| **Dashboard** | `GET /api/dashboard/<user_id>` |
| **Sales & HSN** | `POST /api/add-sale`, `GET /api/sales`, `DELETE /api/sales/<sid>`, `GET /api/hsn-search?q=...` |
| **Invoices** | `POST /api/invoice/save`, `GET /invoice/download/<invoice_id>`, `GET /api/invoice/email-status`, `POST /api/invoice/send-email` |
| **Customers** | `GET /api/customers`, `POST /api/customers/add`, `POST /api/customers/seed-demo`, `GET /api/customers/<cid>`, `DELETE /api/customers/<cid>`, `POST /api/customers/transaction` |
| **Inventory** | `GET /api/inventory`, `POST /api/inventory/add`, `POST /api/inventory/stock-in`, `POST /api/inventory/stock-out`, `GET /api/inventory/<iid>/movements`, `GET /api/inventory/low-stock`, `DELETE /api/inventory/<iid>` |
| **Expenses & P&L** | `GET /api/expenses`, `POST /api/expenses/add`, `DELETE /api/expenses/<eid>`, `GET /api/profit-loss` |
| **Cash Book** | `GET /api/cashbook`, `POST /api/cashbook/add`, `DELETE /api/cashbook/<eid>`, `GET /api/cashbook/summary` |
| **Reminders** | `GET /api/reminders`, `POST /api/reminders/add`, `POST /api/reminders/<rid>/mark-paid`, `DELETE /api/reminders/<rid>` |
| **Compliance Tools** | `GET /api/check-eligibility`, `POST /api/penalty`, `GET /api/deadlines` |

---

## 🎤 Detailed Website Presentation (Slide-by-Slide)

> *Use the structured presentation outline below for project demos, hackathons, viva/academic reviews, or stakeholder walkthroughs.*

### Slide 1 — Title & Vision
- **Project:** Smart Business & GST Tracker
- **Tagline:** *All-in-One Digital Ledger, Inventory, Invoicing & GST Compliance Assistant for SMEs*
- **Vision:** Empower non-accountant shopkeepers, traders, and freelancers to run compliant, data-driven businesses without complex ERP tools.

### Slide 2 — The Problem Today
- **70%+ of micro/small businesses** still rely on manual paper notebooks for *udhari* and daily cash counts.
- **Compliance Anxiety:** Calculating GST rates per HSN code, tracking GSTR-1/GSTR-3B dates, and estimating late penalties (`₹50/day + 18% p.a.`) is confusing and error-prone.
- **Disconnected Tools:** Billing in one app, stock in Excel, customer dues on WhatsApp/paper, and expenses in receipts leaves owners blind to true monthly **Net Profit**.

### Slide 3 — Our Solution
- A unified web application combining **12 integrated modules**:
  1. Instant **Dashboard** with live alerts (Overdue payments, Low stock, GSTR-3B countdown).
  2. **HSN-assisted Sales** & **GST Eligibility Checker**.
  3. **Invoice Generator** with live A4 preview, **PDF Download**, **Print**, and **Email Delivery**.
  4. **Customer *Udhari* Ledger** + **Payment Reminders**.
  5. **Inventory Stock-In/Out** with movement logs.
  6. **Expenses**, **Daily Cash Book**, **Profit & Loss**, and **Monthly Tax Summary**.
  7. Full **Light & Dark Mode** and responsive mobile sidebar.

### Slide 4 — System Architecture & Technical Highlights
- **Backend:** Python Flask + Flask-SQLAlchemy ORM + SQLite (zero-config locally, `/tmp` compatible on Vercel, Gunicorn-ready on Render).
- **Security & Reliability:** Password hashing via `werkzeug.security`, strict server-side numeric/date validation, HTML escaping (`escapeHtml`) against XSS, and timezone-safe date formatting.
- **Pure-Python PDF Engine:** `fpdf2` generates crisp, itemized GST Tax Invoices with Amount in Words even on serverless hosts lacking `wkhtmltopdf`.
- **SMTP Email Pipeline:** `smtplib` with automatic port `587` (STARTTLS) -> `465` (SSL) fallback, custom note support, and a `mailto:` + PDF download fallback when SMTP credentials are not configured.

### Slide 5 — Live Walkthrough Flow (5-Minute Demo Script)
1. **Login / Demo Mode (`/`):** Toggle **Dark / Light Mode**, then click **"Try Demo Account"** (`demo@gsttracker.in`) — or register a fresh account (automatically seeded with 5 Indian SME demo customers).
2. **Executive Snapshot (`/dashboard`):** Review monthly sales, GST collected, net profit (`Sales − Expenses − GST`), today's cashbook balance, top *udhari* debtors, low-stock alerts, and GSTR-3B countdown banners.
3. **Record a Sale (`/sales`):** Search `"Mob"` -> auto-fills `Mobile Phone`, HSN `8517`, `18% GST` -> enter taxable amount -> save and inspect in **Sales History**.
4. **Manage *Udhari* (`/customers`):** Inspect pre-loaded demo customers (e.g., *Suresh Traders*, *Mehta Electronics Pvt Ltd*) with GSTIN, phone, email, and address -> record a new **Credit Sale** or **Payment Received** and watch balances update.
5. **Generate, Print & Email Invoice (`/invoice`):** Pick a saved customer from the dropdown (auto-fills buyer name, address, GSTIN, and email), add line items, inspect the live A4 preview (staying white even in Dark Mode), then test **Generate PDF**, **Print**, and **Send Email**.
6. **Track Stock & Cash (`/inventory`, `/cashbook`, `/expenses`):** Perform **Stock Out** to trigger a low-stock alert, log a UPI Cash-In entry, and add a categorized expense.
7. **Analyze Performance & Compliance (`/profit-loss`, `/summary`, `/checker`):** Inspect 6-month Chart.js graphs, test the live **Late Fee Penalty Calculator**, and check GST threshold eligibility.

### Slide 6 — Business Impact & Outcomes
- **Zero Learning Curve:** Everyday terminology (*Cash In/Out*, *Udhari*, *Low Stock*) instead of complex debit/credit accounting jargon.
- **Faster Collections:** Automated overdue reminder tagging and sorted debtor lists highlight pending receivables immediately.
- **Audit-Ready Billing:** Standardized GST Tax Invoices with HSN codes, tax split, and Indian Rupee word totals ready for download, print, or email in seconds.

### Slide 7 — Future Roadmap
- GSTR-1 / GSTR-3B JSON & Excel export for direct GST portal upload.
- CGST / SGST vs. IGST automatic split based on Seller & Buyer state codes.
- Barcode / QR scanner integration for rapid POS billing and stock deduction.
- Multi-user staff roles and cloud PostgreSQL backing for multi-branch stores.

---

## 🚀 Getting Started Locally

### 1. Clone the Repository
```bash
git clone https://github.com/shritesh263/Smart-Business-GST-Tracker.git
cd Smart-Business-GST-Tracker
```

### 2. Set Up a Virtual Environment (Recommended)
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac / Linux
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment (Optional — Required for Direct Email Sending)
Copy `.env.example` to `.env` and add your Gmail address and [Google App Password](https://myaccount.google.com/apppasswords):
```bash
cp .env.example .env
```
```env
SENDER_EMAIL=your_email@gmail.com
SENDER_APP_PASSWORD=your_16_digit_app_password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
```

### 5. Launch the Application
```bash
python app.py
```

🎉 **Access the App:**
- **Live Link:** [https://smart-business-gst-tracker.vercel.app](https://smart-business-gst-tracker.vercel.app)
- **Local Development:** [http://127.0.0.1:5000](http://127.0.0.1:5000)
- **Pre-loaded Demo Account:** Click **"Try Demo Account"** on the login screen (or sign in with `demo@gsttracker.in` / `demo1234`).
