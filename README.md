#  Self-Hosted Feature Flag & Remote Configuration Engine

A lightweight, self-hosted alternative to LaunchDarkly that allows applications to:

- Toggle features without redeploying
- Manage remote configuration values
- Receive real-time updates via Server-Sent Events (SSE)
- Integrate with a Flutter SDK
- Manage everything through a Textual TUI dashboard

---

#  Features

## Backend (FastAPI)

- Feature Flag Management
- Remote Configuration Management
- SQLite Database Persistence
- REST API
- Server-Sent Events (SSE) for real-time updates
- Automatic event broadcasting

## Terminal Dashboard (Textual)

- View all feature flags
- View all remote configs
- Toggle flags
- Edit rollout rules
- Edit config values
- Live updates without refresh

## Flutter SDK

- Fetch feature flags
- Fetch remote configs
- Local caching
- Real-time updates via SSE
- Example Flutter application included

---

# 📁 Project Structure

```text
Feature-Flag-Engine/
│
├── backend/
│   ├── app/
│   ├── scripts/
│   ├── tests/
│   └── tui/
│
├── flutter_sdk/
│   ├── lib/
│   ├── example_app/
│   └── test/
│
├── README.md
├── ARCHITECTURE.md
├── PROGRESS.md
└── Makefile
```

---

#  Requirements

## Backend

- Python 3.11 – 3.13
- pip
- virtualenv

PLEASE NOTE ---- Python 3.14 is currently not supported by some dependencies.

Check version:

```bash
python3 --version
```

Recommended:

```text
Python 3.13.x
```

brew install python@3.13       // For macos

---

## Flutter setup -

 ## For MACOS - 
brew install --cask flutter

Verify installation:

```bash
flutter --version
flutter doctor
```

## Windows / Linux

Follow the official Flutter installation guide:

https://docs.flutter.dev/get-started/install

Verify installation:

```bash
flutter --version
flutter doctor
```

---

#  Backend Setup

## 1. Clone Repository

```bash
git clone https://github.com/Chakshu31106/Feature-Flag-Engine
cd Feature-Flag-Engine
```

---

## 2. Create Virtual Environment

```bash
cd backend

python3.13 -m venv venv

source venv/bin/activate
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt         // or try pip3 for macos
```

---

## 4. Run Database Migration

```bash
python -m scripts.migrate            // or python3
```
---

## 5. Seed Demo Data

```bash
python -m scripts.seed              // or python3
```

---

## 6. Start Backend

```bash
uvicorn app.main:app --reload
```

Server:

```text
http://localhost:8000
```

Swagger Docs:

```text
http://localhost:8000/docs
```

---

#  Verify Backend

## Health Check

```bash
curl http://localhost:8000/health
```

Expected:

```json
{
  "status": "ok"
}
```

---

## List Flags

```bash
curl http://localhost:8000/flags/
```

Example:

```json
[
  {
    "id": "1",
    "name": "new_checkout_flow",
    "enabled": true
  }
]
```

---

## List Configs

```bash
curl http://localhost:8000/configs/
```

Example:

```json
[
  {
    "key": "welcome_message",
    "value": "Hello, World!"
  }
]
```

---

## Toggle Flag

Use the ID returned from `/flags`.

Example:

```bash
curl -X PATCH http://localhost:8000/flags/1/toggle
```

---

# 🖥️ Textual TUI Setup

Open a second terminal.

## Start TUI

```bash
cd backend

source venv/bin/activate

PYTHONPATH=. python -m tui.app
```

---

## Controls

| Key | Action |
|-------|----------|
| Tab | Switch panel |
| Space | Toggle flag |
| E | Edit rule |
| C | Edit config |
| R | Refresh |
| Q | Quit |

---

#  Real-Time Updates Test

### Terminal 1

Backend running:

```bash
uvicorn app.main:app --reload
```

### Terminal 2

TUI running:

```bash
PYTHONPATH=. python -m tui.app
```

### Terminal 3

Toggle a flag:

```bash
curl -X PATCH http://localhost:8000/flags/1/toggle
```

Expected:

```text
⚡ new_checkout_flow → ON
```

The TUI should update automatically without pressing refresh.

---

# 📱 Flutter SDK Setup

## Install Dependencies

```bash
cd flutter_sdk

flutter pub get
```

---

## Verify SDK

```bash
rm -f example_app/test/widget_test.dart
```

```bash
flutter analyze
```

Expected:

```text
No issues found!
```

---

#  Example Flutter Application

## Install Dependencies

```bash
cd flutter_sdk/example_app

flutter pub get
```

---

## Run Application

```bash
flutter run -d chrome
```

---

## Verify

You should see:

```text
Feature Flag Demo
```

Showing values similar to:

```text
new_checkout_flow : true

welcome_message : Hello, World!
```

---

#  Flutter Live Update Test

Keep the backend running.

Run:

```bash
curl -X PATCH http://localhost:8000/flags/1/toggle
```

Expected:

```text
⚡ Flag Updated:
new_checkout_flow = true
```

The Flutter application should update automatically.

---

#  API Endpoints

## Health

```http
GET /health
```

---

## Flags

```http
GET    /flags
POST   /flags
PATCH  /flags/{id}/toggle
PATCH  /flags/{id}/rule
```

---

## Configs

```http
GET    /configs
POST   /configs
PATCH  /configs/{key}
```

---

## Real-Time

### SSE

```http
GET /events
```

### WebSocket

```http
WS /ws/flags
```

---

#  Demo Data

## Feature Flags

```text
new_checkout_flow
dark_mode_beta
ai_recommendations
```

## Remote Configs

```text
welcome_message
max_login_attempts
```

---

#  Technologies Used

## Backend

- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- Uvicorn

## TUI

- Textual

## Flutter SDK

- Dart
- Flutter
- HTTP
- Server-Sent Events (SSE)

---


#  Screenshots


### FastAPI Swagger UI

![Swagger UI](screenshots/swagger.png)

### Textual Dashboard

![TUI Dashboard](screenshots/tui.png)

### Flutter Example App

![Flutter App](screenshots/flutter.png)

---

#  Author 

**Chakshu**
##                            THANK YOU


        