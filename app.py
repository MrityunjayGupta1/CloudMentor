
import streamlit as st
import sqlite3
import hashlib
import secrets
import hmac
import re
import base64

from pathlib import Path

# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="DevOps Learning Hub",
    page_icon="🚀",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
NOTES_DIR = BASE_DIR / "notes"
DB_PATH = DATA_DIR / "users.db"

DATA_DIR.mkdir(exist_ok=True)

TOPICS = ["Linux", "AWS", "GitHub"]

# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

def get_connection():
    return sqlite3.connect(DB_PATH)


def create_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


create_database()

# ==========================================
# 3. PASSWORD HASHING
# ==========================================

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)
    else:
        salt = bytes.fromhex(salt)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000
    )

    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, salt):
    calculated_hash, _ = hash_password(password, salt)

    return hmac.compare_digest(
        calculated_hash,
        stored_hash
    )


# ==========================================
# 4. USER REGISTRATION
# ==========================================

def register_user(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
        return False, "Username must be 3-30 characters (letters, numbers or underscore)."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    password_hash, salt = hash_password(password)

    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO users
                (username, email, password_hash, salt)
                VALUES (?, ?, ?, ?)
            """, (username, email, password_hash, salt))

        return True, "Registration successful! Please log in."

    except sqlite3.IntegrityError:
        return False, "Username or email already exists."


# ==========================================
# 5. USER LOGIN
# ==========================================

def authenticate_user(identifier, password):

    identifier = identifier.strip()

    with get_connection() as conn:
        user = conn.execute("""
            SELECT username, password_hash, salt
            FROM users
            WHERE username = ? COLLATE NOCASE
               OR email = ? COLLATE NOCASE
        """, (identifier, identifier)).fetchone()

    if user is None:
        return False

    username, stored_hash, salt = user

    if verify_password(password, stored_hash, salt):
        return username

    return False


# ==========================================
# 6. SESSION MANAGEMENT
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""


# ==========================================
# 7. APPLICATION STYLING
# ==========================================

st.markdown("""
<style>
    .main-title {
        font-size: 38px;
        font-weight: bold;
        color: #2563eb;
    }

    .subtitle {
        font-size: 17px;
        color: gray;
    }

    .topic-card {
        padding: 20px;
        border-radius: 12px;
        background-color: rgba(128,128,128,0.10);
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# 8. LOGIN AND REGISTRATION PAGE
# ==========================================

def login_page():

    st.markdown(
        '<p class="main-title">🚀 DevOps Learning Hub</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="subtitle">Learn Linux | AWS | GitHub | DevOps</p>',
        unsafe_allow_html=True
    )

    st.divider()

    left, center, right = st.columns([1, 2, 1])

    with center:

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "📝 Register"]
        )

        # -------- LOGIN --------

        with login_tab:

            st.subheader("Welcome Back!")

            with st.form("login_form"):

                identifier = st.text_input(
                    "Username or Email"
                )

                password = st.text_input(
                    "Password",
                    type="password"
                )

                login_button = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if login_button:

                if not identifier or not password:
                    st.error("Please enter your login details.")

                else:
                    result = authenticate_user(
                        identifier,
                        password
                    )

                    if result:
                        st.session_state.logged_in = True
                        st.session_state.username = result

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Invalid username/email or password.")

        # -------- REGISTRATION --------

        with register_tab:

            st.subheader("Create Your Account")

            with st.form("register_form"):

                new_username = st.text_input(
                    "Choose Username"
                )

                new_email = st.text_input(
                    "Email Address"
                )

                new_password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                register_button = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if register_button:

                if not all([
                    new_username,
                    new_email,
                    new_password,
                    confirm_password
                ]):
                    st.error("Please fill in all fields.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                else:
                    success, message = register_user(
                        new_username,
                        new_email,
                        new_password
                    )

                    if success:
                        st.success(message)
                    else:
                        st.error(message)


# ==========================================
# 9. DASHBOARD
# ==========================================

def dashboard():

    st.sidebar.title("🚀 DevOps Hub")

    st.sidebar.write(
        f"Welcome, **{st.session_state.username}**"
    )

    st.sidebar.divider()

    selected_topic = st.sidebar.selectbox(
        "Choose Learning Topic",
        TOPICS
    )

    if st.sidebar.button(
        "Logout",
        use_container_width=True
    ):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()

    st.markdown(
        '<p class="main-title">DevOps Learning Dashboard</p>',
        unsafe_allow_html=True
    )

    st.write(
        "Your one-stop destination for learning DevOps technologies."
    )

    # Count PDF files

    total_pdfs = sum(
        len(list((NOTES_DIR / topic).glob("*.pdf")))
        if (NOTES_DIR / topic).exists() else 0
        for topic in TOPICS
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Learning Topics", len(TOPICS))
    col2.metric("Available PDF Notes", total_pdfs)
    col3.metric("Account", st.session_state.username)

    st.divider()

    # Topic cards

    st.subheader("📚 Learning Categories")

    topic_col1, topic_col2, topic_col3 = st.columns(3)

    topic_details = [
        (" Linux", "Commands, permissions and shell scripting"),
        ("☁️WS", "EC2, S3, IAM and cloud infrastructure"),
        (" GitHub", "Git, repositories and GitHub Actions"),
        (" Docker", "Commands, images, containers"),
        (" Kubernetes", "Commands, Architecture, nodes, pods")
    ]

    for col, (title, description) in zip(
        [topic_col1, topic_col2, topic_col3],
        topic_details
    ):
        with col:
            st.markdown(
                f"""
                <div class="topic-card">
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    # ======================================
    # 10. PDF NOTES SECTION
    # ======================================

    st.divider()

    st.header(f"📖 {selected_topic} Study Materials")

    topic_folder = NOTES_DIR / selected_topic

    if not topic_folder.exists():
        topic_folder.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(topic_folder.glob("*.pdf"))

    if not pdf_files:

        st.info(
            f"No PDF notes found in {selected_topic}. "
            "Add PDF files to the corresponding notes folder."
        )

        st.code(
            f"notes/{selected_topic}/your_notes.pdf",
            language="text"
        )

    else:

        st.write(f"Found {len(pdf_files)} PDF file(s).")

        for pdf_file in pdf_files:

            with st.expander(f"📄 {pdf_file.stem}"):

                pdf_data = pdf_file.read_bytes()

                st.download_button(
                    label="⬇️ Download PDF",
                    data=pdf_data,
                    file_name=pdf_file.name,
                    mime="application/pdf",
                    key=f"download_{selected_topic}_{pdf_file.name}"
                )

                # PDF preview

                encoded_pdf = base64.b64encode(
                    pdf_data
                ).decode("utf-8")

                st.components.v1.html(
                    f"""
                    <iframe
                        src="data:application/pdf;base64,{encoded_pdf}"
                        width="100%"
                        height="650"
                        style="border: none;">
                    </iframe>
                    """,
                    height=670,
                    scrolling=True
                )


# ==========================================
# 11. MAIN APPLICATION
# ==========================================

if st.session_state.logged_in:

    dashboard()

else:

    login_page()
