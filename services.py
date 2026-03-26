from datetime import datetime, timedelta

# ---------- BIN RULES ----------
BIN_RULES = {
    "Bio Waste": "Yellow",
    "Plastic": "Red",
    "Sharps": "White",
    "Glass": "Blue"
}

# ---------- BIN MAPPING ----------
def get_bin_color(waste_type):
    return BIN_RULES.get(waste_type, "Unknown")


# ---------- VALIDATION ----------
def validate_waste(waste_type, bin_color, quantity=None):
    correct_bin = get_bin_color(waste_type)

    if correct_bin != bin_color:
        return False, f"{waste_type} must go in {correct_bin} bin"

    if quantity is not None and quantity <= 0:
        return False, "Quantity must be greater than 0"

    return True, "Valid"
# ---------- RISK ENGINE ----------
def calculate_risk(waste_type, quantity, hours_old=0):
    score = 0

    # Type risk
    type_risk = {
        "Sharps": 5,
        "Bio Waste": 4,
        "Plastic": 2,
        "Glass": 2
    }
    score += type_risk.get(waste_type, 1)

    # Quantity risk
    if quantity > 20:
        score += 4
    elif quantity > 10:
        score += 2

    # Delay risk
    if hours_old > 48:
        score += 5
    elif hours_old > 24:
        score += 3

    # Final classification
    if score >= 9:
        return "Critical"
    elif score >= 6:
        return "High"
    elif score >= 3:
        return "Medium"
    else:
        return "Low"


# ---------- TASK GENERATION ----------
def generate_task_details(risk_level):
    now = datetime.now()

    mapping = {
        "Critical": (6, "Immediate"),
        "High": (12, "High"),
        "Medium": (24, "Normal"),
        "Low": (48, "Low")
    }

    hours, priority = mapping.get(risk_level, (48, "Low"))
    deadline = now + timedelta(hours=hours)

    return {
        "deadline": deadline.strftime("%Y-%m-%d %H:%M"),
        "priority": priority
    }


# ---------- ALERT ENGINE ----------
def generate_alerts(rows):
    alerts = []
    now = datetime.now()

    for row in rows:
        waste_id, wtype, qty, src, loc, bin_color, status, date, user, risk = row
        waste_time = datetime.strptime(date, "%Y-%m-%d %H:%M")

        hours_old = (now - waste_time).total_seconds() / 3600

        issues = []

        # High risk
        if risk in ["Critical", "High"]:
            issues.append(("High Risk Waste", "Critical"))

        # Volume issue
        if qty > 20:
            issues.append(("Excess Waste Volume", "High"))

        # Delay issue
        if status != "Disposed":
            if hours_old > 48:
                issues.append(("Severely Overdue", "Critical"))
            elif hours_old > 24:
                issues.append(("Overdue Disposal", "High"))

        # Segregation check
        if bin_color != get_bin_color(wtype):
            issues.append(("Improper Segregation", "Critical"))

        for reason, severity in issues:
            alerts.append({
                "waste_id": waste_id,
                "type": wtype,
                "quantity": qty,
                "location": loc,
                "status": status,
                "reason": reason,
                "severity": severity,
                "age_hours": int(hours_old)
            })

    return alerts


# ---------- ESCALATION ENGINE ----------
def check_escalation(date, status):
    if status == "Disposed":
        return None

    waste_time = datetime.strptime(date, "%Y-%m-%d %H:%M")
    now = datetime.now()
    hours = (now - waste_time).total_seconds() / 3600

    if hours > 72:
        return "Emergency Escalation"
    elif hours > 48:
        return "Critical Escalation"
    elif hours > 24:
        return "Warning"
    else:
        return None


# ---------- COMPLIANCE SCORE ----------
def calculate_compliance(rows):
    total = len(rows)
    if total == 0:
        return 100

    violations = 0

    for row in rows:
        _, wtype, qty, _, _, bin_color, status, _, _, _ = row

        if bin_color != get_bin_color(wtype):
            violations += 1

        if status != "Disposed":
            violations += 1

    score = max(0, 100 - (violations / total) * 100)
    return round(score, 2)


# ---------- ANALYTICS ----------
def aggregate_waste(data):
    result = {}

    for d in data:
        waste_type = d[1]
        qty = d[2]

        result[waste_type] = result.get(waste_type, 0) + qty

    return list(result.items())


# ---------- TREND DETECTION ----------
def detect_trend(data):
    """
    Detect if waste generation is increasing
    """
    daily_totals = {}

    for row in data:
        date = row[7].split(" ")[0]
        qty = row[2]

        daily_totals[date] = daily_totals.get(date, 0) + qty

    values = list(daily_totals.values())

    if len(values) < 2:
        return "Stable"

    if values[-1] > values[-2]:
        return "Increasing"
    elif values[-1] < values[-2]:
        return "Decreasing"
    else:
        return "Stable"