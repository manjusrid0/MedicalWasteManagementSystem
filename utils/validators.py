from services import get_bin_color


# ---------- INPUT VALIDATION ----------
def validate_waste_input(waste_type, quantity, source, location):
    if not waste_type:
        return False, "Waste type required"

    if quantity <= 0:
        return False, "Quantity must be greater than 0"

    if not source or len(source) < 2:
        return False, "Invalid source"

    if not location or len(location) < 2:
        return False, "Invalid location"

    return True, "Valid"


# ---------- SEGREGATION VALIDATION ----------
def validate_segmentation(waste_type, bin_color):
    correct = get_bin_color(waste_type)

    if correct != bin_color:
        return False, f"{waste_type} must go to {correct} bin"

    return True, "Valid"


# ---------- STATUS VALIDATION ----------
def validate_status_transition(current_status, new_status):
    allowed = {
        "Generated": ["Collected"],
        "Collected": ["Transported"],
        "Transported": ["Disposed"],
        "Disposed": []
    }

    if new_status in allowed.get(current_status, []):
        return True, "Valid"
    else:
        return False, f"Invalid transition from {current_status} to {new_status}"


# ---------- USER VALIDATION ----------
def validate_user(username, password):
    if not username or not password:
        return False, "Username and password required"

    if len(username) < 3:
        return False, "Username too short"

    if len(password) < 3:
        return False, "Password too short"

    return True, "Valid"