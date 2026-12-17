"""
LifeLine - Community Blood Donor & Acceptor Finder
SQLite database setup, schema initialization, and helper functions.
"""

import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "lifeline.db"))

BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
EMERGENCY_LEVELS = ("Normal", "Urgent", "Critical")
AVAILABILITY_OPTIONS = ("Available", "Unavailable")
REQUEST_STATUSES = ("Pending", "Approved", "Fulfilled", "Rejected")
CONNECTION_STATUSES = ("Direct Connected", "Donor En Route", "Donation Completed", "Closed")


def get_db_connection():
    """Create and return a SQLite database connection with Row factory."""
    db_dir = os.path.dirname(os.path.abspath(DATABASE_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initialize all required SQLite tables and seed initial fictional sample records."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Donors Table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            age INTEGER NOT NULL CHECK(age >= 18),
            gender TEXT NOT NULL,
            mobile TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            blood_group TEXT NOT NULL,
            state TEXT NOT NULL,
            district TEXT NOT NULL,
            city_village TEXT NOT NULL,
            last_donation_date TEXT DEFAULT '',
            availability_status TEXT NOT NULL DEFAULT 'Available',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # 2. Blood Requests Table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS blood_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_code TEXT NOT NULL UNIQUE,
            patient_name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            hospital_name TEXT NOT NULL,
            state TEXT NOT NULL,
            district TEXT NOT NULL,
            city TEXT NOT NULL,
            units_required INTEGER NOT NULL CHECK(units_required >= 1),
            contact_number TEXT NOT NULL,
            emergency_level TEXT NOT NULL DEFAULT 'Normal',
            required_date TEXT NOT NULL,
            additional_info TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # 3. Admin Table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # 4. Contact Messages Table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Unread',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # 5. Direct Connection Requests Table (connects donor & patient directly without admin mediation)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS connection_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference_code TEXT NOT NULL UNIQUE,
            target_type TEXT NOT NULL CHECK(target_type IN ('donor', 'blood_request')),
            donor_id INTEGER,
            blood_request_id INTEGER,
            requester_name TEXT NOT NULL,
            requester_phone TEXT NOT NULL,
            requester_email TEXT DEFAULT '',
            hospital_or_city TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Direct Connected',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE CASCADE,
            FOREIGN KEY (blood_request_id) REFERENCES blood_requests(id) ON DELETE CASCADE
        );
        """
    )

    # 6. Direct Donor-Patient Chat Messages Table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS direct_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            connection_id INTEGER NOT NULL,
            sender_role TEXT NOT NULL CHECK(sender_role IN ('donor', 'patient')),
            sender_name TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (connection_id) REFERENCES connection_requests(id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()
    seed_initial_data(conn)
    conn.close()


def seed_initial_data(conn):
    """Insert default admin and fictional sample data if tables are empty."""
    cursor = conn.cursor()

    # Seed default Admin account
    admin_count = cursor.execute("SELECT COUNT(*) FROM admin").fetchone()[0]
    if admin_count == 0:
        default_admin_user = os.environ.get("LIFELINE_ADMIN_USERNAME", "admin")
        default_admin_pass = os.environ.get("LIFELINE_ADMIN_PASSWORD", "LifeLine@2026")
        cursor.execute(
            """
            INSERT INTO admin (username, password_hash, full_name)
            VALUES (?, ?, ?)
            """,
            (
                default_admin_user,
                generate_password_hash(default_admin_pass),
                "LifeLine Coordinator",
            ),
        )

    # Seed fictional sample donors for initial testing
    donor_count = cursor.execute("SELECT COUNT(*) FROM donors").fetchone()[0]
    if donor_count == 0:
        sample_donors = [
            (
                "Aarav Sharma",
                24,
                "Male",
                "9810000101",
                "aarav.sharma@example.org",
                "O+",
                "Maharashtra",
                "Pune",
                "Kothrud",
                "2026-07-14",
                "Available",
            ),
            (
                "Priya Nair",
                27,
                "Female",
                "9810000102",
                "priya.nair@example.org",
                "A+",
                "Karnataka",
                "Bengaluru Urban",
                "Indiranagar",
                "2026-06-20",
                "Available",
            ),
            (
                "Rohan Deshmukh",
                22,
                "Male",
                "9810000103",
                "rohan.d@example.org",
                "B+",
                "Maharashtra",
                "Mumbai",
                "Andheri West",
                "2026-08-05",
                "Available",
            ),
            (
                "Sneha Kulkarni",
                29,
                "Female",
                "9810000104",
                "sneha.k@example.org",
                "O-",
                "Maharashtra",
                "Pune",
                "Shivajinagar",
                "2026-05-11",
                "Available",
            ),
            (
                "Karthik Reddy",
                26,
                "Male",
                "9810000105",
                "karthik.r@example.org",
                "AB+",
                "Telangana",
                "Hyderabad",
                "Madhapur",
                "2026-09-02",
                "Available",
            ),
            (
                "Meera Krishnan",
                31,
                "Female",
                "9810000106",
                "meera.k@example.org",
                "A-",
                "Tamil Nadu",
                "Chennai",
                "Adyar",
                "2026-10-18",
                "Unavailable",
            ),
            (
                "Vikram Patel",
                25,
                "Male",
                "9810000107",
                "vikram.patel@example.org",
                "B-",
                "Gujarat",
                "Ahmedabad",
                "Navrangpura",
                "2026-04-30",
                "Available",
            ),
            (
                "Ananya Verma",
                21,
                "Female",
                "9810000108",
                "ananya.v@example.org",
                "AB-",
                "Delhi",
                "New Delhi",
                "Dwarka",
                "",
                "Available",
            ),
            (
                "Siddharth Menon",
                33,
                "Male",
                "9810000109",
                "siddharth.m@example.org",
                "O+",
                "Kerala",
                "Ernakulam",
                "Aluva",
                "2026-07-28",
                "Available",
            ),
            (
                "Pooja Joshi",
                28,
                "Female",
                "9810000110",
                "pooja.joshi@example.org",
                "A+",
                "Maharashtra",
                "Nashik",
                "Sinnar",
                "2026-08-19",
                "Available",
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO donors (
                full_name, age, gender, mobile, email, blood_group,
                state, district, city_village, last_donation_date, availability_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_donors,
        )

    # Seed fictional sample blood requests
    req_count = cursor.execute("SELECT COUNT(*) FROM blood_requests").fetchone()[0]
    if req_count == 0:
        sample_requests = [
            (
                "LL-REQ-1001",
                "Ramesh Kulkarni",
                "O-",
                "Sahyadri Specialty Hospital",
                "Maharashtra",
                "Pune",
                "Deccan Gymkhana",
                2,
                "9820000201",
                "Critical",
                "2026-12-09",
                "Emergency trauma surgery scheduled. Hospital blood bank verification required.",
                "Approved",
            ),
            (
                "LL-REQ-1002",
                "Lakshmi Devi",
                "B+",
                "St. John's Medical College Hospital",
                "Karnataka",
                "Bengaluru Urban",
                "Koramangala",
                3,
                "9820000202",
                "Urgent",
                "2026-12-10",
                "Scheduled cardiac procedure. Please coordinate through hospital blood bank counter.",
                "Approved",
            ),
            (
                "LL-REQ-1003",
                "Arjun Nair",
                "A+",
                "Apollo Hospitals",
                "Tamil Nadu",
                "Chennai",
                "Greams Road",
                1,
                "9820000203",
                "Normal",
                "2026-12-14",
                "Routine oncology transfusion support.",
                "Pending",
            ),
            (
                "LL-REQ-1004",
                "Sunita Rao",
                "AB-",
                "NIMS Hospital",
                "Telangana",
                "Hyderabad",
                "Punjagutta",
                2,
                "9820000204",
                "Critical",
                "2026-12-09",
                "ICU support needed immediately. Compatible cross-matching required.",
                "Approved",
            ),
            (
                "LL-REQ-1005",
                "Mahesh Patil",
                "O+",
                "Rural Community Health Centre",
                "Maharashtra",
                "Nashik",
                "Sinnar",
                2,
                "9820000205",
                "Urgent",
                "2026-12-05",
                "Successfully coordinated with local volunteer donor.",
                "Fulfilled",
            ),
            (
                "LL-REQ-1006",
                "Kavita Shah",
                "B-",
                "Civil Hospital",
                "Gujarat",
                "Ahmedabad",
                "Asarwa",
                1,
                "9820000206",
                "Normal",
                "2026-12-03",
                "Completed after hospital cross-match screening.",
                "Fulfilled",
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO blood_requests (
                request_code, patient_name, blood_group, hospital_name,
                state, district, city, units_required, contact_number,
                emergency_level, required_date, additional_info, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_requests,
        )

    # Seed fictional sample contact message
    msg_count = cursor.execute("SELECT COUNT(*) FROM contact_messages").fetchone()[0]
    if msg_count == 0:
        cursor.execute(
            """
            INSERT INTO contact_messages (sender_name, email, subject, message, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "NSS College Coordinator",
                "nss.unit@example.org",
                "Campus Blood Donation Drive Collaboration",
                "We would like to partner with LifeLine to register student volunteers for our upcoming campus blood donation camp.",
                "Unread",
            ),
        )

    # Seed sample direct connection records
    conn_count = cursor.execute("SELECT COUNT(*) FROM connection_requests").fetchone()[0]
    if conn_count == 0:
        cursor.executemany(
            """
            INSERT INTO connection_requests (
                reference_code, target_type, donor_id, blood_request_id,
                requester_name, requester_phone, requester_email,
                hospital_or_city, message, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "LL-CON-5001",
                    "donor",
                    1,
                    None,
                    "District Blood Bank Desk",
                    "9830000301",
                    "bloodbank@example.org",
                    "Pune City Hospital",
                    "Urgent requirement for O+ blood unit at Pune City Hospital. Please call or reply directly.",
                    "Direct Connected",
                ),
                (
                    "LL-CON-5002",
                    "blood_request",
                    None,
                    1,
                    "Sneha Kulkarni (O- Donor)",
                    "9810000104",
                    "sneha.k@example.org",
                    "Shivajinagar, Pune",
                    "I am O- and located nearby in Shivajinagar. Ready to come to Sahyadri Hospital today.",
                    "Direct Connected",
                ),
            ],
        )

    # Seed sample direct donor-patient messages
    dm_count = cursor.execute("SELECT COUNT(*) FROM direct_messages").fetchone()[0]
    if dm_count == 0:
        first_conn = cursor.execute(
            "SELECT id, requester_name, message FROM connection_requests ORDER BY id ASC LIMIT 1"
        ).fetchone()
        if first_conn:
            cursor.execute(
                """
                INSERT INTO direct_messages (connection_id, sender_role, sender_name, message)
                VALUES (?, ?, ?, ?)
                """,
                (
                    first_conn["id"],
                    "patient",
                    first_conn["requester_name"],
                    first_conn["message"],
                ),
            )
            cursor.execute(
                """
                INSERT INTO direct_messages (connection_id, sender_role, sender_name, message)
                VALUES (?, ?, ?, ?)
                """,
                (
                    first_conn["id"],
                    "donor",
                    "Aarav Sharma",
                    "Hello, I am available in Kothrud and can reach Pune City Hospital within 30 minutes.",
                ),
            )

    conn.commit()
