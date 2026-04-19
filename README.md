# AI-Powered Natural Disaster Awareness Chatbot

A full-stack natural disaster awareness chatbot with a React chat UI, FastAPI backend, Rasa integration, OpenWeather live weather checks, GDACS global disaster feed support, and dataset-backed safety guidance.

The app helps users ask about disaster safety, check local weather/alert context, and trigger emergency guidance for messages such as `my house is shaking` or `flood water is entering my house`.

## What It Does

- Answers disaster safety questions for flood, earthquake, cyclone, landslide, and heatwave.
- Detects emergency messages and shows urgent safety instructions.
- Uses OpenWeather for live city weather context.
- Uses GDACS for global disaster feed data when requested by API.
- Uses local disaster data as fallback when live data is unavailable.
- Supports English and Hindi/Hinglish responses.
- Stores chat events in MongoDB when configured, otherwise uses a local JSONL fallback.
- Can connect to a real Rasa server and Rasa action server.

## Tech Stack

- Frontend: React, Vite, Tailwind CSS, Framer Motion
- Backend: FastAPI, Python
- NLP: Rasa when running, local TF-IDF fallback when Rasa is unavailable
- Live APIs: OpenWeather, GDACS RSS
- Database: MongoDB optional, local JSONL fallback

## Project Structure

```text
.
├── ai-model/
│   ├── actions/
│   ├── data/
│   ├── config.yml
│   ├── credentials.yml
│   ├── domain.yml
│   ├── endpoints.yml
│   └── requirements.txt
├── backend/
│   ├── app/
│   ├── .env.example
│   └── requirements.txt
├── dataset/
│   └── disaster_knowledge.json
├── frontend/
│   └── src/
├── docker-compose.yml
└── run-full.ps1
```

## Quick Start: One Command For Windows

Use this after cloning the repository.

```powershell
cd "C:\path\to\natural disaster"
powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Setup
```

That command installs backend dependencies, installs frontend dependencies, creates the Rasa virtual environment, installs Rasa requirements, and trains the Rasa model.

After setup finishes, start the app:

```powershell
powershell -ExecutionPolicy Bypass -File .\run-full.ps1
```

Open:

```text
http://127.0.0.1:5173
```

Stop all services started by the runner:

```powershell
powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Stop
```

## Lighter Start Without Rasa

Rasa can be heavy on Windows. If setup fails or takes too long, run frontend and backend only:

```powershell
cd "C:\path\to\natural disaster"
powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -SkipRasa
```

The app will still work using the local NLP fallback. In the chat UI, you will see:

```text
Engine: local_fallback
```

That does not mean OpenWeather failed. OpenWeather status appears on alert cards as:

```text
openweather
```

## Environment Variables

Create `backend/.env` from the example:

```powershell
Copy-Item backend\.env.example backend\.env
```

Then edit `backend/.env`:

```env
OPENWEATHER_API_KEY=your_openweather_api_key_here
OPENWEATHER_TIMEOUT_SECONDS=5
GDACS_TIMEOUT_SECONDS=5
RASA_URL=http://127.0.0.1:5005
RASA_TIMEOUT_SECONDS=1.5
```

MongoDB is optional:

```env
MONGO_URI=mongodb://localhost:27017
MONGO_DATABASE=disaster_awareness
MONGO_COLLECTION=chat_events
```

If MongoDB is not configured or not running, chat events are saved locally under `backend/data/`.

## Manual Setup

Use this if you want to run each service yourself.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

### 3. Rasa Setup

```powershell
cd ai-model
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
rasa train
```

Start Rasa action server:

```powershell
cd ai-model
.\.venv\Scripts\activate
rasa run actions --actions actions --port 5055
```

Start Rasa server:

```powershell
cd ai-model
.\.venv\Scripts\activate
rasa run --enable-api --cors "*" --credentials credentials.yml --endpoints endpoints.yml --port 5005
```

## Docker Option

If Docker Desktop is installed:

```powershell
docker compose --profile train run --rm rasa-train
docker compose up
```

Services:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Rasa: `http://localhost:5005`
- Rasa actions: `http://localhost:5055`
- MongoDB: `localhost:27017`

## API Endpoints

```text
GET  /health
GET  /api-status?location=Mumbai
GET  /live-alerts?location=Mumbai&include_global=false
GET  /disaster-info
POST /chat
POST /emergency
```

Example chat request:

```powershell
curl -X POST http://localhost:8000/chat `
  -H "Content-Type: application/json" `
  -d "{\"message\":\"What should I do during an earthquake?\",\"language\":\"en\",\"location\":\"Delhi\"}"
```

Check live API providers:

```powershell
curl "http://localhost:8000/api-status?location=Mumbai"
```

Check OpenWeather-backed local alert:

```powershell
curl "http://localhost:8000/live-alerts?location=Jhansi&include_global=false"
```

Check GDACS global feed too:

```powershell
curl "http://localhost:8000/live-alerts?location=Mumbai&include_global=true"
```

## Chat Test Cases

Greeting:

```text
hi
```

Disaster safety:

```text
tell me about flood
what to do during earthquake?
cyclone safety tips
landslide warning signs
```

Weather and live API:

```text
delhi weather
jhansi weather
agra weather
Any alert mumbai?
Any alert Kashmir?
tell me about rain
```

Emergency:

```text
my house is shaking
mere flat hil rha hai
flood water is entering my house
mere ghar mai pani bhar rha hai
```

## How To Know Everything Works

Backend:

```powershell
curl "http://localhost:8000/health"
```

Expected:

```json
{"status":"ok","rasa_connected":false}
```

or, when Rasa is running:

```json
{"status":"ok","rasa_connected":true}
```

OpenWeather:

```powershell
curl "http://localhost:8000/api-status?location=Delhi"
```

Look for:

```json
"openweather": {
  "ok": true
}
```

Frontend:

```text
http://127.0.0.1:5173
```

In alert cards, `openweather` means the live weather API is working. `simulated` means the app used local fallback data.

## Troubleshooting

If port `8000` is already in use:

```powershell
netstat -ano | findstr :8000
```

Then stop the process:

```powershell
Stop-Process -Id <PID> -Force
```

If frontend shows old behavior, hard refresh:

```text
Ctrl + F5
```

If OpenWeather returns invalid key, edit `backend/.env` and restart:

```powershell
powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Stop
powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -SkipRasa
```

## Safety Note

This app is for awareness and demonstration. It is not an official emergency alert system. In a real emergency in India, call `112` and follow verified instructions from IMD, NDMA, police, district administration, and local authorities.
