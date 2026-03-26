from flask import Flask, render_template, request, redirect, session, jsonify, send_file, url_for
import sqlite3
from datetime import datetime
import csv, io
import os

# 🔹 IMPORT CORE LOGIC
from services import (
    get_bin_color,
    validate_waste,
    calculate_risk,
    generate_task_details,
    generate_alerts,
    calculate_compliance,
    detect_trend
)

# 🔹 IMPORT UTILS
from utils.decorators import login_required, admin_required
from utils.validators import validate_waste_input
from utils.helpers import format_datetime

app = Flask(__name__)
app.secret_key = "secret123"
app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# Global storage for demo (replace with a proper database)
complaints = []
complaint_id_counter = 1

# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect('waste.db')


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS waste (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        waste_type TEXT,
        quantity INTEGER,
        source TEXT,
        location TEXT,
        bin_color TEXT,
        status TEXT,
        date TEXT,
        handled_by TEXT,
        risk_level TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        waste_id INTEGER,
        assigned_to TEXT,
        priority TEXT,
        deadline TEXT,
        status TEXT
    )''')

    # ---------- COMPLAINTS TABLE ----------
    def init_complaints():
        conn = get_db()
        c = conn.cursor()

        c.execute('''
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waste_id INTEGER,
                issue TEXT,
                description TEXT,
                status TEXT,
                created_by TEXT,
                created_at TEXT
            )
        ''')

        conn.commit()
        conn.close()

    init_complaints()
    conn.commit()
    conn.close()


init_db()


# ---------- USERS ----------
users = {
    "admin": {"password": "admin", "role": "admin"},
    "staff": {"password": "staff", "role": "staff"}
}


# ---------- AUTH ----------
@app.route('/', methods=['GET', 'POST'])
def login():
    error = None

    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']

        if user in users and users[user]['password'] == pwd:
            session['user'] = user
            session['role'] = users[user]['role']
            return redirect('/dashboard')
        else:
            error = True

    return render_template('login.html', error=error)


# ---------- ADMIN DASHBOARD ----------
@app.route('/admin')
@login_required
@admin_required
def admin():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM waste")
    rows = c.fetchall()

    total = len(rows)
    pending = len([r for r in rows if r[6] != "Disposed"])
    high_risk = len([r for r in rows if r[9] in ["High", "Critical"]])

    c.execute("SELECT COUNT(*) FROM tasks WHERE status!='Completed'")
    active_tasks = c.fetchone()[0]

    # 🔥 SMART METRICS
    compliance = calculate_compliance(rows)
    trend = detect_trend(rows)

    conn.close()

    return render_template('admin.html',
                           total=total,
                           pending=pending,
                           high_risk=high_risk,
                           active_tasks=active_tasks,
                           compliance=compliance,
                           trend=trend)


# ---------- ADD WASTE ----------
@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':

        waste_type = request.form['waste_type']
        quantity = int(request.form['quantity'])
        source = request.form['source']
        location = request.form['location']

        # ✅ INPUT VALIDATION
        valid, msg = validate_waste_input(waste_type, quantity, source, location)
        if not valid:
            return msg

        # ✅ BIN LOGIC
        bin_color = get_bin_color(waste_type)

        # ✅ BUSINESS VALIDATION
        valid, msg = validate_waste(waste_type, bin_color, quantity)
        if not valid:
            return msg

        # ✅ RISK ENGINE
        risk = calculate_risk(waste_type, quantity)

        date = datetime.now().strftime("%Y-%m-%d %H:%M")

        conn = get_db()
        c = conn.cursor()

        c.execute("INSERT INTO waste VALUES (NULL,?,?,?,?,?,?,?,?,?)",
                  (waste_type, quantity, source, location,
                   bin_color, "Generated", date,
                   session['user'], risk))

        waste_id = c.lastrowid

        # ✅ AUTO TASK ENGINE
        task = generate_task_details(risk)

        c.execute("INSERT INTO tasks VALUES (NULL,?,?,?,?,?)",
                  (waste_id, "staff", task['priority'],
                   task['deadline'], "Pending"))

        conn.commit()
        conn.close()

        return redirect('/dashboard?success=1')

    return render_template('index.html')


# ---------- DASHBOARD ----------
@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM waste ORDER BY id DESC")
    data = c.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        data=data,
        role=session.get('role')   # 🔥 THIS LINE FIXES EVERYTHING
    )



# Helpline page placeholder
@app.route('/helpline')
def helpline():
    return render_template('helpline.html')


# ---------- UPDATE STATUS ----------
@app.route('/update/<int:id>', methods=['POST'])
@login_required
def update_status(id):
    new_status = request.form['status']

    conn = get_db()
    c = conn.cursor()

    c.execute("UPDATE waste SET status=?, handled_by=? WHERE id=?",
              (new_status, session['user'], id))

    if new_status == "Disposed":
        c.execute("UPDATE tasks SET status='Completed' WHERE waste_id=?", (id,))

    conn.commit()
    conn.close()

    return redirect('/dashboard')


# ---------- TASKS ----------
@app.route('/tasks')
@login_required
def tasks():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM tasks ORDER BY deadline ASC")
    data = c.fetchall()

    conn.close()

    return render_template('tasks.html', data=data)


# ---------- ALERTS ----------
@app.route('/alerts')
@login_required
def alerts():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM waste")
    rows = c.fetchall()
    conn.close()

    # 🧹 REMOVE DUPLICATE DB ROWS
    unique_rows = {r[0]: r for r in rows}.values()

    # ❌ REMOVE DISPOSED
    active_rows = [r for r in unique_rows if r[6] != "Disposed"]

    # 🔥 GENERATE ALERTS
    raw_alerts = generate_alerts(active_rows)

    # 🧠 CRITICAL FIX: ONE ALERT PER WASTE ID
    final_alerts = {}

    priority_map = {"Critical": 3, "High": 2, "Medium": 1}

    for a in raw_alerts:
        wid = a['waste_id']

        if wid not in final_alerts:
            final_alerts[wid] = a
        else:
            # ✅ KEEP ONLY HIGHEST SEVERITY
            existing = final_alerts[wid]

            if priority_map[a['severity']] > priority_map[existing['severity']]:
                final_alerts[wid] = a

    alerts = list(final_alerts.values())

    # 📊 SORT (Critical first, older first)
    alerts.sort(key=lambda a: (
        -priority_map.get(a['severity'], 0),
        -a['age_hours']
    ))

    # 📈 SUMMARY
    summary = {
        "critical": sum(1 for a in alerts if a['severity'] == "Critical"),
        "high": sum(1 for a in alerts if a['severity'] == "High"),
        "medium": sum(1 for a in alerts if a['severity'] == "Medium")
    }

    return render_template('alerts.html',
                           alerts=alerts,
                           summary=summary)
# ---------- ANALYTICS ----------
@app.route('/analytics')
@login_required
def analytics():
    return render_template('analytics.html')


@app.route('/analytics-data')
@login_required
def analytics_data():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT waste_type, SUM(quantity) FROM waste GROUP BY waste_type")
    waste_data = c.fetchall()

    c.execute("SELECT COUNT(*) FROM waste")
    total = c.fetchone()[0]

    conn.close()

    return jsonify({"waste": waste_data, "total": total})

# ---------- LIVE COMMAND CENTER ----------
@app.route('/command-center')
@login_required
@admin_required
def command_center():
    conn = get_db()
    c = conn.cursor()

    # 🔹 Recent waste entries (Live feed)
    c.execute("""
        SELECT id, waste_type, quantity, location, date, risk_level
        FROM waste
        ORDER BY id DESC
        LIMIT 20
    """)
    waste = c.fetchall()

    # 🔹 Bin load summary
    c.execute("""
        SELECT bin_color, COALESCE(SUM(quantity), 0)
        FROM waste
        GROUP BY bin_color
    """)
    bins = c.fetchall()

    # 🔹 Active staff workload
    c.execute("""
        SELECT assigned_to, COUNT(*)
        FROM tasks
        WHERE status != 'Completed'
        GROUP BY assigned_to
    """)
    staff = c.fetchall()

    # 🔹 Critical alerts only (TOP 5)
    c.execute("""
        SELECT waste_type, quantity, location, date
        FROM waste
        WHERE risk_level IN ('High','Critical')
        ORDER BY id DESC
        LIMIT 5
    """)
    alerts = c.fetchall()

    conn.close()

    return render_template(
        'command_center.html',
        waste=waste,
        bins=bins,
        staff=staff,
        alerts=alerts
    )

    # VIOLATIONS
    violations = [
        l for l in logs
        if l["risk_level"] in ["High","Critical"] and l["status"] != "Disposed"
    ]


# ======== Global storage (replace with DB in prod) ========
complaints = []
complaint_id_counter = 1


# ======== STAFF COMPLAINT PAGE ========
@app.route('/complaint', methods=['GET', 'POST'])
def complaint_form():
    global complaint_id_counter
    if 'user' not in session:
        return redirect(url_for('login'))

    staff_complaints = [c for c in complaints if c['submitted_by'] == session['user']]

    success_msg = None
    if request.method == 'POST':
        hospital = request.form.get('hospital')
        zone = request.form.get('zone')
        type_ = request.form.get('type')
        description = request.form.get('description')
        image = request.files.get('image')

        filename = None
        if image and image.filename != '':
            os.makedirs('static/uploads', exist_ok=True)
            filename = f"{datetime.now().timestamp()}_{image.filename}"
            image.save(f"static/uploads/{filename}")

        complaint = {
            'id': complaint_id_counter,
            'hospital': hospital,
            'zone': zone,
            'type': type_,
            'description': description,
            'image': filename,
            'status': 'Pending',
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'submitted_by': session['user']
        }

        complaints.append(complaint)
        complaint_id_counter += 1
        success_msg = "Complaint submitted successfully! Admin will review it soon."

        staff_complaints.append(complaint)

    return render_template('staff_complaint.html', complaints=staff_complaints, success_msg=success_msg)

# ======== ADMIN COMPLAINT PAGE ========
@app.route('/admin/complaints', methods=['GET'])
def admin_complaints():
    if session.get('role') != 'admin':
        return "Unauthorized", 403
    return render_template('admin_complaints.html', complaints=complaints)

# ======== ADMIN UPDATE STATUS ========
@app.route('/admin/complaints/update/<int:id>', methods=['POST'])
def update_complaint_status(id):
    if session.get('role') != 'admin':
        return "Unauthorized", 403
    new_status = request.form.get('status')
    for c in complaints:
        if c['id'] == id:
            c['status'] = new_status
            break
    return redirect(url_for('admin_complaints'))

# ======== HELP LINE PAGE ========
@app.route('/helpline')
def helpline_admin():
    return render_template('helpline.html')

# ---------- EXPORT AUDIT REPORT ----------
@app.route('/export-audit')
@login_required
@admin_required
def export_audit():

    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM waste")
    data = c.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID","Type","Qty","Location",
        "Status","Handled By","Date","Risk"
    ])

    for row in data:
        writer.writerow([
            row[0], row[1], row[2],
            row[4], row[6], row[8],
            row[7], row[9]
        ])

    output.seek(0)

    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name="audit_report.csv"
    )
# ---------- AI PREDICTION ----------
@app.route('/ai-insights')
@login_required
@admin_required
def ai_insights():

    conn = get_db()
    c = conn.cursor()

    # 🔹 Waste trend data
    c.execute("""
        SELECT DATE(date), SUM(quantity)
        FROM waste
        GROUP BY DATE(date)
        ORDER BY DATE(date)
    """)
    trend = c.fetchall()

    # 🔹 Risk distribution
    c.execute("""
        SELECT risk_level, COUNT(*)
        FROM waste
        GROUP BY risk_level
    """)
    risks = c.fetchall()

    # 🔹 Prediction (simple forecast logic)
    total = sum([t[1] for t in trend]) if trend else 0
    avg = (total // len(trend)) if trend else 0

    prediction = avg + 10  # simple growth assumption

    # 🔹 Smart Suggestions
    suggestions = []

    if avg > 50:
        suggestions.append("Increase waste pickup frequency")

    if any(r[0] == "High" for r in risks):
        suggestions.append("Deploy emergency handling team")

    if avg > 80:
        suggestions.append("Install additional bins")

    conn.close()

    return render_template("ai_insights.html",
                           trend=trend,
                           risks=risks,
                           prediction=prediction,
                           suggestions=suggestions)
# ---------- ROUTE OPTIMIZATION ----------
@app.route('/routes')
@login_required
@admin_required
def routes():

    conn = get_db()
    c = conn.cursor()

    # 🔹 Get active waste locations
    c.execute("""
        SELECT location, quantity, risk_level
        FROM waste
        WHERE status != 'Disposed'
    """)
    data = c.fetchall()

    # 🔹 PRIORITY SORT (High → Low)
    priority_map = {"Critical": 3, "High": 2, "Medium": 1, "Low": 0}

    sorted_data = sorted(
        data,
        key=lambda x: priority_map.get(x[2], 0),
        reverse=True
    )

    conn.close()

    return render_template("routes.html", routes=sorted_data)
# ---------- BINS ----------
@app.route('/bins')
@login_required
def bins():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT bin_color, SUM(quantity) FROM waste GROUP BY bin_color")
    data = c.fetchall()

    conn.close()

    return render_template('bins.html', data=data)
# 6. Inventory & Bin Health
# ---------- DATABASE TABLE FOR BINS ----------
def init_bins():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS bins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT,
            capacity TEXT,
            status TEXT
        )
    ''')
    # Example initial bins if table is empty
    c.execute("SELECT COUNT(*) FROM bins")
    if c.fetchone()[0] == 0:
        bins_data = [
            ("Zone A", "80%", "Healthy"),
            ("Zone B", "30%", "Needs Replacement"),
            ("Zone C", "60%", "Damaged")
        ]
        c.executemany("INSERT INTO bins (location, capacity, status) VALUES (?,?,?)", bins_data)
    conn.commit()
    conn.close()

init_bins()

# ---------- BINS PAGE ----------
@app.route('/inventory')
@login_required
def inventory():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM bins")
    bins = c.fetchall()
    conn.close()
    return render_template('inventory.html', bins=[{
        "id": b[0], "location": b[1], "capacity": b[2], "status": b[3]
    } for b in bins])

# ---------- SCHEDULE REPLACEMENT ----------
@app.route('/schedule-replacement/<int:bin_id>', methods=['POST'])
@login_required
def schedule_replacement(bin_id):
    conn = get_db()
    c = conn.cursor()
    # Update bin status to "Needs Replacement"
    c.execute("UPDATE bins SET status='Needs Replacement' WHERE id=?", (bin_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Replacement scheduled for Bin #{bin_id}"})
# 7. Notification Center
@app.route('/notifications')
def notifications():
    alerts = [
        {"type": "Critical", "message": "Bin #2 overflow", "time": "10:30 AM"},
        {"type": "Warning", "message": "Bin #5 damaged", "time": "11:00 AM"},
        {"type": "Info", "message": "New bin installed in Zone D", "time": "11:15 AM"},
    ]
    return render_template('notifications.html', alerts=alerts)



# 9. Multi-Hospital / Multi-Zone
@app.route('/multi-hospital')
def multi_hospital():
    hospitals = ["City Hospital", "Green Valley Clinic", "Sunrise Care Center"]
    zones = ["Zone A", "Zone B", "Zone C"]
    return render_template('multi_hospital.html', hospitals=hospitals, zones=zones)
@app.route('/smart-assistant')
def smart_assistant():
    return render_template('smart_assistant.html')
@app.route('/assistant', methods=['POST'])
def smart_assistant_api():

    data = request.json
    query = data.get("query", "").lower()

    conn = get_db()
    c = conn.cursor()

    # 📊 TOTAL WASTE
    if "total" in query:
        c.execute("SELECT SUM(quantity) FROM waste WHERE status!='Disposed'")
        total = c.fetchone()[0] or 0
        response = f"Total active waste: {total} units."

    # 🔴 CRITICAL BINS
    elif "critical" in query:
        c.execute("""
            SELECT bin_color, SUM(quantity)
            FROM waste
            WHERE status!='Disposed'
            GROUP BY bin_color
        """)
        rows = c.fetchall()

        critical = []
        for r in rows:
            if (r[1] or 0) >= 80:
                critical.append(f"{r[0]} Bin ({r[1]} units)")

        response = "Critical bins:\n" + "\n".join(critical) if critical else "No critical bins."

    # 🟡 HIGH RISK WASTE
    elif "high" in query or "risk" in query:
        c.execute("""
            SELECT waste_type, location, quantity
            FROM waste
            WHERE risk_level IN ('High','Critical')
              AND status!='Disposed'
        """)
        rows = c.fetchall()

        if rows:
            response = "High-risk waste:\n"
            for r in rows:
                response += f"{r[0]} ({r[2]}) at {r[1]}\n"
        else:
            response = "No high-risk waste currently."

    # 💡 SUGGESTIONS (SMART)
    elif "suggest" in query:

        c.execute("SELECT SUM(quantity) FROM waste WHERE status!='Disposed'")
        total = c.fetchone()[0] or 0

        suggestions = []

        if total > 80:
            suggestions.append("Increase pickup frequency")

        c.execute("""
            SELECT bin_color, SUM(quantity)
            FROM waste
            WHERE status!='Disposed'
            GROUP BY bin_color
        """)
        rows = c.fetchall()

        for r in rows:
            if (r[1] or 0) >= 80:
                suggestions.append(f"Empty {r[0]} bin immediately")

        if not suggestions:
            suggestions.append("System is stable")

        response = "Suggestions:\n- " + "\n- ".join(suggestions)

    # 🧠 BIN DETAILS
    elif "bin" in query:
        c.execute("""
            SELECT bin_color, SUM(quantity)
            FROM waste
            WHERE status!='Disposed'
            GROUP BY bin_color
        """)
        rows = c.fetchall()

        response = "Bin status:\n"
        for r in rows:
            response += f"{r[0]} Bin → {r[1]} units\n"

    # 🤖 DEFAULT
    else:
        response = (
            "Try asking:\n"
            "- total waste\n"
            "- critical bins\n"
            "- high risk waste\n"
            "- suggestions\n"
            "- bin status"
        )

    conn.close()
    return jsonify({"response": response})



# ---------- EXPORT ----------
@app.route('/export')
@login_required
@admin_required
def export():
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM waste")
    data = c.fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["ID","Type","Qty","Source","Location","Bin","Status","Date","Handled By","Risk"])
    writer.writerows(data)

    output.seek(0)

    return send_file(io.BytesIO(output.getvalue().encode()),
                     mimetype="text/csv",
                     as_attachment=True,
                     download_name="waste_report.csv")


# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------- ERROR ----------
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# ---------- REAL-TIME DASHBOARD API ----------
@app.route('/api/dashboard')
@login_required
def api_dashboard():
    conn = get_db()
    c = conn.cursor()

    # 📊 COUNTS
    c.execute("SELECT COUNT(*) FROM waste")
    waste_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM waste WHERE risk_level IN ('High','Critical')")
    alert_count = c.fetchone()[0]

    c.execute("SELECT COUNT(DISTINCT assigned_to) FROM tasks")
    staff_count = c.fetchone()[0]

    c.execute("SELECT COUNT(DISTINCT bin_color) FROM waste")
    bin_count = c.fetchone()[0]

    # 🗑 BINS
    c.execute("""
        SELECT bin_color, SUM(quantity)
        FROM waste
        WHERE status!='Disposed'
        GROUP BY bin_color
    """)
    bins = [{"name": r[0], "level": r[1] or 0} for r in c.fetchall()]

    # 👷 STAFF
    c.execute("""
        SELECT assigned_to, COUNT(*)
        FROM tasks
        WHERE status!='Completed'
        GROUP BY assigned_to
    """)
    staff = [{"name": r[0], "tasks": r[1]} for r in c.fetchall()]

    # 🚨 ALERTS
    c.execute("""
        SELECT waste_type, quantity, location
        FROM waste
        WHERE risk_level IN ('High','Critical')
        AND status!='Disposed'
        LIMIT 5
    """)
    alerts = [{"type": r[0], "value": r[1], "location": r[2]} for r in c.fetchall()]

    # 📡 LIVE FEED
    c.execute("""
        SELECT waste_type, date
        FROM waste
        ORDER BY id DESC
        LIMIT 10
    """)
    feed = [{"name": r[0], "time": r[1]} for r in c.fetchall()]

    conn.close()

    return jsonify({
        "waste_count": waste_count,
        "alert_count": alert_count,
        "staff_count": staff_count,
        "bin_count": bin_count,
        "bins": bins,
        "staff": staff,
        "alerts": alerts,
        "feed": feed
    })
# ---------- RUN ----------
if __name__ == '__main__':
    app.run(debug=True)