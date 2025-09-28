# Behemoth Event Management API

Behemoth Event Management API is a **FastAPI-based system** that provides event and task management with **JWT authentication**, **role-based access (User & Admin)**, and built-in **rate limiting**.

---

## 💡 Getting Started

### Prerequisites

* [**uv**](https://docs.astral.sh/uv/) installed globally
* (Optional, macOS/Linux only) [**uvloop**](https://github.com/MagicStack/uvloop) for faster event loop handling

  ```bash
  uv add uvloop
  ```

---

### 1. Clone the Repository

```bash
git clone https://github.com/GrandGaleTechnologies/behemoth-fastapi
cd behemoth-fastapi
```

---

### 2. Install Dependencies

```bash
uv venv
uv pip install -r requirements.txt
```

---

### 3. Configure Environment Variables

Copy `.env_sample` → `.env` and set your values.

If you provide a `LOGFIRE_TOKEN`, [Pydantic Logfire](https://logfire.pydantic.dev/docs/how-to-guides/create-write-tokens/) will be enabled for advanced logging.

---

### 4. Database Configuration

Behemoth supports **both SQLite (default)** and **PostgreSQL**.
Choose the database engine in your `.env` file:

#### SQLite (default)

```env
USE_PSQL=false
DATABASE_URL=sqlite+aiosqlite:///./behemoth_events.db
```

#### PostgreSQL

```env
USE_PSQL=true
DB_HOST=localhost
DB_PORT=5432
DB_NAME=behemoth_db
DB_USER=behemoth
DB_PASSWORD=behemoth1234
```

👉 When `USE_PSQL=true`, the startup script will:

* Wait for PostgreSQL to be ready
* Create the role (if missing)
* Create the database (if missing)
* Run migrations

---

### 5. Run the Startup Script

The script will:

* Create the database
* Run Alembic migrations
* Start the FastAPI server

```bash
bash start.sh
```

Server will be available at: **[http://localhost:3000](http://localhost:3000)**

---

## Authentication Example

Protecting a route with JWT:

```python
from common.dependencies import get_current_user
from fastapi import Depends

@app.get("/secure-data")
def secure_data(user: User = Depends(get_current_user)):
    return {"message": f"Hello, {user.username}!"}
```

---

## Rate Limiting

This project uses **Redis-based rate limiting** via `fastapi-limiter`.
By default: **100 requests / 3600 seconds per endpoint**.

### Redis Setup (macOS/Linux)

Start Redis:

```bash
brew install redis
brew services start redis
```

Verify:

```bash
redis-cli ping
# Output: PONG
```

---

### Environment Configuration

In your `.env` file:

```env
REDIS_BROKER_URL=redis://localhost:6379/0
REQ_RATE=100         # Number of requests allowed
REQ_RATE_TIME=3600   # Time window in seconds
```

---

### Testing Rate Limits

**Swagger UI**

* Visit: [http://localhost:3000](http://localhost:3000)
* Make multiple rapid requests to any endpoint
* After exceeding the rate limit, you’ll get **429 Too Many Requests**

**Curl**

```bash
for i in {1..101}; do 
    echo "=== Login Attempt $i ==="
    curl -v -X POST http://localhost:3000/api/auth/login \
         -H "Content-Type: application/json" \
         -d '{"username":"admin","password":"admin123"}'
    echo -e "\n"
done
```
![Rate limit](https://i.imgur.com/0DgJVO7.png)

## PS: To delete rate limit on redis; 
```bash 
redis-cli KEYS "fastapi-limiter*" | xargs redis-cli DEL
```

---

## 🧪 Running Tests

Run all tests:

```bash
pytest tests/ -v
```

Run a single test:

```bash
pytest tests/test_events.py -v
```