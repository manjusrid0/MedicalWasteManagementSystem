from datetime import datetime

# ---------- FORMAT DATE ----------
def format_datetime(dt):
    return dt.strftime("%Y-%m-%d %H:%M")


# ---------- PARSE DATE ----------
def parse_datetime(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d %H:%M")


# ---------- TIME DIFFERENCE ----------
def hours_difference(date_str):
    past = parse_datetime(date_str)
    now = datetime.now()
    return (now - past).total_seconds() / 3600


# ---------- STATUS COLOR (UI SUPPORT) ----------
def get_status_color(status):
    return {
        "Generated": "gray",
        "Collected": "blue",
        "Transported": "yellow",
        "Disposed": "green"
    }.get(status, "gray")


# ---------- RISK COLOR ----------
def get_risk_color(risk):
    return {
        "Low": "green",
        "Medium": "yellow",
        "High": "orange",
        "Critical": "red"
    }.get(risk, "gray")


# ---------- CLEAN STRING ----------
def clean_text(text):
    return text.strip().title()


# ---------- SAFE INT ----------
def to_int(value, default=0):
    try:
        return int(value)
    except:
        return default