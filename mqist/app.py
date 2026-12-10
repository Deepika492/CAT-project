"""
app.py - Main Flask Application for MQIST
Manufacturing Quality Inspection and Machine Status Tracking System
"""

import os
import io
import csv
from datetime import datetime
from flask import Flask, render_template, request, jsonify, Response, send_file
import database

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mqist-academic-project-secret-key-2026'

# Ensure database tables exist upon startup
with app.app_context():
    database.init_db()


# -----------------------------------------------------------------------------
# Frontend Page Routes
# -----------------------------------------------------------------------------

@app.route('/')
def dashboard_page():
    return render_template('dashboard.html', active_page='dashboard')

@app.route('/machines')
def machines_page():
    return render_template('machines.html', active_page='machines')

@app.route('/tracking')
def tracking_page():
    return render_template('tracking.html', active_page='tracking')

@app.route('/inspections')
def inspections_page():
    return render_template('inspections.html', active_page='inspections')

@app.route('/defects')
def defects_page():
    return render_template('defects.html', active_page='defects')

@app.route('/reports')
def reports_page():
    return render_template('reports.html', active_page='reports')

@app.route('/about')
def about_page():
    return render_template('about.html', active_page='about')


# -----------------------------------------------------------------------------
# API: Dashboard Statistics
# -----------------------------------------------------------------------------

@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    conn = database.get_db_connection()
    cursor = conn.cursor()

    # Machine summary counts
    cursor.execute("SELECT COUNT(*) FROM machines")
    total_machines = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM machines WHERE status = 'In Progress'")
    in_progress = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM machines WHERE status = 'Pending Inspection'")
    pending_inspection = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM machines WHERE status = 'Rework Required'")
    rework_required = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM machines WHERE status = 'Reinspection'")
    reinspection = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM machines WHERE status = 'Completed'")
    completed = cursor.fetchone()[0]

    # Status distribution for charts
    status_distribution = {
        "In Progress": in_progress,
        "Pending Inspection": pending_inspection,
        "Rework Required": rework_required,
        "Reinspection": reinspection,
        "Completed": completed
    }

    # Machine types breakdown
    cursor.execute("SELECT machine_type, COUNT(*) as count FROM machines GROUP BY machine_type")
    type_rows = cursor.fetchall()
    type_distribution = {row['machine_type']: row['count'] for row in type_rows}

    # Inspection pass vs fail
    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result = 'Pass'")
    inspections_pass = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result = 'Fail'")
    inspections_fail = cursor.fetchone()[0]

    total_inspections = inspections_pass + inspections_fail
    pass_rate = round((inspections_pass / total_inspections * 100), 1) if total_inspections > 0 else 0.0

    # Defect metrics
    cursor.execute("SELECT COUNT(*) FROM defects WHERE rework_status IN ('Open', 'In Progress', 'Awaiting Reinspection')")
    open_defects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM defects WHERE rework_status = 'Resolved'")
    resolved_defects = cursor.fetchone()[0]

    # Recent inspections with machine names
    cursor.execute("""
        SELECT i.*, m.name as machine_name, m.machine_type
        FROM inspections i
        LEFT JOIN machines m ON i.machine_id = m.machine_id
        ORDER BY i.created_at DESC
        LIMIT 6
    """)
    recent_inspections = [dict(row) for row in cursor.fetchall()]

    # Recently updated machines
    cursor.execute("""
        SELECT * FROM machines
        ORDER BY updated_at DESC
        LIMIT 5
    """)
    recent_machines = [dict(row) for row in cursor.fetchall()]

    # Pending inspection machines
    cursor.execute("""
        SELECT * FROM machines
        WHERE status IN ('Pending Inspection', 'Reinspection')
        ORDER BY updated_at DESC
    """)
    pending_machines = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return jsonify({
        "total_machines": total_machines,
        "in_progress": in_progress,
        "pending_inspection": pending_inspection,
        "rework_required": rework_required,
        "reinspection": reinspection,
        "completed": completed,
        "status_distribution": status_distribution,
        "type_distribution": type_distribution,
        "total_inspections": total_inspections,
        "inspections_pass": inspections_pass,
        "inspections_fail": inspections_fail,
        "pass_rate": pass_rate,
        "open_defects": open_defects,
        "resolved_defects": resolved_defects,
        "recent_inspections": recent_inspections,
        "recent_machines": recent_machines,
        "pending_machines": pending_machines
    })


# -----------------------------------------------------------------------------
# API: Machines Management
# -----------------------------------------------------------------------------

@app.route('/api/machines', methods=['GET'])
def list_machines():
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '').strip()
    machine_type = request.args.get('type', '').strip()

    conn = database.get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM machines WHERE 1=1"
    params = []

    if search:
        query += " AND (machine_id LIKE ? OR name LIKE ? OR notes LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard])

    if status and status != 'All':
        query += " AND status = ?"
        params.append(status)

    if machine_type and machine_type != 'All':
        query += " AND machine_type = ?"
        params.append(machine_type)

    query += " ORDER BY updated_at DESC"

    cursor.execute(query, params)
    machines = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return jsonify(machines)


@app.route('/api/machines/next-id', methods=['GET'])
def next_machine_id():
    new_id = database.get_next_machine_id()
    return jsonify({"next_id": new_id})


@app.route('/api/machines/<machine_id>', methods=['GET'])
def get_machine(machine_id):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (machine_id,))
    machine = cursor.fetchone()

    if not machine:
        conn.close()
        return jsonify({"error": f"Machine {machine_id} not found"}), 404

    machine_data = dict(machine)

    # Fetch inspections for this machine
    cursor.execute("""
        SELECT * FROM inspections
        WHERE machine_id = ?
        ORDER BY created_at DESC
    """, (machine_id,))
    machine_data['inspections'] = [dict(row) for row in cursor.fetchall()]

    # Fetch defects for this machine
    cursor.execute("""
        SELECT * FROM defects
        WHERE machine_id = ?
        ORDER BY updated_at DESC
    """, (machine_id,))
    machine_data['defects'] = [dict(row) for row in cursor.fetchall()]

    # Fetch status history for this machine
    cursor.execute("""
        SELECT * FROM status_history
        WHERE machine_id = ?
        ORDER BY timestamp DESC
    """, (machine_id,))
    machine_data['status_history'] = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return jsonify(machine_data)


@app.route('/api/machines', methods=['POST'])
def create_machine():
    data = request.get_json() or {}

    machine_id = data.get('machine_id', '').strip()
    name = data.get('name', '').strip()
    machine_type = data.get('machine_type', '').strip()
    workstation = data.get('workstation', '').strip()
    status = data.get('status', 'In Progress').strip()
    notes = data.get('notes', '').strip()
    registration_date = data.get('registration_date', '').strip() or datetime.now().strftime('%Y-%m-%d')
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if not name:
        return jsonify({"error": "Machine name is required."}), 400
    if not machine_type:
        return jsonify({"error": "Machine type is required."}), 400
    if not workstation:
        return jsonify({"error": "Workstation is required."}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    # Auto-generate ID if omitted
    if not machine_id:
        machine_id = database.get_next_machine_id()
    else:
        # Check uniqueness
        cursor.execute("SELECT id FROM machines WHERE machine_id = ?", (machine_id,))
        if cursor.fetchone():
            conn.close()
            return jsonify({"error": f"Machine ID '{machine_id}' is already registered."}), 409

    cursor.execute("""
        INSERT INTO machines (machine_id, name, machine_type, workstation, status, registration_date, updated_at, notes, is_demo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
    """, (machine_id, name, machine_type, workstation, status, registration_date, now_str, notes))

    # Add initial status history entry
    cursor.execute("""
        INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
        VALUES (?, NULL, ?, ?, 'Production System', 'Initial machine registration', ?)
    """, (machine_id, status, workstation, now_str))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Machine {machine_id} registered successfully.",
        "machine_id": machine_id
    }), 201


@app.route('/api/machines/<machine_id>', methods=['PUT'])
def update_machine(machine_id):
    data = request.get_json() or {}

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (machine_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": f"Machine {machine_id} not found."}), 404

    name = data.get('name', existing['name']).strip()
    machine_type = data.get('machine_type', existing['machine_type']).strip()
    workstation = data.get('workstation', existing['workstation']).strip()
    new_status = data.get('status', existing['status']).strip()
    notes = data.get('notes', existing['notes']).strip()
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if not name or not machine_type or not workstation or not new_status:
        conn.close()
        return jsonify({"error": "Machine name, type, workstation, and status are required."}), 400

    # If status or workstation changed, record audit trail
    if new_status != existing['status'] or workstation != existing['workstation']:
        cursor.execute("""
            INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            machine_id,
            existing['status'],
            new_status,
            workstation,
            data.get('changed_by', 'Operator'),
            data.get('remarks', 'Updated via Machine Management'),
            now_str
        ))

    cursor.execute("""
        UPDATE machines
        SET name = ?, machine_type = ?, workstation = ?, status = ?, notes = ?, updated_at = ?
        WHERE machine_id = ?
    """, (name, machine_type, workstation, new_status, notes, now_str, machine_id))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Machine {machine_id} updated successfully."
    })


@app.route('/api/machines/<machine_id>', methods=['DELETE'])
def delete_machine(machine_id):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM machines WHERE machine_id = ?", (machine_id,))
    if not cursor.fetchone():
        conn.close()
        return jsonify({"error": f"Machine {machine_id} not found."}), 404

    # Delete related records
    cursor.execute("DELETE FROM status_history WHERE machine_id = ?", (machine_id,))
    cursor.execute("DELETE FROM defects WHERE machine_id = ?", (machine_id,))
    cursor.execute("DELETE FROM inspections WHERE machine_id = ?", (machine_id,))
    cursor.execute("DELETE FROM machines WHERE machine_id = ?", (machine_id,))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Machine {machine_id} and associated records deleted successfully."
    })


@app.route('/api/machines/<machine_id>/status', methods=['POST'])
def update_machine_status(machine_id):
    data = request.get_json() or {}

    new_status = data.get('status', '').strip()
    workstation = data.get('workstation', '').strip()
    changed_by = data.get('changed_by', 'Line Supervisor').strip()
    remarks = data.get('remarks', '').strip()

    valid_statuses = ['In Progress', 'Pending Inspection', 'Rework Required', 'Reinspection', 'Completed']
    if new_status not in valid_statuses:
        return jsonify({"error": f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}"}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (machine_id,))
    machine = cursor.fetchone()
    if not machine:
        conn.close()
        return jsonify({"error": f"Machine {machine_id} not found."}), 404

    target_ws = workstation if workstation else machine['workstation']
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute("""
        UPDATE machines
        SET status = ?, workstation = ?, updated_at = ?
        WHERE machine_id = ?
    """, (new_status, target_ws, now_str, machine_id))

    cursor.execute("""
        INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (machine_id, machine['status'], new_status, target_ws, changed_by, remarks, now_str))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Status for machine {machine_id} updated to '{new_status}' successfully."
    })


# -----------------------------------------------------------------------------
# API: Quality Inspections
# -----------------------------------------------------------------------------

@app.route('/api/inspections', methods=['GET'])
def list_inspections():
    search = request.args.get('search', '').strip()
    machine_id = request.args.get('machine_id', '').strip()
    result = request.args.get('result', '').strip()
    from_date = request.args.get('from_date', '').strip()
    to_date = request.args.get('to_date', '').strip()

    conn = database.get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT i.*, m.name as machine_name, m.machine_type
        FROM inspections i
        LEFT JOIN machines m ON i.machine_id = m.machine_id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (i.inspection_id LIKE ? OR i.machine_id LIKE ? OR m.name LIKE ? OR i.inspector_name LIKE ? OR i.remarks LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard, wildcard, wildcard])

    if machine_id and machine_id != 'All':
        query += " AND i.machine_id = ?"
        params.append(machine_id)

    if result and result != 'All':
        query += " AND i.result = ?"
        params.append(result)

    if from_date:
        query += " AND i.inspection_date >= ?"
        params.append(from_date)

    if to_date:
        query += " AND i.inspection_date <= ?"
        params.append(to_date)

    query += " ORDER BY i.created_at DESC"

    cursor.execute(query, params)
    inspections = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return jsonify(inspections)


@app.route('/api/inspections/<inspection_id>', methods=['GET'])
def get_inspection(inspection_id):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT i.*, m.name as machine_name, m.machine_type
        FROM inspections i
        LEFT JOIN machines m ON i.machine_id = m.machine_id
        WHERE i.inspection_id = ?
    """, (inspection_id,))
    inspection = cursor.fetchone()

    if not inspection:
        conn.close()
        return jsonify({"error": f"Inspection {inspection_id} not found."}), 404

    data = dict(inspection)

    # Check if a defect is linked to this inspection
    cursor.execute("SELECT * FROM defects WHERE inspection_id = ?", (inspection_id,))
    defect = cursor.fetchone()
    if defect:
        data['defect'] = dict(defect)

    conn.close()
    return jsonify(data)


@app.route('/api/inspections', methods=['POST'])
def record_inspection():
    data = request.get_json() or {}

    machine_id = data.get('machine_id', '').strip()
    workstation = data.get('workstation', '').strip()
    inspection_date = data.get('inspection_date', '').strip() or datetime.now().strftime('%Y-%m-%d')
    result = data.get('result', '').strip()
    inspector_name = data.get('inspector_name', '').strip()
    defect_description = data.get('defect_description', '').strip()
    corrective_action = data.get('corrective_action', '').strip()
    remarks = data.get('remarks', '').strip()
    post_pass_status = data.get('post_pass_status', 'Completed').strip()

    # Validations
    if not machine_id:
        return jsonify({"error": "Please select a machine."}), 400
    if not workstation:
        return jsonify({"error": "Workstation is required."}), 400
    if result not in ['Pass', 'Fail']:
        return jsonify({"error": "Inspection result must be either 'Pass' or 'Fail'."}), 400
    if not inspector_name:
        return jsonify({"error": "Inspector name is required."}), 400

    # Business rule: If Fail, require defect description
    if result == 'Fail' and not defect_description:
        return jsonify({"error": "Defect description is mandatory when the inspection fails."}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    # Verify machine exists
    cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (machine_id,))
    machine = cursor.fetchone()
    if not machine:
        conn.close()
        return jsonify({"error": f"Machine {machine_id} does not exist."}), 404

    inspection_id = database.get_next_inspection_id()
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute("""
        INSERT INTO inspections (
            inspection_id, machine_id, workstation, inspection_date, result,
            inspector_name, defect_description, corrective_action, remarks, created_at, is_demo
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
    """, (
        inspection_id, machine_id, workstation, inspection_date, result,
        inspector_name, defect_description, corrective_action, remarks, now_str
    ))

    defect_id = None
    if result == 'Fail':
        # Mark machine status as 'Rework Required'
        new_status = 'Rework Required'
        cursor.execute("""
            UPDATE machines
            SET status = ?, workstation = ?, updated_at = ?
            WHERE machine_id = ?
        """, (new_status, workstation, now_str, machine_id))

        # Create defect record
        defect_id = database.get_next_defect_id()
        cursor.execute("""
            INSERT INTO defects (
                defect_id, machine_id, inspection_id, defect_description, date_reported,
                corrective_action, rework_status, reinspection_result, updated_at, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, 'Open', 'Pending', ?, 0)
        """, (defect_id, machine_id, inspection_id, defect_description, inspection_date, corrective_action, now_str))

        # Audit trail
        cursor.execute("""
            INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            machine_id, machine['status'], new_status, workstation, inspector_name,
            f"Failed Quality Gate Inspection ({inspection_id}): {defect_description}", now_str
        ))
    else:
        # Result is Pass -> Update machine status accordingly
        # If user explicitly chooses post_pass_status ('Completed' or 'In Progress')
        new_status = post_pass_status if post_pass_status in ['Completed', 'In Progress', 'Pending Inspection'] else 'Completed'
        cursor.execute("""
            UPDATE machines
            SET status = ?, workstation = ?, updated_at = ?
            WHERE machine_id = ?
        """, (new_status, workstation, now_str, machine_id))

        cursor.execute("""
            INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            machine_id, machine['status'], new_status, workstation, inspector_name,
            f"Passed Quality Gate Inspection ({inspection_id})", now_str
        ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Inspection {inspection_id} recorded successfully with result: {result}.",
        "inspection_id": inspection_id,
        "defect_id": defect_id,
        "new_machine_status": new_status
    }), 201


# -----------------------------------------------------------------------------
# API: Defect and Rework Management
# -----------------------------------------------------------------------------

@app.route('/api/defects', methods=['GET'])
def list_defects():
    search = request.args.get('search', '').strip()
    machine_id = request.args.get('machine_id', '').strip()
    rework_status = request.args.get('rework_status', '').strip()

    conn = database.get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT d.*, m.name as machine_name, m.machine_type, m.workstation as current_workstation
        FROM defects d
        LEFT JOIN machines m ON d.machine_id = m.machine_id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (d.defect_id LIKE ? OR d.machine_id LIKE ? OR m.name LIKE ? OR d.defect_description LIKE ? OR d.corrective_action LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard, wildcard, wildcard])

    if machine_id and machine_id != 'All':
        query += " AND d.machine_id = ?"
        params.append(machine_id)

    if rework_status and rework_status != 'All':
        query += " AND d.rework_status = ?"
        params.append(rework_status)

    query += " ORDER BY d.updated_at DESC"

    cursor.execute(query, params)
    defects = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return jsonify(defects)


@app.route('/api/defects/<defect_id>', methods=['GET'])
def get_defect(defect_id):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT d.*, m.name as machine_name, m.machine_type, m.workstation as current_workstation
        FROM defects d
        LEFT JOIN machines m ON d.machine_id = m.machine_id
        WHERE d.defect_id = ?
    """, (defect_id,))
    defect = cursor.fetchone()

    if not defect:
        conn.close()
        return jsonify({"error": f"Defect {defect_id} not found."}), 404

    data = dict(defect)

    # Attach originating inspection details
    if defect['inspection_id']:
        cursor.execute("SELECT * FROM inspections WHERE inspection_id = ?", (defect['inspection_id'],))
        insp = cursor.fetchone()
        if insp:
            data['inspection'] = dict(insp)

    conn.close()
    return jsonify(data)


@app.route('/api/defects/<defect_id>', methods=['PUT'])
def update_defect(defect_id):
    data = request.get_json() or {}

    corrective_action = data.get('corrective_action', '').strip()
    rework_status = data.get('rework_status', '').strip()

    valid_statuses = ['Open', 'In Progress', 'Awaiting Reinspection', 'Resolved']
    if rework_status not in valid_statuses:
        return jsonify({"error": f"Invalid rework status '{rework_status}'. Allowed: {', '.join(valid_statuses)}"}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM defects WHERE defect_id = ?", (defect_id,))
    defect = cursor.fetchone()
    if not defect:
        conn.close()
        return jsonify({"error": f"Defect {defect_id} not found."}), 404

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    resolved_date = defect['resolved_date']
    if rework_status == 'Resolved' and not resolved_date:
        resolved_date = datetime.now().strftime('%Y-%m-%d')

    cursor.execute("""
        UPDATE defects
        SET corrective_action = ?, rework_status = ?, resolved_date = ?, updated_at = ?
        WHERE defect_id = ?
    """, (corrective_action, rework_status, resolved_date, now_str, defect_id))

    # If status transitioned to 'Awaiting Reinspection', update machine to 'Reinspection'
    if rework_status == 'Awaiting Reinspection':
        cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (defect['machine_id'],))
        machine = cursor.fetchone()
        if machine:
            cursor.execute("""
                UPDATE machines
                SET status = 'Reinspection', updated_at = ?
                WHERE machine_id = ?
            """, (now_str, defect['machine_id']))

            cursor.execute("""
                INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
                VALUES (?, ?, 'Reinspection', ?, 'Rework Technician', ?, ?)
            """, (defect['machine_id'], machine['status'], machine['workstation'], f"Rework completed for Defect {defect_id}. Ready for reinspection.", now_str))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Defect {defect_id} updated successfully to status '{rework_status}'."
    })


@app.route('/api/defects/<defect_id>/reinspect', methods=['POST'])
def record_reinspection(defect_id):
    data = request.get_json() or {}

    reinspection_result = data.get('reinspection_result', '').strip()
    inspector_name = data.get('inspector_name', '').strip()
    remarks = data.get('remarks', '').strip()
    target_machine_status = data.get('target_machine_status', 'Completed').strip()

    if reinspection_result not in ['Pass', 'Fail']:
        return jsonify({"error": "Reinspection result must be 'Pass' or 'Fail'."}), 400
    if not inspector_name:
        return jsonify({"error": "Inspector name is required."}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM defects WHERE defect_id = ?", (defect_id,))
    defect = cursor.fetchone()
    if not defect:
        conn.close()
        return jsonify({"error": f"Defect {defect_id} not found."}), 404

    machine_id = defect['machine_id']
    cursor.execute("SELECT * FROM machines WHERE machine_id = ?", (machine_id,))
    machine = cursor.fetchone()

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    today_str = datetime.now().strftime('%Y-%m-%d')
    new_insp_id = database.get_next_inspection_id()

    # Create new inspection record for the reinspection
    cursor.execute("""
        INSERT INTO inspections (
            inspection_id, machine_id, workstation, inspection_date, result,
            inspector_name, defect_description, corrective_action, remarks, created_at, is_demo
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
    """, (
        new_insp_id, machine_id, machine['workstation'] if machine else 'Quality Gate', today_str,
        reinspection_result, inspector_name,
        defect['defect_description'] if reinspection_result == 'Fail' else '',
        defect['corrective_action'],
        f"Reinspection for Defect {defect_id}. Remarks: {remarks}", now_str
    ))

    if reinspection_result == 'Pass':
        # Defect marked Resolved
        cursor.execute("""
            UPDATE defects
            SET rework_status = 'Resolved', reinspection_result = 'Pass', resolved_date = ?, updated_at = ?
            WHERE defect_id = ?
        """, (today_str, now_str, defect_id))

        # Check if machine has any other unresolved defects
        cursor.execute("""
            SELECT COUNT(*) FROM defects
            WHERE machine_id = ? AND rework_status != 'Resolved' AND defect_id != ?
        """, (machine_id, defect_id))
        other_open = cursor.fetchone()[0]

        new_status = target_machine_status if other_open == 0 else 'Rework Required'
        cursor.execute("""
            UPDATE machines
            SET status = ?, updated_at = ?
            WHERE machine_id = ?
        """, (new_status, now_str, machine_id))

        cursor.execute("""
            INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            machine_id, machine['status'], new_status, machine['workstation'], inspector_name,
            f"Reinspection passed for {defect_id} (Recorded under {new_insp_id})", now_str
        ))

        message = f"Reinspection PASSED. Defect {defect_id} is Resolved, and machine {machine_id} status updated to '{new_status}'."
    else:
        # Reinspection Failed -> Keep defect Open or In Progress, machine returns to Rework Required
        cursor.execute("""
            UPDATE defects
            SET rework_status = 'In Progress', reinspection_result = 'Fail', updated_at = ?
            WHERE defect_id = ?
        """, (now_str, defect_id))

        new_status = 'Rework Required'
        cursor.execute("""
            UPDATE machines
            SET status = ?, updated_at = ?
            WHERE machine_id = ?
        """, (new_status, now_str, machine_id))

        cursor.execute("""
            INSERT INTO status_history (machine_id, previous_status, new_status, workstation, changed_by, remarks, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            machine_id, machine['status'], new_status, machine['workstation'], inspector_name,
            f"Reinspection FAILED for {defect_id}. Returned to Rework Required.", now_str
        ))

        message = f"Reinspection FAILED. Defect {defect_id} remains active, and machine {machine_id} returned to 'Rework Required'."

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": message,
        "inspection_id": new_insp_id,
        "defect_id": defect_id,
        "result": reinspection_result
    })


# -----------------------------------------------------------------------------
# API: Reports and CSV Export
# -----------------------------------------------------------------------------

@app.route('/api/reports/summary', methods=['GET'])
def get_reports_summary():
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM inspections")
    total_inspections = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result = 'Pass'")
    passed_inspections = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result = 'Fail'")
    failed_inspections = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM defects WHERE rework_status IN ('Open', 'In Progress', 'Awaiting Reinspection')")
    open_defects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM defects WHERE rework_status = 'Resolved'")
    resolved_defects = cursor.fetchone()[0]

    pass_rate = round((passed_inspections / total_inspections * 100), 1) if total_inspections > 0 else 0.0

    conn.close()

    return jsonify({
        "total_inspections": total_inspections,
        "passed_inspections": passed_inspections,
        "failed_inspections": failed_inspections,
        "open_defects": open_defects,
        "resolved_defects": resolved_defects,
        "pass_rate": pass_rate
    })


@app.route('/api/reports/export-csv', methods=['GET'])
def export_reports_csv():
    result_filter = request.args.get('result', '').strip()
    machine_type_filter = request.args.get('machine_type', '').strip()
    from_date = request.args.get('from_date', '').strip()
    to_date = request.args.get('to_date', '').strip()

    conn = database.get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT i.inspection_id, i.machine_id, m.name as machine_name, m.machine_type,
               i.workstation, i.inspection_date, i.result, i.inspector_name,
               i.defect_description, i.corrective_action, i.remarks, i.created_at
        FROM inspections i
        LEFT JOIN machines m ON i.machine_id = m.machine_id
        WHERE 1=1
    """
    params = []

    if result_filter and result_filter != 'All':
        query += " AND i.result = ?"
        params.append(result_filter)

    if machine_type_filter and machine_type_filter != 'All':
        query += " AND m.machine_type = ?"
        params.append(machine_type_filter)

    if from_date:
        query += " AND i.inspection_date >= ?"
        params.append(from_date)

    if to_date:
        query += " AND i.inspection_date <= ?"
        params.append(to_date)

    query += " ORDER BY i.inspection_date DESC, i.created_at DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    # Generate CSV in-memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Inspection ID", "Machine ID", "Machine Name", "Machine Type",
        "Workstation", "Inspection Date", "Result", "Inspector Name",
        "Defect Description", "Corrective Action", "Remarks", "Timestamp"
    ])

    for r in rows:
        writer.writerow([
            r['inspection_id'],
            r['machine_id'],
            r['machine_name'] or '',
            r['machine_type'] or '',
            r['workstation'],
            r['inspection_date'],
            r['result'],
            r['inspector_name'],
            r['defect_description'] or '',
            r['corrective_action'] or '',
            r['remarks'] or '',
            r['created_at']
        ])

    csv_data = output.getvalue()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"MQIST_Inspection_Report_{timestamp}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )


# -----------------------------------------------------------------------------
# API: Reset Demo Data
# -----------------------------------------------------------------------------

@app.route('/api/demo/reset', methods=['POST'])
def reset_demo():
    data = request.get_json() or {}
    keep_user_data = bool(data.get('keep_user_data', False))
    database.reset_demo_data(keep_user_data=keep_user_data)
    mode = "demo data reloaded (user data preserved)" if keep_user_data else "full system reset to baseline demo data"
    return jsonify({
        "success": True,
        "message": f"Successfully performed {mode}."
    })


# -----------------------------------------------------------------------------
# Error Handlers
# -----------------------------------------------------------------------------

@app.errorhandler(404)
def not_found_error(e):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Endpoint not found"}), 404
    return render_template('base.html', active_page='404', content_title='Page Not Found'), 404

@app.errorhandler(500)
def internal_error(e):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Internal server error occurred"}), 500
    return render_template('base.html', active_page='500', content_title='Internal Server Error'), 500


if __name__ == '__main__':
    print("=" * 60)
    print("MQIST: Manufacturing Quality Inspection and Machine Status Tracking System")
    print("Starting Flask local development server at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host='127.0.0.1', port=5000, debug=True)
