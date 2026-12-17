# LifeLine – Community Blood Donor & Acceptor Finder

**BE 2nd-Year Engineering Community Project**

LifeLine is a full-stack community web platform built with **Python Flask**, **SQLite**, **HTML5**, **CSS3**, and **JavaScript**. It connects voluntary blood donors directly with patients and hospitals in urgent need based on blood group and location—via direct phone calls, WhatsApp, email, peer-to-peer live chat, and self-service portals without admin mediation.

> **Important Medical Disclaimer:** LifeLine is an assistance and coordination platform only. Actual blood donation and transfusion depend on hospital verification, licensed medical eligibility screening, and certified blood-bank compatibility testing.

---

## Project Folder Structure

```text
LifeLine/
├── app.py                  # Main Flask application, routes, validation, CSRF & session auth
├── database.py             # SQLite table creation & initial fictional sample data seeding
├── requirements.txt        # Python dependencies (Flask, Werkzeug)
├── README.md               # Project documentation and VS Code setup guide
├── lifeline.db             # Auto-generated SQLite database (created on first run)
├── static/
│   ├── css/
│   │   └── style.css       # Healthcare UI (Red, White & Light Grey), responsive design
│   └── js/
│       └── main.js         # Client-side validation, state/district suggestions, safe contact modal
└── templates/
    ├── base.html           # Shared navbar, heart+blood drop SVG logo, modal, disclaimer, footer
    ├── index.html          # Home page with live DB stats, awareness, emergency alerts & chart
    ├── register_donor.html # Voluntary donor registration with age (>=18) & duplicate checks
    ├── find_donors.html    # Location & blood-group donor search (no private phones exposed)
    ├── request_blood.html  # Blood request submission generating a unique Request ID
    ├── requests_dashboard.html # Active blood requests dashboard with direct contact & Critical alerts
    ├── direct_connect.html # Peer-to-peer direct donor-patient chat & coordination room
    ├── donor_portal.html   # Self-service donor portal (availability & direct patient messages)
    ├── track_request.html  # Self-service patient request tracker (donor offers & fulfill status)
    ├── about.html          # Project mission, objectives, workflow, rural/urban benefits
    ├── contact.html        # Contact Us form connected to SQLite
    ├── admin_login.html    # Secure administrator login
    └── admin_dashboard.html# Protected admin panel to manage requests, donors & messages
```

---

## Implemented Modules & Security Features

1. **Home Page (`/`)**: Displays real database counts (registered donors, available donors, active requests, successful connections), emergency blood requests, blood donation awareness, and an interactive blood group compatibility chart.
2. **Donor Registration (`/register-donor`)**: Validates all fields, enforces minimum age of 18, prevents duplicate mobile/email registrations, and saves to SQLite.
3. **Find Blood Donors (`/find-donors`)**: Search by Blood Group, State, District, City/Village, and Availability with direct Call, WhatsApp, Email, Copy Phone, and Direct Chat options. Displays `"No matching donors found"` when empty.
4. **Blood Request Form (`/request-blood`)**: Records hospital/patient blood needs, generates a unique ID (e.g., `LL-REQ-4821`), and makes the request immediately live for direct donor contact.
5. **Blood Request Dashboard (`/requests`)**: Lists active requests sorted by emergency priority (`Critical`, `Urgent`, `Normal`), highlights Critical cases, and provides direct Call, WhatsApp, and Direct Offer & Chat buttons.
6. **Direct Donor–Patient Contact & Live Chat (`/connect-request`, `/direct-connect/<ref>`)**: Connects donors and patients immediately with zero admin approval, revealing direct contact cards and opening a live peer-to-peer chat room where either party can update status.
7. **Self-Service Portals (`/donor-portal`, `/track-request`)**: Donors can manage their availability and reply to patient inquiries; patients can view direct donor offers, call nearby compatible donors, and mark requests `Fulfilled` themselves.
8. **Admin Dashboard (`/admin/login`, `/admin/dashboard`)**: Password-hashed login (`werkzeug.security`), session protection, CSRF tokens on all POST forms, and site-level moderation for records and contact messages.
8. **About Us (`/about`) & Contact Us (`/contact`)**: Complete project explanation, eligibility guidelines, and database-backed contact messaging.

---

## Default Admin Credentials (For Local Testing / Demo)

- **Admin Login URL:** `http://127.0.0.1:5000/admin/login`
- **Username:** `admin`
- **Password:** `LifeLine@2026`

*(Passwords are hashed with PBKDF2 in the `admin` SQLite table.)*

---

## Step-by-Step Instructions to Run in VS Code (Windows)

### Step 1: Ensure Python 3 is Installed
1. Open PowerShell or Terminal and run:
   ```powershell
   python --version
   ```
2. If Python is not installed yet, install Python 3.10+ from [python.org](https://www.python.org/downloads/) (check **"Add Python to PATH"** during installation) or run the Python installer package you downloaded.

### Step 2: Open the Project in VS Code
1. Open **Visual Studio Code**.
2. Click **File > Open Folder...** and select the `LifeLine` folder (`c:\Users\veena\Downloads\LifeLine`).
3. Open the integrated terminal in VS Code using **`Ctrl + ~`** (or **Terminal > New Terminal**).

### Step 3: Create and Activate a Virtual Environment
In the VS Code terminal, run:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and then re-run `.\.venv\Scripts\Activate.ps1`.)*

### Step 4: Install Required Dependencies
```powershell
pip install -r requirements.txt
```

### Step 5: Run the Flask Application
```powershell
python app.py
```
On startup, `database.py` automatically creates `lifeline.db` with all 5 SQLite tables (`donors`, `blood_requests`, `admin`, `contact_messages`, `connection_requests`) and seeds initial fictional sample records for immediate testing.

### Step 6: Open in Browser
Open your web browser and visit:
```text
http://127.0.0.1:5000
```

To stop the server at any time, press **`Ctrl + C`** in the VS Code terminal.

---

## How to Make LifeLine Publicly Accessible (Online Hosting)

Running `python app.py` only binds to your local machine (or local Wi-Fi). To give everyone on the internet a public URL (`https://...`), deploy the project using one of the free options below:

### Option 1: PythonAnywhere (Recommended Free Hosting for SQLite)
PythonAnywhere provides persistent file storage on its free tier, so your `lifeline.db` SQLite data stays saved across visits.
1. Create a free account at [pythonanywhere.com](https://www.pythonanywhere.com).
2. Open the **Files** tab (or upload a ZIP of the `LifeLine` folder and extract it in a Bash console, e.g., to `/home/<yourusername>/LifeLine`).
3. Open a **Bash** console and install packages:
   ```bash
   cd ~/LifeLine
   pip3 install --user -r requirements.txt
   ```
4. Go to the **Web** tab > **Add a new web app** > **Manual configuration** > **Python 3.10+**.
5. Edit the **WSGI configuration file** and replace its contents with:
   ```python
   import os
   import sys

   project_home = '/home/<yourusername>/LifeLine'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   os.environ['LIFELINE_SECRET_KEY'] = 'replace-with-a-long-random-secret'
   os.environ['SESSION_COOKIE_SECURE'] = 'true'
   os.environ['LIFELINE_ADMIN_PASSWORD'] = 'ChangeThisStrongPassword!'

   from app import app as application
   ```
6. Click **Reload** on the Web tab and open `https://<yourusername>.pythonanywhere.com`.

### Option 2: Render (via GitHub)
This project includes `Procfile`, `render.yaml`, and `gunicorn` in `requirements.txt` for cloud deployment:
1. Push the `LifeLine` folder to a **GitHub** repository (`.gitignore` prevents `.venv` and local test DB files from being uploaded).
2. Sign in to [render.com](https://render.com) with GitHub > **New +** > **Web Service** (or **Blueprint** using `render.yaml`).
3. Set Build Command: `pip install -r requirements.txt` and Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`.
4. Set environment variables:
   - `LIFELINE_SECRET_KEY`: (random long string)
   - `SESSION_COOKIE_SECURE`: `true`
   - `LIFELINE_ADMIN_PASSWORD`: (your chosen admin password)
5. Deploy to get a public `https://....onrender.com` URL.
*(Note: On Render's free tier, the local filesystem resets whenever the container restarts/spins down; for permanent cloud storage on Render, attach a persistent disk or switch to PostgreSQL.)*

### Option 3: Local Wi-Fi / Quick Demo Link
- **Same Wi-Fi (College Lab / Phone Testing):** `app.py` binds to `0.0.0.0:5000`, so anyone on the same Wi-Fi network can open `http://<your-laptop-ip>:5000` (find your IP with `ipconfig` in PowerShell, and allow port `5000` in Windows Defender Firewall if prompted).
- **Temporary Public Tunnel (for quick viva demo):** Run `python app.py` locally and expose port `5000` with Cloudflare Tunnel (`cloudflared tunnel --url http://127.0.0.1:5000`) to get a temporary public HTTPS link while your laptop is running.
