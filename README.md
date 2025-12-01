## Gemini Web Research App (FastAPI + Python)

This project is a simple web application that lets a user enter a prompt and then uses **Gemini AI agents** (via the `google-generativeai` SDK) to **surf the web** and return a concise summary of about **150 words**.

### 1. Setup

1. **Create and activate a virtual environment** (recommended):

```bash
cd /Users/nagiteja/Desktop/news_extractor
python -m venv .venv
source .venv/bin/activate  # on macOS/Linux
```

2. **Install dependencies**:

```bash
pip install -r requirements.txt
```

3. **Set your Google API key for Gemini**:

Create a `.env` file or export the variable in your shell:

```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

You can obtain an API key from the Google AI Studio.

### 2. Run the backend (with built-in frontend)

```bash
uvicorn app.main:app --reload
```

The FastAPI server will start on `http://127.0.0.1:8000`.

- **Frontend UI**: open `http://127.0.0.1:8000/` in your browser.  
  - Enter a topic/prompt.
  - Click **“Run agent”**.
  - The app calls `/api/summarize`, which uses Gemini with web-search tools and returns a ~150-word summary.

### 3. API endpoints

#### `/api/summarize` – web research agent

```bash
curl -X POST http://127.0.0.1:8000/api/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain recent advances in quantum computing in simple terms."
  }'
```

The response will be JSON with a `summary` field containing the ~150-word description.

#### `/api/chat` – basic chat agent (optional)

An older, simple chat-style endpoint is also available at `/api/chat` for experiments.

### 4. Deploying to a typical web host (example: Render)

You can deploy this FastAPI app to many PaaS providers (Render, Railway, etc.). Here is one concrete example using **Render**:

1. **Push this project to a Git repository** (GitHub, GitLab, etc.).
2. In the Render dashboard, create a **New Web Service**:
   - Connect your repository.
   - Environment: **Python**.
   - Build command:
     ```bash
     pip install -r requirements.txt
     ```
   - Start command:
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port 10000
     ```
     (or whatever port Render specifies; adjust accordingly).
3. In the **Environment** tab of your Render service, add:
   - `GEMINI_API_KEY=YOUR_GEMINI_API_KEY`
4. Deploy. Once Render gives you a URL:
   - Visit `https://your-app.onrender.com/` to use the web UI.
   - The API endpoints will be `https://your-app.onrender.com/api/summarize` and `https://your-app.onrender.com/api/chat`.

You can follow a very similar pattern for other hosts (Railway, Fly.io, etc.): install dependencies, start `uvicorn app.main:app`, and set the `GEMINI_API_KEY` environment variable.

