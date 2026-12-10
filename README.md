# MQIST: Manufacturing Quality Inspection and Machine Status Tracking System

**MQIST** is a complete, full-stack, beginner-friendly web application designed for industrial assembly quality inspection and real-time machine workstation tracking.

> **Academic Project Notice:**  
> This project is an independent academic software engineering project developed by **Deepika R** (B.E. Computer Science and Engineering, R.M.K. Engineering College). It is inspired by manufacturing processes and quality gates observed during industrial training at heavy equipment manufacturing facilities (e.g. Skid Steer Loaders and Backhoe Loaders assembly).  
> **It is not an official Caterpillar application and does not connect to any proprietary or real-world industrial equipment.**

---

## 1. System Features

1. **Operations Dashboard (`/`)**:
   - Live summary metrics: Total Machines, In Progress, Pending Inspection, Rework Required, Completed.
   - Status Distribution Doughnut Chart (Chart.js) and Machine Type Portfolio Bar Chart.
   - Recent Quality Gate Inspections table and Pending Quality Gate queue.
   - Quick action shortcuts to register machines or record inspections.

2. **Machine Fleet Management (`/machines`)**:
   - Automated sequential ID generation (`MQ-1001`, `MQ-1002`, etc.) with duplicate prevention.
   - Support for machine types: Skid Steer Loader (SSL), Backhoe Loader (BHL), Hydraulic Excavator, Wheel Loader, and Custom.
   - Workstation assignment (WS-01 to WS-07).
   - Real-time search by ID, Name, or Notes, and instant filters by Status and Machine Type.
   - Comprehensive machine details modal showing specifications, inspection history, defect logs, and status change audit trails.
   - Edit machine parameters and delete machine with modal confirmation.

3. **Workstation & Status Tracking (`/tracking`)**:
   - Interactive 5-step visual workflow tracker:  
     `Assembly (1) → Quality Gate (2) → Rework (3) → Reinspection (4) → Completed (5)`
   - Live workstation location badges (`WS-01: Chassis`, `WS-02: Engine Mounting`, `WS-03: Cabin Harness`, `WS-04: Hydraulics`, `WS-05: Final Drive`, `WS-06: Fluid Fill & Road Test`, `WS-07: Paint Shop & PDI`).
   - Transition machines between workstations and statuses with audit remarks and supervisor signoff.

4. **Quality Gate Inspections (`/inspections`)**:
   - Record comprehensive inspection checklists with inspector names, workstation, and dates.
   - **Enforced Quality Gate Logic:**
     - Selecting **Fail** enforces a mandatory defect description and automatically marks the machine as **Rework Required**.
     - Auto-creates a linked Defect Record in the defects ledger.
     - Selecting **Pass** records clean signoff and transitions the machine forward (e.g. Completed or next stage).
   - Historical records are preserved permanently in SQLite; status changes never delete historical inspection audits.

5. **Defect & Rework Management (`/defects`)**:
   - Closed-loop lifecycle tracking: `Open → In Progress → Awaiting Reinspection → Resolved`.
   - Update corrective actions taken by rework technicians.
   - Setting status to *Awaiting Reinspection* automatically queues the machine for reinspection.
   - Direct Reinspection modal:
     - Passing reinspection resolves the defect and clears the machine as **Completed**.
     - Failing reinspection returns the defect to rework and sets the machine back to **Rework Required**.

6. **Inspection History and Reports (`/reports`)**:
   - Summary statistics: Total Inspections, Passed Inspections, Failed Inspections, Open Defects, and Quality Pass Rate %.
   - Filter by date range, machine type, and pass/fail result.
   - One-click **CSV Report Export** generating downloadable reports (`MQIST_Inspection_Report_<timestamp>.csv`).

7. **About the Project (`/about`)**:
   - Complete academic background, problem statements, objectives, and technology stack breakdown.
   - Safe SQLite database reset options (reset demo seed data while preserving user entries or performing clean restoration).

---

## 2. Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Native `fetch()` API, no Axios).
- **Backend:** Python Flask 3.1.
- **Database:** SQLite 3 (Persistent relational tables with foreign keys: `machines`, `inspections`, `defects`, `status_history`).
- **Charts:** Chart.js 4.4.
- **Icons & Typography:** Font Awesome 6, Google Fonts (Outfit & Inter).
- **Aesthetic:** Caterpillar-inspired industrial theme (Industrial Yellow, Charcoal Black, Slate, and Clean White).

---

## 3. Quick Start & Run Instructions (Windows)

### Step 1: Open Terminal in Project Directory
Open **PowerShell** or **Command Prompt** and navigate to the project directory:
```powershell
cd "c:\Users\deepi\OneDrive\Documents\CAT project\mqist"
```

### Step 2: Install Dependencies
Flask is required:
```powershell
pip install -r requirements.txt
```

### Step 3: Start the Flask Application
Run the Python application:
```powershell
python app.py
```
*(Alternatively, from the root folder, run `python run.py` or double-click `run.bat`)*

### Step 4: Open in Web Browser
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 4. Pre-Loaded Demo Data

When launched for the first time, the system automatically initializes `instance/mqist.db` and seeds:
- **10 Realistic Machines**: Including Skid Steer Loaders (Delta and Beta platforms), Backhoe Loaders (BHL 424 and 426), Wheel Loaders, and Excavators.
- **11 Inspection Records**: Real test scenarios including fastener torque checks, hydraulic relief pressure calibration, engine mount tests, and paint thickness audits.
- **4 Defect Records**: Demonstrating active rework, awaiting reinspection, and resolved defect states.

To reset or refresh the demo data at any time, click the **Reset Demo Data** button in the sidebar footer or on the About page.
