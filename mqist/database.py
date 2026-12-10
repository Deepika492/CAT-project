"""
database.py - SQLite Database Management for MQIST
Manufacturing Quality Inspection and Machine Status Tracking System
"""

import sqlite3
import os
from datetime import datetime

# Resolve database file path in the instance folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)
DB_PATH = os.path.join(INSTANCE_DIR, 'mqist.db')


def get_db_connection():
    """Returns a SQLite connection with Row factory enabled for dictionary-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initializes tables in the SQLite database and seeds demo data if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table: machines
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS machines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        machine_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        machine_type TEXT NOT NULL,
        workstation TEXT NOT NULL,
        status TEXT NOT NULL,
        registration_date TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        notes TEXT,
        is_demo INTEGER DEFAULT 0
    );
    """)

    # Table: inspections
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inspections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        inspection_id TEXT UNIQUE NOT NULL,
        machine_id TEXT NOT NULL,
        workstation TEXT NOT NULL,
        inspection_date TEXT NOT NULL,
        result TEXT NOT NULL,
        inspector_name TEXT NOT NULL,
        defect_description TEXT,
        corrective_action TEXT,
        remarks TEXT,
        created_at TEXT NOT NULL,
        is_demo INTEGER DEFAULT 0,
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id) ON DELETE CASCADE
    );
    """)

    # Table: defects
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS defects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        defect_id TEXT UNIQUE NOT NULL,
        machine_id TEXT NOT NULL,
        inspection_id TEXT,
        defect_description TEXT NOT NULL,
        date_reported TEXT NOT NULL,
        corrective_action TEXT,
        rework_status TEXT NOT NULL,
        reinspection_result TEXT DEFAULT 'Pending',
        resolved_date TEXT,
        updated_at TEXT NOT NULL,
        is_demo INTEGER DEFAULT 0,
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id) ON DELETE CASCADE
    );
    """)

    # Table: status_history
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS status_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        machine_id TEXT NOT NULL,
        previous_status TEXT,
        new_status TEXT NOT NULL,
        workstation TEXT NOT NULL,
        changed_by TEXT DEFAULT 'Quality Inspector',
        remarks TEXT,
        timestamp TEXT NOT NULL
    );
    """)

    conn.commit()

    # Check if database has machines; if not, seed realistic demo data
    cursor.execute("SELECT COUNT(*) FROM machines")
    count = cursor.fetchone()[0]
    if count == 0:
        seed_demo_data(conn)

    conn.close()


def seed_demo_data(conn=None):
    """Populates realistic manufacturing demo data for demonstration and college review."""
    should_close = False
    if conn is None:
        conn = get_db_connection()
        should_close = True

    cursor = conn.cursor()

    demo_machines = [
        ("MQ-1001", "SSL 226D3 (Delta Line A)", "Skid Steer Loader (SSL)", "WS-06: Fluid Fill & Road Test", "Completed", "2026-10-01", "2026-10-10 14:30:00", "Final road test and PDI verified without anomalies.", 1),
        ("MQ-1002", "SSL 232D3 (Delta Line B)", "Skid Steer Loader (SSL)", "WS-04: Hydraulic & Lift Arm Assembly", "In Progress", "2026-10-03", "2026-10-11 09:15:00", "Installing high-flow hydraulic auxiliary manifold.", 1),
        ("MQ-1003", "BHL 424 Backhoe (Main Assembly)", "Backhoe Loader (BHL)", "WS-07: Paint Shop & Pre-Delivery Audit", "Pending Inspection", "2026-10-04", "2026-10-12 11:20:00", "Assembled and cleaned. Awaiting final quality gate inspection.", 1),
        ("MQ-1004", "BHL 426F2 (Assembly Line 2)", "Backhoe Loader (BHL)", "WS-02: Engine & Cooling Pack Mounting", "Rework Required", "2026-10-05", "2026-10-12 15:45:00", "Fastener torque discrepancy on rear axle housing.", 1),
        ("MQ-1005", "SSL 236D3 (Beta Line)", "Skid Steer Loader (SSL)", "WS-03: Cabin & Electrical Harness", "In Progress", "2026-10-06", "2026-10-11 16:30:00", "Wiring harness routing and electronic display connection in progress.", 1),
        ("MQ-1006", "BHL 424 Backhoe (Batch 3)", "Backhoe Loader (BHL)", "WS-04: Hydraulic & Lift Arm Assembly", "Reinspection", "2026-10-07", "2026-10-12 10:00:00", "Rework on hydraulic cylinder seal completed. Queued for pressure reinspection.", 1),
        ("MQ-1007", "SSL 242D3 (Delta Line A)", "Skid Steer Loader (SSL)", "WS-07: Paint Shop & Pre-Delivery Audit", "Completed", "2026-10-02", "2026-10-09 17:00:00", "Pre-delivery inspection passed with full signoff.", 1),
        ("MQ-1008", "Wheel Loader 950GC (Heavy Line)", "Wheel Loader", "WS-01: Chassis & Frame Subassembly", "In Progress", "2026-10-08", "2026-10-12 08:30:00", "Chassis positioning and center articulation hitch setup.", 1),
        ("MQ-1009", "Hydraulic Excavator 320D", "Hydraulic Excavator", "WS-05: Wheels & Final Drive", "Pending Inspection", "2026-10-08", "2026-10-12 13:00:00", "Track motor mounting completed. Pending Quality Gate 4 audit.", 1),
        ("MQ-1010", "SSL 246D3 (Beta Line)", "Skid Steer Loader (SSL)", "WS-06: Fluid Fill & Road Test", "Completed", "2026-10-03", "2026-10-11 11:30:00", "Hydrostatic drive calibration and steering response checked.", 1)
    ]

    cursor.executemany("""
    INSERT OR REPLACE INTO machines (machine_id, name, machine_type, workstation, status, registration_date, updated_at, notes, is_demo)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, demo_machines)

    demo_inspections = [
        ("INSP-2001", "MQ-1001", "WS-06: Fluid Fill & Road Test", "2026-10-10", "Pass", "R. Suresh (Lead QA)", "", "", "All dynamic brake tests and fluid level checks meet specifications.", "2026-10-10 14:30:00", 1),
        ("INSP-2002", "MQ-1007", "WS-07: Paint Shop & Pre-Delivery Audit", "2026-10-09", "Pass", "P. Kumar (Paint Inspector)", "", "", "DFT dry film thickness verified at 120 microns. No paint runs or scratches.", "2026-10-09 17:00:00", 1),
        ("INSP-2003", "MQ-1004", "WS-02: Engine & Cooling Pack Mounting", "2026-10-11", "Fail", "M. Anitha (Assembly QA)", "Rear axle flange mounting bolts under-torqued (measured 180 Nm vs specified 240 Nm).", "Retorque with calibrated torque wrench and mark with yellow inspection lacquer.", "Immediate rework ordered to avoid frame vibration.", "2026-10-11 11:00:00", 1),
        ("INSP-2004", "MQ-1006", "WS-04: Hydraulic & Lift Arm Assembly", "2026-10-11", "Fail", "R. Suresh (Lead QA)", "Hydraulic fluid weep observed at bucket tilt cylinder o-ring fitting during 210 bar test.", "Replace O-ring seal, re-torque fitting, and perform dry wipe pressure test.", "Leakage observed during max pressure relief holding test.", "2026-10-11 14:15:00", 1),
        ("INSP-2005", "MQ-1010", "WS-06: Fluid Fill & Road Test", "2026-10-11", "Pass", "K. Vikram (Testing Eng)", "", "", "Hydrostatic transmission neutral creep zeroed out accurately.", "2026-10-11 11:30:00", 1),
        ("INSP-2006", "MQ-1001", "WS-01: Chassis & Frame Subassembly", "2026-10-02", "Pass", "S. Ramesh (QA Inspector)", "", "", "Frame geometry and weld penetration audit 100% compliant.", "2026-10-02 10:00:00", 1),
        ("INSP-2007", "MQ-1005", "WS-02: Engine & Cooling Pack Mounting", "2026-10-07", "Pass", "M. Anitha (Assembly QA)", "", "", "Engine vibration isolation mounts torqued and locked properly.", "2026-10-07 15:00:00", 1),
        ("INSP-2008", "MQ-1003", "WS-04: Hydraulic & Lift Arm Assembly", "2026-10-09", "Pass", "R. Suresh (Lead QA)", "", "", "Boom swing cylinder valve blocks calibrated to factory pressure.", "2026-10-09 16:30:00", 1),
        ("INSP-2009", "MQ-1002", "WS-03: Cabin & Electrical Harness", "2026-10-08", "Fail", "E. Balaji (Electrical QA)", "Cabin lighting harness pin loose in connector J2 leading to intermittent backlight.", "Re-crimp pin socket and secure locking tab in connector body.", "Defect caught early before hydraulic console closing.", "2026-10-08 12:45:00", 1),
        ("INSP-2010", "MQ-1008", "WS-01: Chassis & Frame Subassembly", "2026-10-10", "Pass", "S. Ramesh (QA Inspector)", "", "", "Hitch pin bore concentricity checked using dial gauge. Tolerance within 0.05 mm.", "2026-10-10 13:00:00", 1),
        ("INSP-2011", "MQ-1009", "WS-03: Cabin & Electrical Harness", "2026-10-11", "Pass", "E. Balaji (Electrical QA)", "", "", "ECU CAN-bus network health scan clear with zero DTC diagnostic fault codes.", "2026-10-11 10:30:00", 1)
    ]

    cursor.executemany("""
    INSERT OR REPLACE INTO inspections (inspection_id, machine_id, workstation, inspection_date, result, inspector_name, defect_description, corrective_action, remarks, created_at, is_demo)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, demo_inspections)

    demo_defects = [
        ("DEF-3001", "MQ-1004", "INSP-2003", "Rear axle flange mounting bolts under-torqued (measured 180 Nm vs specified 240 Nm).", "2026-10-11", "Retorque with calibrated torque wrench and mark with yellow inspection lacquer.", "In Progress", "Pending", None, "2026-10-11 11:00:00", 1),
        ("DEF-3002", "MQ-1006", "INSP-2004", "Hydraulic fluid weep observed at bucket tilt cylinder o-ring fitting during 210 bar test.", "2026-10-11", "Replace O-ring seal, re-torque fitting, and perform dry wipe pressure test.", "Awaiting Reinspection", "Pending", None, "2026-10-11 14:15:00", 1),
        ("DEF-3003", "MQ-1002", "INSP-2009", "Cabin lighting harness pin loose in connector J2 leading to intermittent backlight.", "2026-10-08", "Re-crimp pin socket and secure locking tab in connector body.", "Resolved", "Pass", "2026-10-09", "2026-10-09 09:30:00", 1),
        ("DEF-3004", "MQ-1004", "INSP-2003", "Engine coolant hose clamp misalignment causing minor weeping at radiator inlet.", "2026-10-10", "Reposition clamp behind hose barb bead and torque constant-tension clamp to 5.5 Nm.", "Open", "Pending", None, "2026-10-10 16:00:00", 1)
    ]

    cursor.executemany("""
    INSERT OR REPLACE INTO defects (defect_id, machine_id, inspection_id, defect_description, date_reported, corrective_action, rework_status, reinspection_result, resolved_date, updated_at, is_demo)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, demo_defects)

    # Status History sample records
    demo_history = [
        ("MQ-1001", "Pending Inspection", "Completed", "WS-06: Fluid Fill & Road Test", "R. Suresh (Lead QA)", "Passed comprehensive road test and safety audit", "2026-10-10 14:30:00"),
        ("MQ-1004", "In Progress", "Rework Required", "WS-02: Engine & Cooling Pack Mounting", "M. Anitha (Assembly QA)", "Failed torque inspection on rear axle fasteners", "2026-10-11 11:00:00"),
        ("MQ-1006", "Rework Required", "Reinspection", "WS-04: Hydraulic & Lift Arm Assembly", "K. Raman (Shop Supervisor)", "Hydraulic cylinder seal replaced, ready for pressure reinspection", "2026-10-12 10:00:00"),
        ("MQ-1003", "In Progress", "Pending Inspection", "WS-07: Paint Shop & Pre-Delivery Audit", "Assembly Line 1 Lead", "Ready for final pre-delivery inspection gate", "2026-10-12 11:20:00")
    ]

    cursor.executemany("""
    INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, demo_history)

    conn.commit()
    if should_close:
        conn.close()


def reset_demo_data(keep_user_data=False):
    """
    Resets the database.
    If keep_user_data is True, it removes only records marked with is_demo=1 and re-seeds.
    If keep_user_data is False, it purges all records and restores fresh demo seed data.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    if keep_user_data:
        cursor.execute("DELETE FROM status_history WHERE machine_id IN (SELECT machine_id FROM machines WHERE is_demo = 1)")
        cursor.execute("DELETE FROM defects WHERE is_demo = 1")
        cursor.execute("DELETE FROM inspections WHERE is_demo = 1")
        cursor.execute("DELETE FROM machines WHERE is_demo = 1")
    else:
        cursor.execute("DELETE FROM status_history")
        cursor.execute("DELETE FROM defects")
        cursor.execute("DELETE FROM inspections")
        cursor.execute("DELETE FROM machines")

    conn.commit()
    seed_demo_data(conn)
    conn.close()
    return True


def get_next_machine_id():
    """Generates the next sequential Machine ID in format MQ-1001, MQ-1002, etc."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT machine_id FROM machines WHERE machine_id LIKE 'MQ-%'")
    rows = cursor.fetchall()
    conn.close()

    max_num = 1000
    for row in rows:
        val = row['machine_id']
        parts = val.split('-')
        if len(parts) == 2 and parts[1].isdigit():
            num = int(parts[1])
            if num > max_num:
                max_num = num
    return f"MQ-{max_num + 1}"


def get_next_inspection_id():
    """Generates the next sequential Inspection ID in format INSP-2001, etc."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT inspection_id FROM inspections WHERE inspection_id LIKE 'INSP-%'")
    rows = cursor.fetchall()
    conn.close()

    max_num = 2000
    for row in rows:
        val = row['inspection_id']
        parts = val.split('-')
        if len(parts) == 2 and parts[1].isdigit():
            num = int(parts[1])
            if num > max_num:
                max_num = num
    return f"INSP-{max_num + 1}"


def get_next_defect_id():
    """Generates the next sequential Defect ID in format DEF-3001, etc."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT defect_id FROM defects WHERE defect_id LIKE 'DEF-%'")
    rows = cursor.fetchall()
    conn.close()

    max_num = 3000
    for row in rows:
        val = row['defect_id']
        parts = val.split('-')
        if len(parts) == 2 and parts[1].isdigit():
            num = int(parts[1])
            if num > max_num:
                max_num = num
    return f"DEF-{max_num + 1}"
