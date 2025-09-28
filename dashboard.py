import streamlit as st
import sqlite3
import hashlib
import re
import os
import os
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"  # Disable TensorFlow optimizations
os.environ["TF_USE_CUDNN"] = "0"  # Disable GPU delegates
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"  # Force CPU only
os.environ["TF_LITE_USE_XNNPACK"] = "0"  # Disable XNNPACK delegate

import time
import logging
from selenium.webdriver.chrome.service import Service
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    NoSuchElementException,
)

url = "https://www.nseindia.com//all-reports"
# Create the database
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

# Hash password function
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Add user function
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

# Validate user function
def validate_user(username, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE username = ?", (username,))
    result = cursor.fetchone()
    conn.close()
    if result and result[0] == hash_password(password):
        return True
    return False

# Function to download NSE report based on date
def download_nse_report(date):
    download_folder = "reports"
    os.makedirs(download_folder, exist_ok=True)  # Ensure reports directory exists

    # Set up Selenium
    options = webdriver.ChromeOptions()
    prefs = {"download.default_directory": os.path.abspath(download_folder)}
    options.add_experimental_option("prefs", prefs)

    driver = webdriver.Chrome(options=options)
    driver.get(url)

    try:
        # Wait for the date input field to be visible
        date_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "dateField"))
        )
        date_input.clear()
        date_input.send_keys(date)

        # Click the search button
        search_button = driver.find_element(By.ID, "searchButton")
        search_button.click()

        # Wait for results to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "download-link"))
        )

        # Find all download links and click them
        download_links = driver.find_elements(By.CLASS_NAME, "download-link")
        for link in download_links:
            link.click()

        st.success(f"Reports for {date} downloaded successfully!")
    
    except Exception as e:
        st.error(f"Error downloading report: {e}")
    
    finally:
        driver.quit()

# Main function         
def main():
    st.set_page_config(page_title="NSE Report Downloader", page_icon="📊", layout="centered")

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "signup_mode" not in st.session_state:
        st.session_state.signup_mode = False

    # Show login/signup or dashboard
    if not st.session_state.authenticated:
        if not st.session_state.signup_mode:
            # LOGIN PAGE
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submit = st.form_submit_button("Login")

            if submit:
                if validate_user(username, password):
                    st.session_state.authenticated = True
                    st.session_state.username = username
                    st.experimental_rerun()
                else:
                    st.error("Invalid username or password")

            if st.button("Don't have an account? Sign Up"):
                st.session_state.signup_mode = True
                st.experimental_rerun()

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
                    st.experimental_rerun()
                else:
                    st.error("Username already exists. Try another.")

            if st.button("Already have an account? Login"):
                st.session_state.signup_mode = False
                st.experimental_rerun()

    else:
        # DASHBOARD PAGE
        st.markdown("<h2 style='text-align: center;'>📊 NSE Report Downloader</h2>", unsafe_allow_html=True)
        st.write(f"**Welcome, {st.session_state.username}!**")
        
        selected_date = st.date_input("Select Date", datetime.date.today())
        formatted_date = selected_date.strftime("%d%m%Y")  # Convert to DDMMYYYY

        if st.button("Download Report"):
            download_nse_report(formatted_date)

        if st.button("Logout"):
            st.session_state.authenticated = False
            st.experimental_rerun()

# Run the app
if __name__ == "__main__":
    create_db()
    main()
