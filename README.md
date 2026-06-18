# Suvyay — Intelligent Expense Tracker

> A smart, AI-powered personal finance backend built with FastAPI and Gemini AI. Track transactions, manage debts, organize ledgers, and converse with your financial data in plain English.

---

## Table of Contents

- [Suvyay — Intelligent Expense Tracker](#suvyay--intelligent-expense-tracker)
  - [Table of Contents](#table-of-contents)
  - [Overview](#overview)
  - [Features](#features)
    - [💸 Transactions](#-transactions)
    - [🤝 Borrow \& Lend](#-borrow--lend)
    - [📒 Custom Ledgers](#-custom-ledgers)
    - [🤖 Intelligent AI Chat](#-intelligent-ai-chat)
  - [Tech Stack](#tech-stack)
  - [Architecture](#architecture)
  - [Getting Started](#getting-started)
    - [Prerequisites](#prerequisites)
    - [Installation](#installation)
    - [Environment Variables](#environment-variables)
    - [Running the App](#running-the-app)
  - [API Highlights](#api-highlights)
  - [How the AI Chat Works](#how-the-ai-chat-works)
  - [Security](#security)
  - [License](#license)

---

## Overview

**Suvyay** is the backend service for an intelligent expense tracking application. Beyond standard income/expense logging, it lets users manage borrow-lend relationships, organize finances into custom ledgers, and interact with their financial data through a conversational AI assistant powered by Google Gemini.

---

## Features

### 💸 Transactions
Record and manage income and expense entries with full history and categorization.

### 🤝 Borrow & Lend
Track money borrowed from or lent to specific people, with clear outstanding balances.

### 📒 Custom Ledgers
Organize financial activity into user-defined ledgers — by project, trip, household, or any context that matters.

### 🤖 Intelligent AI Chat
A built-in conversational assistant (powered by Gemini) that understands your financial data. Ask it to:
- Add new entries in natural language
- Summarize spending patterns
- Identify trends and anomalies
- Answer questions about your financial history

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| AI Model | Google Gemini (`gemini-3.1-flash-lite-preview`) |
| Database | Relational DB (PostgreSQL / SQLite) via SQLAlchemy |
| Auth | JWT (Access + Refresh Tokens) |
| Rate Limiting | Per-second and per-minute limits |
| Encryption | Field-level encryption for sensitive data |

---

## Architecture

The project follows a clean **Model → Controller → Service** layered architecture:

```
src/suvyay
├── main.py                   # App entry point, middleware, router registration
├── api.py                    # Top-level API router aggregation
├── enums.py                  # Shared enumerations (transaction types, etc.)
├── exceptions.py             # Custom exception classes and handlers
├── database/
│   ├── core.py               # Database engine, session management
│   └── models.py             # SQLAlchemy ORM models
├── modules/
│   ├── ai/
│   │   ├── controller.py     # AI chat route handlers
│   │   ├── services.py       # Gemini integration, query orchestration
│   │   ├── models.py         # AI-specific schemas and data models
│   │   └── instruction.txt   # System prompt / AI instruction definition
│   ├── auth/                 # Registration, login, token refresh
│   ├── borrow_lends/         # Borrow and lend tracking
│   ├── ledgers/              # Custom ledger management
│   ├── people/               # Contact/people management
│   └── transactions/         # Income and expense entries
└── security/
    ├── encryption.py         # Field-level encryption (AES / Fernet)
    └── hashing.py            # HMAC hashing for AI-queryable indexes
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- A relational database (PostgreSQL recommended, SQLite supported for development)
- A [Google Gemini API key](https://aistudio.google.com/app/apikey)

---

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/alvarule/suvyay.git
cd suvyay
```

**2. Install Poetry (if not already installed) and verify installation:**

```bash
poetry --version
```

**3. Install dependencies**

```bash
poetry install
```

---

### Environment Variables

Create a `.env` file in the project root and configure the following variables:

```dotenv
# -------------------------------------------------------------------
# Application Settings
# -------------------------------------------------------------------
APP_NAME=Suvyay

# -------------------------------------------------------------------
# Database Configuration
# -------------------------------------------------------------------
DATABASE_URL=postgresql://user:password@localhost:5432/suvyay
# For SQLite (development): sqlite:///./suvyay.db

# -------------------------------------------------------------------
# Root Encryption Key
# -------------------------------------------------------------------
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
ROOT_ENC_KEY=<your-random-secret>

# -------------------------------------------------------------------
# Secret Pepper for HMAC Hashing
# -------------------------------------------------------------------
# Used to produce deterministic hashes of sensitive fields (e.g. contact names)
# so the AI model can query by hashed index without accessing plaintext data.
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_PEPPER=<your-random-secret>

# -------------------------------------------------------------------
# JWT Configuration
# -------------------------------------------------------------------
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
JWT_SECRET_KEY=<your-random-secret>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# -------------------------------------------------------------------
# CORS Configuration
# -------------------------------------------------------------------
# Comma-separated list of allowed frontend origins
CORS_ORIGINS=http://127.0.0.1:3000

# -------------------------------------------------------------------
# Rate Limiting Configuration
# -------------------------------------------------------------------
RATE_LIMIT_PER_SECOND=5
RATE_LIMIT_PER_MINUTE=50

# -------------------------------------------------------------------
# AI API Keys
# -------------------------------------------------------------------
GEMINI_API_KEY=<your-gemini-api-key>
```

A sample `.env.example` file is included in the repository.

Copy it to create your local `.env` file, then update the values as required for your environment.


> **Tip:** Generate secure secrets quickly with:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

---

### Running the App

```bash
poetry run fastapi dev .\src\suvyay\main.py
```

The API will be available at `http://127.0.0.1:8000`.

Interactive API docs are served at:
- **Swagger UI** → `http://127.0.0.1:8000/docs`
- **ReDoc** → `http://127.0.0.1:8000/redoc`

---

## API Highlights

| Module | Endpoints |
|---|---|
| Auth | Sign Up, Login, Refresh Token|
| Transactions | CRUD for income and expense entries |
| Borrow & Lend | Track debts with contacts |
| Ledgers | Create and manage custom ledgers |
| AI Chat | Send natural language queries, get financial insights |

Full documentation is auto-generated and available via Swagger UI when the server is running.

---

## How the AI Chat Works

The AI assistant is more than a wrapper around Gemini — it is deeply integrated with the application's data layer through a privacy-preserving query mechanism.

**The challenge:** Sensitive fields like contact names are stored encrypted in the database. A naive implementation would decrypt everything and hand raw data to the model, which is a security and privacy risk.

**The solution — HMAC-indexed lookups:**

1. When sensitive data is stored (e.g. a contact name), two values are persisted: the **encrypted value** (for display) and a **deterministic HMAC hash** of the value (as a searchable index).
2. When the AI needs to query data — for example, *"show me all amounts I lent to Rahul"* — it produces the HMAC hash of `"Rahul"` using the same secret pepper and issues a database query against the hash index.
3. The model **never sees plaintext sensitive data** during query construction. It works entirely with hashes and IDs, and only the final results are decrypted for display to the authenticated user.

This design allows the AI to be genuinely useful for lookups and aggregations while keeping sensitive fields protected end-to-end.

---

## Security

Suvyay is built with security as a first-class concern:

- **JWT Authentication** — Stateless access tokens with short expiry
- **Refresh Tokens** — Secure long-lived tokens for seamless session renewal
- **Field-level Encryption** — Sensitive data is encrypted at rest using a root encryption key
- **HMAC Hashing with Pepper** — Sensitive fields (e.g. contact names, identifiers) are stored as deterministic HMAC hashes alongside their encrypted values. This allows the Gemini AI model to construct exact-match queries against hashed indexes without ever exposing plaintext data to the model
- **Rate Limiting** — Configurable per-second and per-minute limits to protect against abuse
- **CORS** — Configurable allowed origins to restrict unauthorized cross-origin access

---

## License

This project is for personal and portfolio use.

---

<p align="center">Built with FastAPI · Powered by Gemini AI</p>