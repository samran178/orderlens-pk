# OrderLens PK

OrderLens PK is a FastAPI-based WhatsApp order parser and COD workflow manager for Pakistani home sellers, Instagram shops, Facebook sellers and small e-commerce businesses.

It turns messy customer messages into clean order records, detects risky COD orders, tracks order status, generates invoices and exports order data to CSV.

![OrderLens PK Banner](images/orderlens_banner.svg)

## Problem

Many Pakistani small sellers receive orders through WhatsApp, Instagram DM or Facebook inbox. The order messages are often unstructured and sellers manually copy customer name, phone number, address, product, quantity and COD amount into notebooks, Excel sheets or courier portals.

This creates mistakes, missing phone numbers, wrong addresses, slow packing and delivery confusion.

## Features

- Paste raw WhatsApp or Instagram order messages
- Extract customer name, phone number, city, address, product, quantity and COD amount
- Normalize Pakistani phone numbers
- Detect common Pakistani cities
- Risk scoring for missing data and high COD orders
- Save parsed orders into SQLite database
- Dashboard with order metrics
- Order status tracking
- Filter orders by city or status
- Generate printable COD invoices
- Export all orders to CSV
- JSON API endpoint for orders
- Fully local demo, no paid API required

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Server | Uvicorn |
| Database | SQLite |
| Templates | Jinja2 |
| Frontend | HTML, CSS |
| Parser | Regex + custom Python rules |
| Export | CSV |
| Version Control | Git, GitHub |

## Project Structure

```text
orderlens_pk/
├── app/
│   ├── static/
│   │   └── styles.css
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── invoice.html
│   │   ├── new_order.html
│   │   └── orders.html
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   └── parser.py
├── data/
├── images/
│   └── orderlens_banner.svg
├── .gitignore
├── README.md
└── requirements.txt
```

## How It Works

1. The seller pastes a raw customer order message.
2. The parser extracts structured order fields.
3. The system normalizes the phone number.
4. The app identifies the city and delivery address.
5. A risk score is calculated.
6. The seller reviews and edits the parsed data.
7. The order is saved to SQLite.
8. The dashboard updates automatically.
9. Seller can generate invoice or export CSV.

## Risk Scoring

| Score | Label |
|---|---|
| 0-29 | Low |
| 30-64 | Medium |
| 65-100 | High |

The score increases when phone number, city, address, customer name or COD amount is missing. It also increases for high COD orders.

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/orderlens-pk.git
```

### 2. Open Project Folder

```bash
cd orderlens-pk
```

### 3. Create Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

Windows PowerShell:

```bash
.venv\Scripts\Activate.ps1
```

Windows CMD:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the App

```bash
python -m uvicorn app.main:app --reload
```

### 7. Open in Browser

```text
http://127.0.0.1:8000
```

## Sample Order Message

```text
Name: Ayesha Khan
Phone: 03001234567
Address: House 24, Block B, Johar Town, Lahore
City: Lahore
Product: 2 pcs embroidered kurti
COD: Rs 3450
```

## API Endpoint

```text
GET /api/orders
```

Returns order list and dashboard summary.

## Local Development Notes

The app creates a local SQLite database here:

```text
data/orders.db
```

This file is ignored by Git because local order data should not be uploaded to GitHub.

## Future Improvements

- Add login system for sellers
- Add courier sheet format
- Add bulk message parser
- Add Excel import/export
- Add WhatsApp message template generator
- Add courier label printing
- Add customer history
- Add duplicate phone detection
- Add profit and expense tracking
- Add PostgreSQL support
- Add React frontend
- Add deployment on Render or Railway

## Portfolio Value

This project demonstrates FastAPI application structure, SQLite database usage, rule-based text parsing, form handling, dashboard UI, CSV export, invoice generation and Pakistan-specific market problem solving.

## Author

**Samran Taimoor**  
Software Engineer  
Portfolio: https://samrantaimoor.com

## License

This project is open-source and available under the MIT License.
