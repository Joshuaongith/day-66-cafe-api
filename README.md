# Cafe & Wifi REST API ☕

🏆 **Credits**

* **Developer:** Joshua Uzochukwu
* **Curriculum:** Initially developed as the Capstone Project for Day 66 of the "100 Days of Code: The Complete Python Pro Bootcamp" by Dr. Angela Yu, but has been improved overtime.

A RESTful API for managing a database of cafes, workspaces, and coffee shops. It supports searching by location (**tolerant of typos**), adding cafes, updating prices, and API-key protected deletion.

## ✨ Features

* **Typo-tolerant location search.** Searching for `Sohi` finds cafes in `Soho`. Matching ignores case and surrounding spaces, and tells you when it corrected your search. See [Typo-Tolerant Search](#-typo-tolerant-search).
* **JSON-first requests.** `POST /add` and `PATCH /update-price/<id>` accept JSON bodies (form data and query parameters are still supported).
* **Price normalisation.** Prices such as `2.9`, `2.90`, or `£2.90` are all stored as `£2.90`.
* **Clear error responses.** Consistent JSON errors with meaningful status codes (`400`, `403`, `404`, `409`).
* **Duplicate protection.** Cafe names are unique; adding a duplicate returns `409 Conflict`.
* **API-key protected deletion**, with the key loaded from an environment variable.

## 🛠️ Tech Stack

* **Backend Framework:** Python 3, Flask
* **Database & ORM:** SQLite, Flask-SQLAlchemy with SQLAlchemy 2.0-style models
* **Fuzzy Matching:** Python standard library (`difflib.SequenceMatcher`)
* **Configuration:** python-dotenv
* **Testing & Documentation:** Postman

## 📡 Endpoints at a Glance

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/random` | Returns one random cafe |
| GET | `/all` | Returns every cafe |
| GET | `/search?loc=<location>` | Returns cafes at a location (typo-tolerant) |
| POST | `/add` | Adds a new cafe (JSON body preferred) |
| PATCH | `/update-price/<id>` | Updates a cafe's coffee price |
| DELETE | `/report-closed/<id>?api-key=<key>` | Removes a closed cafe (requires API key) |

For full request/response details, see [`documentation.txt`](documentation.txt) or the Postman documentation below.

## 🔎 Typo-Tolerant Search

`GET /search?loc=<location>` does not require a perfect spelling. The API compares your search against the locations that exist in the database and returns the closest match, as long as it is at least 70% similar.

```
GET /search?loc=Sohi
```

```json
{
  "cafes": [ { "id": 1, "name": "Timberyard", "location": "Soho", "...": "..." } ],
  "matched_location": "Soho",
  "exact_match": false
}
```

* `matched_location` is the location the API actually searched.
* `exact_match` is `false` when your search was corrected, so a client can tell the user "Showing results for Soho".
* If nothing is similar enough, the API returns `404`.

Searches are case-insensitive, so `soho` and `SOHO` both count as exact matches.

## 📖 API Documentation

* **Detailed documentation:** [`documentation.txt`](documentation.txt) covers every endpoint, the data model, error formats, and how typo tolerance works.
* **Interactive documentation (Postman):** 👉 **[View the Official API Documentation](https://documenter.getpostman.com/view/55491118/2sBXwpPX2d#a4cc8497-11d7-4b2f-a94b-dbfa5f4e5d6c)**

## ⚙️ Installation & Setup

1. **Clone this repository to your local machine.**

2. **Install the dependencies:**

   Windows:
   ```
   python -m pip install -r requirements.txt
   ```
   macOS/Linux:
   ```
   pip3 install -r requirements.txt
   ```

3. **Create a `.env` file** in the project root containing the key used to authorise deletions:

   ```
   API_KEY=choose-a-long-random-secret
   ```

   The server refuses to start if `API_KEY` is missing. Do not commit `.env` to version control.

4. **Run the Flask application:**

   Windows:
   ```
   python main.py
   ```
   macOS/Linux:
   ```
   python3 main.py
   ```

The local server starts on [http://127.0.0.1:5000/](http://127.0.0.1:5000/). The SQLite database (`cafes.db`) is generated automatically on the first run if it does not already exist.

## 🚀 Quick Examples

Add a cafe:

```
curl -X POST http://127.0.0.1:5000/add \
  -H "Content-Type: application/json" \
  -d '{"name": "Timberyard", "map_url": "https://goo.gl/maps/fakeURL456", "img_url": "https://images.unsplash.com/photo-1554118811-1e0d58224f24", "location": "Soho", "seats": "50+", "coffee_price": "2.90", "has_wifi": true, "has_sockets": true, "has_toilet": true, "can_take_calls": false}'
```

Search with a typo:

```
curl "http://127.0.0.1:5000/search?loc=Sohi"
```

Update a price:

```
curl -X PATCH http://127.0.0.1:5000/update-price/1 \
  -H "Content-Type: application/json" \
  -d '{"price": "3.10"}'
```

## 📁 Project Structure

```
.
├── main.py            # Flask app, database model, and routes
├── utils.py           # Price parsing, request helpers, fuzzy location matching
├── templates/
│   └── index.html     # API landing page
├── requirements.txt
├── .env               # Local secrets (not committed)
└── instance/
    └── cafes.db       # SQLite database (generated on first run)
```

## 📝 Notes

* The delete endpoint currently validates the API key and the cafe ID but does not remove the record, so it is safe to test against.