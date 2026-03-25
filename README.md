# Exception Console 🚨

A full-stack automation dashboard for managing **Trellix DAM** security alerts — built with **Flask + Vanilla JS**.

## ✨ Features

- 🔍 **Fetch Alerts** – Pull live security exceptions from the Trellix DAM XML API
- ✅ **Approve & Map** – Review, approve, and map rule objects in bulk
- ⚡ **Execute** – Apply approved exception actions in one click
- 📜 **History & Rollback** – Full audit trail with rollback support
- 📊 Real-time analytics dashboard with Canvas charts
- 🎨 Holographic light-mode SaaS UI (glassmorphism, Electric Blue accents)

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Access to a Trellix DAM server

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/exception-console.git
cd exception-console

# 2. Create a virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure the app
cp config.ini.example config.ini
# Edit config.ini with your server URL
```

### Running

```bash
python app.py
```

Open your browser at `http://localhost:5000`

## 📁 Project Structure

```
exception-console/
├── app.py               # Flask backend + API routes
├── templates/           # Jinja2 HTML templates
├── static/              # CSS, JS assets
├── backend/             # Helper modules (API client, DB, etc.)
├── requirements.txt     # Python dependencies
├── config.ini.example   # Safe config template
└── demo-video/          # Remotion promotional video project
```

## 🔐 Security Note

`config.ini` and `.secret_key` are **gitignored** — they contain server credentials and are never committed.

## 📄 License

MIT
