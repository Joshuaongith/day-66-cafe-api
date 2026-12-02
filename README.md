# Cafe & Wifi REST API ☕

🏆 **Credits**

- **Developer:** Joshua Uzochukwu
- **Curriculum:** Initially developed as the Capstone Project for Day 66 of the "100 Days of Code: The Complete Python Pro Bootcamp" by Dr. Angela Yu, and redesigned over time into a production RESTful API.

A RESTful JSON API for managing a database of cafes, workspaces, and coffee shops. It supports UUID-addressed resources, partial and typo-tolerant location search, idempotent creation, partial updates, and constant-time API-key protected deletion.

**Live URL:** [Cafe API](https://joshuaongith-cafe-api.vercel.app/)

## ✨ Features

- **Resource-oriented RESTful design.** Clean, predictable `/cafes` and `/cafes/<uuid>` routes using standard HTTP methods (`GET`, `POST`, `PATCH`, `DELETE`) and UUID primary keys.
- **Partial & typo-tolerant location search.** Searching for `Sohi` finds cafes in `Soho`, and partial or multi-word queries work seamlessly. Matching ignores case and surrounding spaces and indicates when a query was corrected. See [Typo-Tolerant Search](#-typo-tolerant-search).
- **Idempotent creation.** `POST /cafes` accepts an optional `Idempotency-Key` UUID header to prevent duplicate records on network retries or double-clicks, returning a `Location` header on `201 Created`.
- **Flexible partial updates.** `PATCH /cafes/<uuid>` updates any subset of cafe fields (not just coffee price) via JSON (preferred) or form data.
- **Price normalisation.** Prices such as `2.9`, `2.90`, or `£2.90` are all stored consistently as `£2.90`.
- **Constant-time API-key authentication.** `DELETE /cafes/<uuid>` validates the `X-API-Key` request header using `secrets.compare_digest()` to protect against timing attacks, and verifies database removal after committing.
- **Clear error responses & duplicate protection.** Consistent JSON errors with standard status codes (`400`, `401`, `403`, `404`, `409`, `500`), including `409 Conflict` for duplicate cafe names.

## 🛠️ Tech Stack

- **Backend Framework:** Python 3, Flask
- **Database & ORM:** Neon PostgreSQL, Flask-SQLAlchemy, SQLAlchemy 2.1+, Psycopg 3 (`psycopg[binary]`)
- **Fuzzy Matching:** Python standard library (`difflib.SequenceMatcher`)
- **Security & Configuration:** `secrets.compare_digest()`, `python-dotenv`
- **Deployment:** Vercel (Serverless Python)
- **Testing & Documentation:** Postman

## 📡 Endpoints at a Glance

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/cafes` | Lists all cafes. Supports `?location=<query>` (partial/typo-tolerant) and `?random=true` (returns one random cafe) |
| `POST` | `/cafes` | Creates a new cafe (JSON body preferred; supports optional `Idempotency-Key` UUID header) |
| `GET` | `/cafes/<uuid>` | Retrieves a single cafe by its UUID |
| `PATCH` | `/cafes/<uuid>` | Partially updates any subset of fields on an existing cafe |
| `DELETE` | `/cafes/<uuid>` | Deletes a cafe and verifies removal (requires `X-API-Key` header) |

For full request/response schemas, see [`documentation.txt`](documentation.txt) or the Postman documentation below.

## 🔎 Typo-Tolerant Search

`GET /cafes?location=<query>` supports partial, multi-word, and typo-tolerant matching against locations stored in the database.

```http
GET /cafes?location=Sohi
```

```json
{
  "cafes": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Timberyard",
      "location": "Soho",
      "...": "..."
    }
  ],
  "count": 1,
  "matched_locations": ["Soho"],
  "exact_match": false
}
```

- `matched_locations` lists the database location(s) matched by the query.
- `exact_match` is `false` when the API fell back to a fuzzy correction, allowing clients to display a notice such as *"Showing results for Soho"*.
- `count` reports the number of returned cafes.
- If no locations match closely enough, the API returns `404 Not Found`.

Searches are case-insensitive, so `soho` and `SOHO` both count as exact matches.

## 📖 API Documentation

- **Detailed documentation:** [`documentation.txt`](documentation.txt) covers every endpoint, the data model, error formats, and how location matching works.
- **Interactive documentation (Postman):** 👉 **[View the Official API Documentation](https://documenter.getpostman.com/view/55491118/2sBXwpPX2d#a4cc8497-11d7-4b2f-a94b-dbfa5f4e5d6c)**

## ⚙️ Installation & Setup

1. **Clone this repository to your local machine.**

2. **Create a virtual environment and install dependencies:**

   Windows:
   ```bash
   python -m pip install -r requirements.txt
   ```
   macOS/Linux:
   ```bash
   pip3 install -r requirements.txt
   ```

3. **Create a `.env` file** in the project root with your API key and PostgreSQL connection string:

   ```env
   API_KEY=choose-a-long-random-secret
   DB_URL=postgresql://user:password@your-neon-pooler-host/neondb?sslmode=require
   ```

   The server refuses to start if `API_KEY` or `DB_URL` is missing. Do not commit `.env` to version control.

4. **Run the Flask application:**

   Windows:
   ```bash
   python main.py
   ```
   macOS/Linux:
   ```bash
   python3 main.py
   ```

The local server starts on [http://127.0.0.1:5000/](http://127.0.0.1:5000/).

## 📁 Project Structure

```text
.
├── main.py            # Flask app, SQLAlchemy model, and RESTful routes
├── utils.py           # Price parsing, payload helpers, and fuzzy location matching
├── templates/
│   └── index.html     # API landing page
├── documentation.txt  # Detailed endpoint reference
├── requirements.txt   # Pinned Python dependencies
├── .env               # Local environment variables (not committed)
└── LICENSE
```