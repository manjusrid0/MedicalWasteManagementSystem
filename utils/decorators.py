from functools import wraps
from flask import session, redirect

# 🔐 LOGIN REQUIRED
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect('/')
        return f(*args, **kwargs)
    return wrapper


# 👑 ADMIN REQUIRED
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('role') != 'admin':
            return "Unauthorized Access", 403
        return f(*args, **kwargs)
    return wrapper