import streamlit as st
import sqlite3
import hashlib

# Function to create the database
def create_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()

# Function to hash passwords
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Function to add user
def add_user(username, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hash_password(password)))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# Function to validate user
def validate_user(username, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE username = ?", (username,))
    result = cursor.fetchone()
    conn.close()
    if result and result[0] == hash_password(password):
        return True
    return False

# Main function
def main():
    st.set_page_config(page_title="Login", page_icon="🔒", layout="centered")

    # Session state for toggling between login and sign-up pages
    if "signup_mode" not in st.session_state:
        st.session_state.signup_mode = False  # False means login page is shown first

    def add_bg_from_url():
        st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("https://source.unsplash.com/1600x900/?technology,abstract");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            background-attachment: fixed;
        }}
        
        /* Centered login box */
        .login-container {{
            max-width: 400px;
            margin: auto;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.9); /* White background with transparency */
            border-radius: 10px;
            box-shadow: 0px 4px 10px rgba(0, 0, 0, 0.1);
            text-align: center;
        }}

        .login-container h2 {{
            color: #333;
            font-weight: bold;
        }}

        .signup-text {{
            text-align: center;
            margin-top: 10px;
        }}

        .signup-text a {{
            color: #007BFF;
            text-decoration: none;
            font-weight: bold;
        }}

        .signup-text a:hover {{
            text-decoration: underline;
        }}

        </style>
        """,
        unsafe_allow_html=True
    )

    # Call function to set background
    add_bg_from_url()
    
    st.markdown("<br>", unsafe_allow_html=True)  # Adds a small gap
    st.markdown("<h2 style='text-align: center; font-weight: bold;'>NSE Report Downloader</h2>", unsafe_allow_html=True)
    st.markdown("<hr>", unsafe_allow_html=True)  # Optional: Adds a thin line for separation


    if not st.session_state.signup_mode:
        # LOGIN PAGE
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit = st.form_submit_button("Login", help="Click to log in")

        if submit:
            if validate_user(username, password):
                st.success(f"Welcome {username}!")
            else:
                st.error("Invalid username or password")

        # Link to switch to Sign Up page
        if st.button("Don't have an account? Sign Up"):
            st.session_state.signup_mode = True
            st.rerun()

    else:
        # SIGN-UP PAGE
        with st.form("signup_form"):
            new_user = st.text_input("Username", placeholder="Choose a username")
            new_password = st.text_input("Password", type="password", placeholder="Create a password")
            submit = st.form_submit_button("Sign Up")

        if submit:
            if add_user(new_user, new_password):
                st.success("Account created successfully! You can now log in.")
                st.session_state.signup_mode = False
                st.rerun()
            else:
                st.error("Username already exists. Try another.")

        # Link to switch back to Login page
        if st.button("Already have an account? Login"):
            st.session_state.signup_mode = False
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# Run the app
if __name__ == "__main__":
    create_db()
    main()
