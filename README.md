# CashFlow360

CashFlow360 is a responsive cash-flow workspace built with HTML/CSS/JavaScript and a real local Python + SQLite backend. It does **not** include sample transactions or demo data.

## Run

```bash
npm start
# or: python3 server.py
```

Open `http://localhost:8080`.

## Real local account and data behavior

- Create an account using the sign-up flow.
- Accounts are persisted in `cashflow360.sqlite3`.
- Passwords are salted and hashed using PBKDF2-SHA256 on the Python server.
- Sign-in is checked against the server; unknown accounts and wrong passwords produce errors.
- A successful sign-in starts a server-backed session.
- Transactions and alert decisions are saved against the signed-in account in SQLite.
- No mock data, default charges, or demo controls are included.

This is a local application server. For a public deployment, configure HTTPS, secure cookies, CSRF protection, rate limiting, email verification, password reset, and a hosted database.

## Tests

```bash
npm test
```

## Structure

- `server.py` — local API, SQLite persistence, session and password handling
- `index.html` / `styles.css` / `app.js` — responsive frontend
- `lib/financeEngine.js` — cash-flow calculations and anomaly detection
- `tests/financeEngine.test.js` — unit tests
