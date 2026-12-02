
import streamlit as st
import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path
from datetime import datetime

# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="DevOps Learning Hub",
    page_icon="🚀",
    layout="wide"
)

APP_TITLE = "DevOps Learning Hub"
DB_FOLDER = Path("data")
DB_PATH = DB_FOLDER / "users.db"
NOTES_FOLDER = Path("notes")

TOPICS = {
    "Linux": "🐧",
    "AWS": "☁️",
    "GitHub": "🐙",
    "Docker": "🐳",
    "Kubernetes": "☸️",
    "Jenkins": "⚙️",
    "Monitoring": "📊"
}

PBKDF2_ITERATIONS = 310000


# --------------------------------------------------
# 2. DATABASE CONFIGURATION
# --------------------------------------------------

def get_connection():
    DB_FOLDER.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def create_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


# --------------------------------------------------
# 3. PASSWORD SECURITY
# --------------------------------------------------

def hash_password(password, salt):
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS
    )
    return password_hash.hex()


def verify_password(password, salt, stored_hash):
    calculated_hash = hash_password(password, salt)
    return hmac.compare_digest(calculated_hash, stored_hash)


# --------------------------------------------------
# 4. USER REGISTRATION
# --------------------------------------------------

def register_user(username, email, password):
    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not password:
        return False, "Please fill in all fields."

    if len(username) < 3:
        return False, "Username must contain at least 3 characters."

    if "@" not in email or "." not in email.split("@")[-1]:
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO users
                (username, email, password_hash, salt, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                username,
                email,
                password_hash,
                salt,
                datetime.now().isoformat(timespec="seconds")
            ))
            conn.commit()

        return True, "Registration successful! Please log in."

    except sqlite3.IntegrityError:
        return False, "Username or email already exists."


# --------------------------------------------------
# 5. USER LOGIN
# --------------------------------------------------

def login_user(username, password):
    username = username.strip()

    with get_connection() as conn:
        user = conn.execute("""
            SELECT username, password_hash, salt
            FROM users
            WHERE username = ? COLLATE NOCASE
        """, (username,)).fetchone()

    if user is None:
        return False

    stored_username, stored_hash, salt = user

    if verify_password(password, salt, stored_hash):
        st.session_state.logged_in = True
        st.session_state.username = stored_username
        return True

    return False


# --------------------------------------------------
# 6. SESSION STATE
# --------------------------------------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""


# --------------------------------------------------
# 7. APPLICATION HEADER
# --------------------------------------------------

def show_header():
    st.title("🚀 DevOps Learning Hub")
    st.caption(
        "Your learning platform for Linux, AWS, GitHub, "
        "Docker, Kubernetes and DevOps technologies."
    )
    st.divider()


# --------------------------------------------------
# 8. LOGIN AND REGISTRATION PAGE
# --------------------------------------------------

def authentication_page():

    show_header()

    st.subheader("Welcome to DevOps Learning Hub")
    st.write(
        "Create an account or log in to access your "
        "DevOps learning materials."
    )

    login_tab, register_tab = st.tabs([
        "🔐 Login",
        "📝 Register"
    ])

    with login_tab:

        st.subheader("Login to your account")

        with st.form("login_form"):

            username = st.text_input("Username")
            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

            if login_button:

                if not username or not password:
                    st.error("Please enter username and password.")

                elif login_user(username, password):
                    st.success("Login successful!")
                    st.rerun()

                else:
                    st.error("Invalid username or password.")

    with register_tab:

        st.subheader("Create a new account")

        with st.form("register_form"):

            new_username = st.text_input("Choose Username")
            new_email = st.text_input("Email Address")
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

                if new_password != confirm_password:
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


# --------------------------------------------------
# 9. MARKDOWN NOTES DISPLAY
# --------------------------------------------------

def display_markdown(file_path):

    try:
        content = file_path.read_text(encoding="utf-8")

        st.markdown(content)

    except UnicodeDecodeError:
        st.error("Unable to read this Markdown file's encoding.")

    except OSError as error:
        st.error(f"Unable to open the file: {error}")


# --------------------------------------------------
# 10. PDF NOTES DISPLAY
# --------------------------------------------------

def display_pdf(file_path):

    try:
        pdf_content = file_path.read_bytes()

        st.download_button(
            label=f"📥 Download {file_path.name}",
            data=pdf_content,
            file_name=file_path.name,
            mime="application/pdf",
            use_container_width=True
        )

    except OSError as error:
        st.error(f"Unable to open the PDF: {error}")


# --------------------------------------------------
# 11. TOPIC-WISE LEARNING CONTENT
# --------------------------------------------------

def show_topic_content(topic):

    topic_folder = NOTES_FOLDER / topic

    st.header(f"{TOPICS.get(topic, '📚')} {topic} Learning")

    st.write(
        f"Explore learning materials and practical examples "
        f"for {topic}."
    )

    if not topic_folder.exists():
        st.warning(
            f"The {topic} notes folder does not exist yet."
        )
        return

    md_files = sorted(topic_folder.glob("*.md"))
    pdf_files = sorted(topic_folder.glob("*.pdf"))

    if not md_files and not pdf_files:
        st.info(
            f"No learning materials found in the {topic} folder. "
            "Add Markdown or PDF files to get started."
        )
        return

    # Display Markdown chapters
    if md_files:

        st.subheader("📖 Learning Chapters")

        selected_md = st.selectbox(
            "Select a chapter",
            md_files,
            format_func=lambda file: file.stem.replace(
                "_", " "
            ).replace("-", " ").title(),
            key=f"markdown_{topic}"
        )

        if selected_md:

            st.divider()

            display_markdown(selected_md)

    # Display PDF resources
    if pdf_files:

        st.divider()
        st.subheader("📄 PDF Resources")

        for pdf_file in pdf_files:

            with st.expander(f"📕 {pdf_file.name}"):

                display_pdf(pdf_file)


# --------------------------------------------------
# 12. DASHBOARD
# --------------------------------------------------

def dashboard():

    show_header()

    # Sidebar
    st.sidebar.title("🚀 Learning Menu")

    st.sidebar.success(
        f"Logged in as {st.session_state.username}"
    )

    selected_topic = st.sidebar.selectbox(
        "Choose a learning topic",
        list(TOPICS.keys())
    )

    st.sidebar.divider()

    if st.sidebar.button(
        "🚪 Logout",
        use_container_width=True
    ):

        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()

    # Main dashboard
    st.subheader(
        f"Welcome, {st.session_state.username}! 👋"
    )

    st.write(
        "Select a topic from the sidebar to start learning."
    )

    st.divider()

    show_topic_content(selected_topic)


# --------------------------------------------------
# 13. APPLICATION ENTRY POINT
# --------------------------------------------------

def main():

    create_database()

    if st.session_state.logged_in:
        dashboard()
    else:
        authentication_page()


if __name__ == "__main__":
    main()
