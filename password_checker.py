import time
import statistics
from flask import Flask, request, jsonify

app = Flask(__name__)

# Global storage for user data and authentication log
users = {}  # {username: {"sequence": str, "tolerance": tuple, "failed_attempts": int}}
auth_log = []  # [(username, result, is_impostor), ...]

# Constants
MAX_TIME_LIMIT = 5.0  # Maximum allowed typing time in seconds

def measure_typing_time(prompt_message):
    """Measure the time taken to type a sequence with a maximum limit."""
    return float(request.json.get("typing_time", 0)) if request.method == "POST" else None

def register_user(username, sequence, times):
    """Register a new user with provided timing samples."""
    if username in users:
        return False, "User already exists."
    if len(times) < 3 or any(t is None or t > MAX_TIME_LIMIT for t in times):
        return False, "Invalid or timed-out samples."
    mean_time = statistics.mean(times)
    stdev = statistics.stdev(times)
    tolerance = (mean_time - 2 * stdev, mean_time + 2 * stdev)
    users[username] = {"sequence": sequence, "tolerance": tolerance, "failed_attempts": 0}
    return True, f"Registered {username} with tolerance {tolerance[0]:.2f}-{tolerance[1]:.2f}s."

def validate_user(username, sequence, typing_time):
    """Validate a user's sequence and timing, logging the result."""
    if username not in users:
        auth_log.append((username, False, True))
        return False, "User not found."
    if typing_time is None or typing_time > MAX_TIME_LIMIT:
        users[username]["failed_attempts"] += 1
        auth_log.append((username, False, False))
        return False, "Timeout or invalid timing."
    lower_bound, upper_bound = users[username]["tolerance"]
    is_impostor = users[username]["sequence"] != sequence
    result = lower_bound <= typing_time <= upper_bound and not is_impostor
    auth_log.append((username, result, is_impostor))
    if result:
        users[username]["failed_attempts"] = 0
    else:
        users[username]["failed_attempts"] += 1
        if users[username]["failed_attempts"] >= 3:
            return False, "Too many failed attempts. Account locked!"
    return result, "Authentication successful!" if result else "Authentication failed."

def admin_delete_user(username):
    """Delete a user from the system (Admin CRUD - Delete)."""
    if username in users:
        del users[username]
        return True, f"User {username} deleted successfully."
    return False, f"User {username} not found."

def admin_view_users():
    """View all registered users (Admin CRUD - Read)."""
    return jsonify(users) if users else {"message": "No users registered."}

def calculate_metrics():
    """Calculate False Acceptance Rate (FAR), False Rejection Rate (FRR), and Equal Error Rate (EER)."""
    if not auth_log:
        return {"message": "No authentication data to analyze."}
    total_attempts = len(auth_log)
    false_accepts = sum(1 for _, result, is_impostor in auth_log if result and is_impostor)
    false_rejects = sum(1 for _, result, is_impostor in auth_log if not result and not is_impostor)
    far = false_accepts / total_attempts if total_attempts else 0
    frr = false_rejects / total_attempts if total_attempts else 0
    eer = (far + frr) / 2 if far or frr else 0
    return {"FAR": f"{far:.2%}", "FRR": f"{frr:.2%}", "EER": f"{eer:.2%}"}

# Flask Routes
@app.route('/register', methods=['POST'])
def api_register():
    data = request.json
    username = data.get("username")
    sequence = data.get("sequence")
    times = data.get("times", [])
    success, message = register_user(username, sequence, times)
    return jsonify({"success": success, "message": message})

@app.route('/validate', methods=['POST'])
def api_validate():
    data = request.json
    username = data.get("username")
    sequence = data.get("sequence")
    typing_time = data.get("typing_time")
    success, message = validate_user(username, sequence, typing_time)
    return jsonify({"success": success, "message": message})

@app.route('/admin/delete', methods=['POST'])
def api_admin_delete():
    data = request.json
    username = data.get("username")
    success, message = admin_delete_user(username)
    return jsonify({"success": success, "message": message})

@app.route('/admin/view', methods=['GET'])
def api_admin_view():
    return admin_view_users()

@app.route('/admin/metrics', methods=['GET'])
def api_admin_metrics():
    return calculate_metrics()

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)