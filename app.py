import base64
import streamlit as st
import sqlite3
import bcrypt

# ✅ Set Page Configuration
st.set_page_config(page_title="Automation Bot", layout="centered")

# ✅ Connect to Database (Allow multi-threading)
conn = sqlite3.connect("users.db", check_same_thread=False)
c = conn.cursor()
c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
''')
conn.commit()

# ✅ Function to Hash Passwords
def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

# ✅ Function to Verify Passwords
def verify_password(password, hashed_password):
    return bcrypt.checkpw(password.encode(), hashed_password.encode())

# ✅ Function to Add User
def add_user(username, email, password):
    hashed_pw = hash_password(password)
    try:
        c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username.lower(), email, hashed_pw))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # User already exists

# ✅ Function to Check if User Exists
def check_user(username):
    c.execute("SELECT username, password FROM users WHERE username=?", (username.lower(),))
    return c.fetchone()

# ✅ Background Image Setup
def get_base64_image(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except FileNotFoundError:
        return ""

image_path = "D:/nse/stock.jpeg"
base64_image = get_base64_image(image_path)

# ✅ Hide Sidebar
st.markdown("""
    <style>
        [data-testid="stSidebarNav"] {display: none;}
    </style>
""", unsafe_allow_html=True)

# ✅ Apply Background Image
if base64_image:
    st.markdown(f"""
        <style>
        .stApp {{
            background: linear-gradient(rgba(0,0,0,0.6), rgba(0,0,0,0.6)), url("data:image/jpeg;base64,{base64_image}") no-repeat center center fixed;
            background-size: cover;
        }}
        .stTabs {{
            background: rgba(255, 255, 255, 0.9);
            padding: 20px;
            border-radius: 10px;
        }}
        </style>
    """, unsafe_allow_html=True)

# ✅ Streamlit UI
st.markdown("<h2 style='text-align: center; color: #A7FF83;'>NSE Report Downloader</h2>", unsafe_allow_html=True)

# ✅ Tabs for Login and Signup
tab1, tab2 = st.tabs(["🔓 Login", "📝 Signup"])

# ✅ LOGIN PAGE
with tab1:
    st.subheader("Login to Your Account")
    username = st.text_input("Username", key="login_user")
    password = st.text_input("Password", type="password", key="login_pass")

    if st.button("Login", use_container_width=True):
        user = check_user(username)
        if user:
            stored_username, stored_hashed_password = user  # ✅ Fix: Retrieve username and hashed password
            if verify_password(password, stored_hashed_password):
                st.success(f"Welcome back, {stored_username}! 🎉")
                st.session_state["authenticated"] = True
                st.session_state["user"] = stored_username
                
                # ✅ Switch to Dashboard
                st.switch_page("D:/nse/pages/dashboard.py")  
            else:
                st.error("Invalid password ❌")
        else:
            st.error("User does not exist ❌")

# ✅ SIGNUP PAGE
with tab2:
    st.subheader("Create a New Account")
    email = st.text_input("Enter your Email:", placeholder="example@example.com")
    new_username = st.text_input("Choose a Username", key="signup_user")
    new_password = st.text_input("Choose a Password", type="password", key="signup_pass")
    confirm_password = st.text_input("Confirm Password", type="password", key="confirm_pass")

    if st.button("Signup", use_container_width=True):
        if check_user(new_username):
            st.warning("Username already taken! 🚨")
        elif new_password != confirm_password:
            st.error("Passwords do not match ❌")
        elif len(new_password) < 6:
            st.warning("Password must be at least 6 characters long ⚠️")
        else:
            success = add_user(new_username, email, new_password)
            if success:
                st.success("Account created successfully! 🎉 You can now login.")
            else:
                st.error("Email already registered. Try logging in!")

# ✅ Show Logged-in State
if "authenticated" in st.session_state and st.session_state["authenticated"]:
    st.sidebar.success(f"Logged in as {st.session_state['user']} ✅")
    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.clear()  # ✅ Logout mechanism
