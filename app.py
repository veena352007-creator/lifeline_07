"""
LifeLine - Community Blood Donor & Acceptor Finder
Main Flask Application
"""

from datetime import date, datetime
from functools import wraps
import os
import random
import re
import secrets
import sqlite3

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash

from database import (
    AVAILABILITY_OPTIONS,
    BLOOD_GROUPS,
    EMERGENCY_LEVELS,
    REQUEST_STATUSES,
    get_db_connection,
    init_db,
)

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config["SECRET_KEY"] = os.environ.get(
    "LIFELINE_SECRET_KEY", "lifeline-community-blood-finder-2026-secret"
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
)

# Ensure database and tables exist at startup
init_db()

# Blood compatibility lookup table (Recipient -> Compatible Donor Groups)
COMPATIBILITY_CHART = {
    "O-": {"receive_from": ["O-"], "donate_to": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]},
    "O+": {"receive_from": ["O-", "O+"], "donate_to": ["O+", "A+", "B+", "AB+"]},
    "A-": {"receive_from": ["O-", "A-"], "donate_to": ["A-", "A+", "AB-", "AB+"]},
    "A+": {"receive_from": ["O-", "O+", "A-", "A+"], "donate_to": ["A+", "AB+"]},
    "B-": {"receive_from": ["O-", "B-"], "donate_to": ["B-", "B+", "AB-", "AB+"]},
    "B+": {"receive_from": ["O-", "O+", "B-", "B+"], "donate_to": ["B+", "AB+"]},
    "AB-": {"receive_from": ["O-", "A-", "B-", "AB-"], "donate_to": ["AB-", "AB+"]},
    "AB+": {"receive_from": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"], "donate_to": ["AB+"]},
}

INDIAN_STATES = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jammu and Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Puducherry",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
]


# ---------------------------------------------------------------------------
# Security, Sanitization, and Validation Helpers
# ---------------------------------------------------------------------------

def get_csrf_token():
    """Generate or retrieve a per-session CSRF token."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf():
    """Validate CSRF token submitted in form data or X-CSRFToken header."""
    session_token = session.get("csrf_token")
    submitted_token = (
        request.form.get("csrf_token")
        or request.headers.get("X-CSRFToken")
        or ""
    )
    if not session_token or not secrets.compare_digest(session_token, submitted_token):
        return False
    return True


@app.context_processor
def inject_globals():
    """Inject shared helpers and constants into all Jinja2 templates."""
    return {
        "csrf_token": get_csrf_token,
        "blood_groups": BLOOD_GROUPS,
        "emergency_levels": EMERGENCY_LEVELS,
        "states_list": INDIAN_STATES,
        "current_year": datetime.now().year,
    }


def clean_text(value, max_length=150):
    """Strip whitespace and collapse repeated spaces for safe text storage."""
    if not value:
        return ""
    cleaned = re.sub(r"\s+", " ", str(value)).strip()
    return cleaned[:max_length]


def normalize_phone(raw_phone):
    """Normalize phone number to 10 digits if valid, else return None."""
    if not raw_phone:
        return None
    digits = re.sub(r"[\s\-\(\)\+]", "", str(raw_phone))
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if re.fullmatch(r"[6-9]\d{9}", digits):
        return digits
    # Allow general 10-digit numbers for flexible testing
    if re.fullmatch(r"\d{10}", digits):
        return digits
    return None


def is_valid_email(email):
    """Validate standard email format."""
    if not email or len(email) > 120:
        return False
    return bool(re.fullmatch(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email))


def mask_name(full_name):
    """Mask personal name for public display to protect patient privacy."""
    parts = clean_text(full_name).split()
    if not parts:
        return "Anonymous"
    masked_parts = []
    for part in parts:
        if len(part) <= 1:
            masked_parts.append(part)
        else:
            masked_parts.append(part[0] + "*" * min(len(part) - 1, 5))
    return " ".join(masked_parts)


app.jinja_env.filters["mask_name"] = mask_name


def generate_unique_code(conn, table, column, prefix):
    """Generate a unique readable ID like LL-REQ-4821."""
    for _ in range(25):
        code = f"{prefix}-{random.randint(1000, 9999)}"
        exists = conn.execute(
            f"SELECT 1 FROM {table} WHERE {column} = ?", (code,)
        ).fetchone()
        if not exists:
            return code
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def admin_required(view_func):
    """Decorator to protect admin routes with session authentication."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please log in as an administrator to access the dashboard.", "warning")
            return redirect(url_for("admin_login"))
        return view_func(*args, **kwargs)

    return wrapped_view


# ---------------------------------------------------------------------------
# Public Website Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Home page displaying real database statistics, awareness, and urgent requests."""
    conn = get_db_connection()
    total_donors = conn.execute("SELECT COUNT(*) FROM donors").fetchone()[0]
    available_donors = conn.execute(
        "SELECT COUNT(*) FROM donors WHERE availability_status = 'Available'"
    ).fetchone()[0]
    active_requests = conn.execute(
        "SELECT COUNT(*) FROM blood_requests WHERE status IN ('Pending', 'Approved')"
    ).fetchone()[0]
    fulfilled_requests = conn.execute(
        "SELECT COUNT(*) FROM blood_requests WHERE status = 'Fulfilled'"
    ).fetchone()[0]
    connected_links = conn.execute(
        "SELECT COUNT(*) FROM connection_requests WHERE status = 'Connected'"
    ).fetchone()[0]
    successful_connections = fulfilled_requests + connected_links

    emergency_requests = conn.execute(
        """
        SELECT id, request_code, patient_name, blood_group, hospital_name,
               state, district, city, units_required, emergency_level,
               required_date, status, created_at
        FROM blood_requests
        WHERE status IN ('Pending', 'Approved')
        ORDER BY
            CASE emergency_level
                WHEN 'Critical' THEN 1
                WHEN 'Urgent' THEN 2
                ELSE 3
            END,
            id DESC
        LIMIT 4
        """
    ).fetchall()
    conn.close()

    stats = {
        "total_donors": total_donors,
        "available_donors": available_donors,
        "active_requests": active_requests,
        "successful_connections": successful_connections,
    }

    return render_template(
        "index.html",
        stats=stats,
        emergency_requests=emergency_requests,
        compatibility_chart=COMPATIBILITY_CHART,
    )


@app.route("/register-donor", methods=["GET", "POST"])
def register_donor():
    """Donor Registration module with full validation and duplicate prevention."""
    form_data = {}

    if request.method == "POST":
        if not validate_csrf():
            flash("Security token expired or invalid. Please submit the form again.", "error")
            return redirect(url_for("register_donor"))

        form_data = {
            "full_name": clean_text(request.form.get("full_name"), 100),
            "age": clean_text(request.form.get("age"), 5),
            "gender": clean_text(request.form.get("gender"), 20),
            "mobile": clean_text(request.form.get("mobile"), 20),
            "email": clean_text(request.form.get("email"), 120).lower(),
            "blood_group": clean_text(request.form.get("blood_group"), 5),
            "state": clean_text(request.form.get("state"), 80),
            "district": clean_text(request.form.get("district"), 80),
            "city_village": clean_text(request.form.get("city_village"), 100),
            "last_donation_date": clean_text(request.form.get("last_donation_date"), 20),
            "availability_status": clean_text(request.form.get("availability_status"), 20),
        }

        errors = []

        if len(form_data["full_name"]) < 2:
            errors.append("Please enter your full name (at least 2 characters).")

        # Age validation (>= 18)
        try:
            age_val = int(form_data["age"])
            if age_val < 18:
                errors.append("Donors must be at least 18 years old to register.")
            elif age_val > 65:
                errors.append("Voluntary blood donors must be between 18 and 65 years old.")
        except ValueError:
            errors.append("Please enter a valid numeric age.")
            age_val = None

        if form_data["gender"] not in ("Male", "Female", "Other"):
            errors.append("Please select a valid gender.")

        normalized_mobile = normalize_phone(form_data["mobile"])
        if not normalized_mobile:
            errors.append("Please enter a valid 10-digit mobile number.")

        if not is_valid_email(form_data["email"]):
            errors.append("Please enter a valid email address.")

        if form_data["blood_group"] not in BLOOD_GROUPS:
            errors.append("Please select a valid blood group.")

        if not form_data["state"] or not form_data["district"] or not form_data["city_village"]:
            errors.append("State, District, and City/Village are all required.")

        if form_data["availability_status"] not in AVAILABILITY_OPTIONS:
            errors.append("Please select a valid availability status.")

        if form_data["last_donation_date"]:
            try:
                parsed_date = datetime.strptime(form_data["last_donation_date"], "%Y-%m-%d").date()
                if parsed_date > date.today():
                    errors.append("Last donation date cannot be in the future.")
            except ValueError:
                errors.append("Please provide a valid last donation date.")

        if not errors:
            conn = get_db_connection()
            duplicate = conn.execute(
                "SELECT id FROM donors WHERE mobile = ? OR LOWER(email) = ?",
                (normalized_mobile, form_data["email"]),
            ).fetchone()

            if duplicate:
                conn.close()
                errors.append(
                    "A donor with this mobile number or email address is already registered."
                )
            else:
                try:
                    conn.execute(
                        """
                        INSERT INTO donors (
                            full_name, age, gender, mobile, email, blood_group,
                            state, district, city_village, last_donation_date, availability_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            form_data["full_name"],
                            age_val,
                            form_data["gender"],
                            normalized_mobile,
                            form_data["email"],
                            form_data["blood_group"],
                            form_data["state"],
                            form_data["district"],
                            form_data["city_village"],
                            form_data["last_donation_date"],
                            form_data["availability_status"],
                        ),
                    )
                    conn.commit()
                    conn.close()
                    flash(
                        f"Thank you, {form_data['full_name']}! Your donor profile ({form_data['blood_group']}) has been registered successfully.",
                        "success",
                    )
                    return redirect(url_for("register_donor"))
                except sqlite3.IntegrityError:
                    conn.close()
                    errors.append("Duplicate registration detected. Mobile or email already exists.")

        for err in errors:
            flash(err, "error")

    return render_template("register_donor.html", form_data=form_data)


@app.route("/find-donors")
def find_donors():
    """Find Blood Donors search page. Never exposes donor phone numbers or emails."""
    blood_group = clean_text(request.args.get("blood_group"), 5)
    state = clean_text(request.args.get("state"), 80)
    district = clean_text(request.args.get("district"), 80)
    city_village = clean_text(request.args.get("city_village"), 100)
    availability = clean_text(request.args.get("availability"), 20)

    query = """
        SELECT id, full_name, blood_group, state, district, city_village,
               availability_status, last_donation_date, created_at
        FROM donors
        WHERE 1 = 1
    """
    params = []

    if blood_group in BLOOD_GROUPS:
        query += " AND blood_group = ?"
        params.append(blood_group)
    if state:
        query += " AND LOWER(state) = LOWER(?)"
        params.append(state)
    if district:
        query += " AND LOWER(district) LIKE LOWER(?)"
        params.append(f"%{district}%")
    if city_village:
        query += " AND LOWER(city_village) LIKE LOWER(?)"
        params.append(f"%{city_village}%")
    if availability in AVAILABILITY_OPTIONS:
        query += " AND availability_status = ?"
        params.append(availability)

    query += """
        ORDER BY
            CASE WHEN availability_status = 'Available' THEN 0 ELSE 1 END,
            id DESC
    """

    conn = get_db_connection()
    donors = conn.execute(query, params).fetchall()

    # Fetch distinct registered states for convenience
    registered_states = [
        row[0]
        for row in conn.execute("SELECT DISTINCT state FROM donors ORDER BY state").fetchall()
    ]
    conn.close()

    filters = {
        "blood_group": blood_group,
        "state": state,
        "district": district,
        "city_village": city_village,
        "availability": availability,
    }

    return render_template(
        "find_donors.html",
        donors=donors,
        filters=filters,
        registered_states=registered_states,
        compatibility_chart=COMPATIBILITY_CHART,
    )


@app.route("/connect-request", methods=["POST"])
def create_connection_request():
    """
    Safe contact mechanism connecting acceptors and donors without exposing
    private phone numbers, emails, or sensitive patient details publicly.
    """
    is_ajax = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if not validate_csrf():
        msg = "Security token expired or invalid. Please refresh the page and try again."
        if is_ajax:
            return jsonify({"success": False, "message": msg}), 400
        flash(msg, "error")
        return redirect(request.referrer or url_for("find_donors"))

    payload = request.get_json(silent=True) if request.is_json else request.form

    target_type = clean_text(payload.get("target_type"), 20)
    target_id_raw = clean_text(payload.get("target_id"), 20)
    requester_name = clean_text(payload.get("requester_name"), 100)
    requester_phone = clean_text(payload.get("requester_phone"), 20)
    requester_email = clean_text(payload.get("requester_email"), 120).lower()
    hospital_or_city = clean_text(payload.get("hospital_or_city"), 120)
    message = clean_text(payload.get("message"), 500)

    errors = []
    if target_type not in ("donor", "blood_request"):
        errors.append("Invalid connection target.")
    try:
        target_id = int(target_id_raw)
    except ValueError:
        errors.append("Invalid target identifier.")
        target_id = None

    if len(requester_name) < 2:
        errors.append("Please enter your full name.")
    normalized_phone = normalize_phone(requester_phone)
    if not normalized_phone:
        errors.append("Please enter a valid 10-digit contact number.")
    if requester_email and not is_valid_email(requester_email):
        errors.append("Please enter a valid email address or leave it blank.")
    if len(hospital_or_city) < 2:
        errors.append("Please specify the hospital name or city.")
    if len(message) < 5:
        errors.append("Please provide a short message (at least 5 characters).")

    if errors:
        error_msg = " ".join(errors)
        if is_ajax:
            return jsonify({"success": False, "message": error_msg}), 400
        flash(error_msg, "error")
        return redirect(request.referrer or url_for("find_donors"))

    conn = get_db_connection()
    donor_id = None
    blood_request_id = None

    if target_type == "donor":
        donor = conn.execute("SELECT id FROM donors WHERE id = ?", (target_id,)).fetchone()
        if not donor:
            conn.close()
            msg = "Selected donor record could not be found."
            if is_ajax:
                return jsonify({"success": False, "message": msg}), 404
            flash(msg, "error")
            return redirect(url_for("find_donors"))
        donor_id = target_id
    else:
        req_row = conn.execute(
            "SELECT id FROM blood_requests WHERE id = ?", (target_id,)
        ).fetchone()
        if not req_row:
            conn.close()
            msg = "Selected blood request could not be found."
            if is_ajax:
                return jsonify({"success": False, "message": msg}), 404
            flash(msg, "error")
            return redirect(url_for("requests_dashboard"))
        blood_request_id = target_id

    ref_code = generate_unique_code(conn, "connection_requests", "reference_code", "LL-CON")
    conn.execute(
        """
        INSERT INTO connection_requests (
            reference_code, target_type, donor_id, blood_request_id,
            requester_name, requester_phone, requester_email,
            hospital_or_city, message, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending Review')
        """,
        (
            ref_code,
            target_type,
            donor_id,
            blood_request_id,
            requester_name,
            normalized_phone,
            requester_email,
            hospital_or_city,
            message,
        ),
    )
    conn.commit()
    conn.close()

    success_msg = (
        f"Safe connection request submitted (Reference: {ref_code}). "
        "To protect privacy, personal phone numbers are never shared publicly; "
        "a LifeLine coordinator will mediate verification with the hospital/blood bank."
    )
    if is_ajax:
        return jsonify(
            {
                "success": True,
                "reference_code": ref_code,
                "message": success_msg,
            }
        )

    flash(success_msg, "success")
    return redirect(request.referrer or url_for("find_donors"))


@app.route("/request-blood", methods=["GET", "POST"])
def request_blood():
    """Blood Request Form saving requests in SQLite with a unique Request ID."""
    form_data = {}
    created_request = None

    if request.method == "POST":
        if not validate_csrf():
            flash("Security token expired or invalid. Please submit the form again.", "error")
            return redirect(url_for("request_blood"))

        form_data = {
            "patient_name": clean_text(request.form.get("patient_name"), 100),
            "blood_group": clean_text(request.form.get("blood_group"), 5),
            "hospital_name": clean_text(request.form.get("hospital_name"), 140),
            "state": clean_text(request.form.get("state"), 80),
            "district": clean_text(request.form.get("district"), 80),
            "city": clean_text(request.form.get("city"), 100),
            "units_required": clean_text(request.form.get("units_required"), 5),
            "contact_number": clean_text(request.form.get("contact_number"), 20),
            "emergency_level": clean_text(request.form.get("emergency_level"), 20),
            "required_date": clean_text(request.form.get("required_date"), 20),
            "additional_info": clean_text(request.form.get("additional_info"), 500),
        }

        errors = []

        if len(form_data["patient_name"]) < 2:
            errors.append("Please enter the patient's name.")
        if form_data["blood_group"] not in BLOOD_GROUPS:
            errors.append("Please select a valid required blood group.")
        if len(form_data["hospital_name"]) < 2:
            errors.append("Please enter the hospital name.")
        if not form_data["state"] or not form_data["district"] or not form_data["city"]:
            errors.append("State, District, and City are all required.")

        try:
            units_val = int(form_data["units_required"])
            if units_val < 1 or units_val > 20:
                errors.append("Units required must be between 1 and 20.")
        except ValueError:
            errors.append("Please enter a valid number of blood units.")
            units_val = None

        normalized_contact = normalize_phone(form_data["contact_number"])
        if not normalized_contact:
            errors.append("Please enter a valid 10-digit contact number.")

        if form_data["emergency_level"] not in EMERGENCY_LEVELS:
            errors.append("Please select a valid emergency level.")

        if not form_data["required_date"]:
            errors.append("Please select the required date.")
        else:
            try:
                req_date_obj = datetime.strptime(form_data["required_date"], "%Y-%m-%d").date()
                if req_date_obj < date.today():
                    errors.append("Required date cannot be in the past.")
            except ValueError:
                errors.append("Please enter a valid required date.")

        if not errors:
            conn = get_db_connection()
            request_code = generate_unique_code(conn, "blood_requests", "request_code", "LL-REQ")
            conn.execute(
                """
                INSERT INTO blood_requests (
                    request_code, patient_name, blood_group, hospital_name,
                    state, district, city, units_required, contact_number,
                    emergency_level, required_date, additional_info, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
                """,
                (
                    request_code,
                    form_data["patient_name"],
                    form_data["blood_group"],
                    form_data["hospital_name"],
                    form_data["state"],
                    form_data["district"],
                    form_data["city"],
                    units_val,
                    normalized_contact,
                    form_data["emergency_level"],
                    form_data["required_date"],
                    form_data["additional_info"],
                ),
            )
            conn.commit()
            conn.close()

            created_request = {
                "request_code": request_code,
                "blood_group": form_data["blood_group"],
                "hospital_name": form_data["hospital_name"],
                "city": form_data["city"],
                "emergency_level": form_data["emergency_level"],
                "units_required": units_val,
                "required_date": form_data["required_date"],
            }
            form_data = {}
            flash(
                f"Blood request submitted successfully! Your unique Blood Request ID is {request_code}.",
                "success",
            )
        else:
            for err in errors:
                flash(err, "error")

    return render_template(
        "request_blood.html",
        form_data=form_data,
        created_request=created_request,
        today_str=date.today().isoformat(),
    )


@app.route("/requests")
def requests_dashboard():
    """Public Blood Request Dashboard displaying active requests with masked patient info."""
    blood_group = clean_text(request.args.get("blood_group"), 5)
    emergency_level = clean_text(request.args.get("emergency_level"), 20)
    location = clean_text(request.args.get("location"), 100)
    status_filter = clean_text(request.args.get("status"), 20)

    query = """
        SELECT id, request_code, patient_name, blood_group, hospital_name,
               state, district, city, units_required, emergency_level,
               required_date, status, created_at
        FROM blood_requests
        WHERE 1 = 1
    """
    params = []

    if status_filter in ("Pending", "Approved", "Fulfilled"):
        query += " AND status = ?"
        params.append(status_filter)
    else:
        # Default: show all active requests (Pending & Approved)
        query += " AND status IN ('Pending', 'Approved')"

    if blood_group in BLOOD_GROUPS:
        query += " AND blood_group = ?"
        params.append(blood_group)
    if emergency_level in EMERGENCY_LEVELS:
        query += " AND emergency_level = ?"
        params.append(emergency_level)
    if location:
        query += """
            AND (
                LOWER(state) LIKE LOWER(?)
                OR LOWER(district) LIKE LOWER(?)
                OR LOWER(city) LIKE LOWER(?)
                OR LOWER(hospital_name) LIKE LOWER(?)
                OR LOWER(request_code) LIKE LOWER(?)
            )
        """
        like_term = f"%{location}%"
        params.extend([like_term, like_term, like_term, like_term, like_term])

    query += """
        ORDER BY
            CASE emergency_level
                WHEN 'Critical' THEN 1
                WHEN 'Urgent' THEN 2
                ELSE 3
            END,
            id DESC
    """

    conn = get_db_connection()
    blood_requests = conn.execute(query, params).fetchall()
    critical_count = conn.execute(
        "SELECT COUNT(*) FROM blood_requests WHERE emergency_level = 'Critical' AND status IN ('Pending', 'Approved')"
    ).fetchone()[0]
    conn.close()

    filters = {
        "blood_group": blood_group,
        "emergency_level": emergency_level,
        "location": location,
        "status": status_filter,
    }

    return render_template(
        "requests_dashboard.html",
        blood_requests=blood_requests,
        filters=filters,
        critical_count=critical_count,
    )


@app.route("/about")
def about():
    """About Us page with project mission, how it works, eligibility, and rural/urban impact."""
    return render_template("about.html", compatibility_chart=COMPATIBILITY_CHART)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    """Contact Us page saving messages in SQLite contact_messages table."""
    form_data = {}

    if request.method == "POST":
        if not validate_csrf():
            flash("Security token expired or invalid. Please submit the form again.", "error")
            return redirect(url_for("contact"))

        form_data = {
            "sender_name": clean_text(request.form.get("sender_name"), 100),
            "email": clean_text(request.form.get("email"), 120).lower(),
            "subject": clean_text(request.form.get("subject"), 150),
            "message": clean_text(request.form.get("message"), 1500),
        }

        errors = []
        if len(form_data["sender_name"]) < 2:
            errors.append("Please enter your name.")
        if not is_valid_email(form_data["email"]):
            errors.append("Please enter a valid email address.")
        if len(form_data["subject"]) < 3:
            errors.append("Please enter a subject.")
        if len(form_data["message"]) < 10:
            errors.append("Please enter a message of at least 10 characters.")

        if not errors:
            conn = get_db_connection()
            conn.execute(
                """
                INSERT INTO contact_messages (sender_name, email, subject, message, status)
                VALUES (?, ?, ?, ?, 'Unread')
                """,
                (
                    form_data["sender_name"],
                    form_data["email"],
                    form_data["subject"],
                    form_data["message"],
                ),
            )
            conn.commit()
            conn.close()
            flash(
                "Your message has been sent successfully. Our coordination team will review it shortly.",
                "success",
            )
            return redirect(url_for("contact"))

        for err in errors:
            flash(err, "error")

    return render_template("contact.html", form_data=form_data)


# ---------------------------------------------------------------------------
# Admin Authentication & Protected Management Routes
# ---------------------------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Secure admin login using Werkzeug password hash verification."""
    if session.get("admin_id"):
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        if not validate_csrf():
            flash("Security token expired or invalid. Please try again.", "error")
            return redirect(url_for("admin_login"))

        username = clean_text(request.form.get("username"), 60)
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Please enter both username and password.", "error")
            return render_template("admin_login.html")

        conn = get_db_connection()
        admin_user = conn.execute(
            "SELECT * FROM admin WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if admin_user and check_password_hash(admin_user["password_hash"], password):
            session["admin_id"] = admin_user["id"]
            session["admin_username"] = admin_user["username"]
            session["admin_name"] = admin_user["full_name"]
            flash(f"Welcome back, {admin_user['full_name']}.", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    """Log out admin and clear admin session keys."""
    if not validate_csrf():
        abort(400)
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    session.pop("admin_name", None)
    flash("You have been logged out securely.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    """Protected Admin Dashboard for managing donors, blood requests, connections, and messages."""
    conn = get_db_connection()

    donors = conn.execute("SELECT * FROM donors ORDER BY id DESC").fetchall()
    blood_requests = conn.execute(
        """
        SELECT * FROM blood_requests
        ORDER BY
            CASE emergency_level
                WHEN 'Critical' THEN 1
                WHEN 'Urgent' THEN 2
                ELSE 3
            END,
            id DESC
        """
    ).fetchall()
    connections = conn.execute(
        """
        SELECT c.*,
               d.full_name AS donor_name,
               d.blood_group AS donor_blood_group,
               r.request_code AS target_request_code,
               r.blood_group AS target_request_blood_group
        FROM connection_requests c
        LEFT JOIN donors d ON c.donor_id = d.id
        LEFT JOIN blood_requests r ON c.blood_request_id = r.id
        ORDER BY c.id DESC
        """
    ).fetchall()
    messages = conn.execute(
        "SELECT * FROM contact_messages ORDER BY id DESC"
    ).fetchall()

    # Summary statistics
    summary = {
        "total_donors": len(donors),
        "available_donors": sum(1 for d in donors if d["availability_status"] == "Available"),
        "total_requests": len(blood_requests),
        "pending_requests": sum(1 for r in blood_requests if r["status"] == "Pending"),
        "approved_requests": sum(1 for r in blood_requests if r["status"] == "Approved"),
        "critical_active": sum(
            1
            for r in blood_requests
            if r["emergency_level"] == "Critical" and r["status"] in ("Pending", "Approved")
        ),
        "fulfilled_requests": sum(1 for r in blood_requests if r["status"] == "Fulfilled"),
        "pending_connections": sum(1 for c in connections if c["status"] == "Pending Review"),
        "unread_messages": sum(1 for m in messages if m["status"] == "Unread"),
    }

    # Blood group distribution for stats summary
    blood_group_counts = {bg: 0 for bg in BLOOD_GROUPS}
    for d in donors:
        if d["blood_group"] in blood_group_counts:
            blood_group_counts[d["blood_group"]] += 1

    conn.close()

    return render_template(
        "admin_dashboard.html",
        donors=donors,
        blood_requests=blood_requests,
        connections=connections,
        messages=messages,
        summary=summary,
        blood_group_counts=blood_group_counts,
        request_statuses=REQUEST_STATUSES,
    )


@app.route("/admin/request/<int:req_id>/status", methods=["POST"])
@admin_required
def admin_update_request_status(req_id):
    """Approve, reject, fulfill, or update a blood request's status."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    new_status = clean_text(request.form.get("status"), 20)
    if new_status not in REQUEST_STATUSES:
        flash("Invalid request status selected.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute(
        "UPDATE blood_requests SET status = ? WHERE id = ?",
        (new_status, req_id),
    )
    conn.commit()
    conn.close()
    flash(f"Blood request status updated to '{new_status}'.", "success")
    return redirect(url_for("admin_dashboard") + "#requests-section")


@app.route("/admin/request/<int:req_id>/delete", methods=["POST"])
@admin_required
def admin_delete_request(req_id):
    """Delete a blood request record."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute("DELETE FROM blood_requests WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()
    flash("Blood request deleted.", "success")
    return redirect(url_for("admin_dashboard") + "#requests-section")


@app.route("/admin/donor/<int:donor_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_donor_availability(donor_id):
    """Toggle a donor's availability between Available and Unavailable."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    donor = conn.execute(
        "SELECT availability_status FROM donors WHERE id = ?", (donor_id,)
    ).fetchone()
    if donor:
        new_status = (
            "Unavailable" if donor["availability_status"] == "Available" else "Available"
        )
        conn.execute(
            "UPDATE donors SET availability_status = ? WHERE id = ?",
            (new_status, donor_id),
        )
        conn.commit()
        flash(f"Donor availability updated to '{new_status}'.", "success")
    conn.close()
    return redirect(url_for("admin_dashboard") + "#donors-section")


@app.route("/admin/donor/<int:donor_id>/delete", methods=["POST"])
@admin_required
def admin_delete_donor(donor_id):
    """Delete duplicate or fake donor registrations."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute("DELETE FROM donors WHERE id = ?", (donor_id,))
    conn.commit()
    conn.close()
    flash("Donor record removed.", "success")
    return redirect(url_for("admin_dashboard") + "#donors-section")


@app.route("/admin/connection/<int:conn_id>/status", methods=["POST"])
@admin_required
def admin_update_connection_status(conn_id):
    """Update safe connection request status."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    new_status = clean_text(request.form.get("status"), 30)
    if new_status not in ("Pending Review", "Connected", "Closed"):
        flash("Invalid connection status.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute(
        "UPDATE connection_requests SET status = ? WHERE id = ?",
        (new_status, conn_id),
    )
    conn.commit()
    conn.close()
    flash(f"Connection status updated to '{new_status}'.", "success")
    return redirect(url_for("admin_dashboard") + "#connections-section")


@app.route("/admin/message/<int:msg_id>/read", methods=["POST"])
@admin_required
def admin_mark_message_read(msg_id):
    """Mark a contact message as Read."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute("UPDATE contact_messages SET status = 'Read' WHERE id = ?", (msg_id,))
    conn.commit()
    conn.close()
    flash("Message marked as read.", "success")
    return redirect(url_for("admin_dashboard") + "#messages-section")


@app.route("/admin/message/<int:msg_id>/delete", methods=["POST"])
@admin_required
def admin_delete_message(msg_id):
    """Delete a contact message."""
    if not validate_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    conn.execute("DELETE FROM contact_messages WHERE id = ?", (msg_id,))
    conn.commit()
    conn.close()
    flash("Contact message deleted.", "success")
    return redirect(url_for("admin_dashboard") + "#messages-section")


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode, host="0.0.0.0", port=port)
