from datetime import datetime
import pandas as pd
import base64
import streamlit as st
import os
import matplotlib.pyplot as plt
from collections import Counter
from nsebot import NSEBOT

# Check if user is authenticated
if "authenticated" not in st.session_state or not st.session_state["authenticated"]:
    st.warning("You must log in first! 🚨")
    st.stop()

# Initialize NSEBOT
bot = NSEBOT()

# Define the reports folder
REPORTS_FOLDER = "D:/nse/reports"
LOG_FILE_PATH="D:/nse/nse_downloader.log"
# Possible file extensions (including those with zero files)
ALL_EXTENSIONS = [".csv", ".dat", ".dbf", ".doc", ".pdf", ".txt", ".xls", ".zip"]

# Convert image to Base64 for CSS background
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

image_path = "D:/nse/resized_image1.png"  # Your image path
base64_image = get_base64_image(image_path)

# CSS for Background Image
background_style = f"""
<style>
.stApp {{
    background: linear-gradient(rgba(0,0,0,0.6), rgba(0,0,0,0.6)), url("data:image/jpeg;base64,{base64_image}") no-repeat center center fixed;
    background-size: cover;
}}
.stContainer {{
    background: rgba(0, 0, 0, 0.7);  /* Dark Transparent Background */
    padding: 20px;
    border-radius: 10px;
    margin-bottom: 10px;
}}
</style>
"""
st.markdown(background_style, unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #FFD700;'>NSE-BOT DASHBOARD</h2>", unsafe_allow_html=True)

background_style = """
<style>
/* Global text color set to white */
html, body, .stApp {
    color: white;
}

/* Optional: Ensure inputs and buttons are readable */
input, textarea, select, button {
    color: black !important;
}

/* Ensure tabs text color is also white */
.stTabs [data-baseweb="tab"] {
    color: white !important;
}

/* Change the label color of inputs */
label {
    color: white !important;
}

</style>
"""
st.markdown(background_style, unsafe_allow_html=True)

# **Create Tabs**
tab1, tab2, tab3, tab4 = st.tabs(["🏠 Home", "📊 Summary","📜 Activity","📈 Stock Analysis"])

# **Home Tab (Manual & Scheduled Download)**
with tab1:
    
    col1, col2 = st.columns(2)

    # **Manual Download Section**
    with col1:
        with st.container():
            st.markdown("<h3 style='text-align: center; color:#37f531;'>📥 Manual Download</h3>", unsafe_allow_html=True)
            if st.button("⬇️ Download Now", use_container_width=True):
                bot.download_reports()
                st.success("✅ Reports downloaded successfully!")

    # **Scheduler Section**
    with col2:
        with st.container():
            st.markdown("<h3 style='text-align: center; color:#37f531;'>📅 Schedule Download</h3>", unsafe_allow_html=True)
            schedule_time = st.time_input("Select Time for Daily Download")
            schedule_date = st.date_input("📅 Select Date for Scheduled Download")
            email = st.text_input("Enter your email for notifications")
            if st.button("📌 Schedule download", use_container_width=True):
                message=bot.schedule_download(schedule_date, schedule_time, email)
                st.success(message)
with tab2:
    st.markdown("<h4 style='text-align: center; color:#37f531;'>📊 Report Files Distribution</h4>", unsafe_allow_html=True)

    if os.path.exists(REPORTS_FOLDER):
    # Collect all file extensions from the report folder
        files = [file for _, _, filenames in os.walk(REPORTS_FOLDER) for file in filenames]
        file_extensions = [os.path.splitext(file)[1] for file in files]

        # Count occurrences of each extension
        extension_counts = Counter(file_extensions)

    # Ensure all extensions are displayed, even if count is zero
        for ext in ALL_EXTENSIONS:
            extension_counts.setdefault(ext, 0)

    # Configure Matplotlib for dark theme (White text)
        plt.rcParams.update({
            "text.color": "white",
            "axes.labelcolor": "white",
            "xtick.color": "white",
            "ytick.color": "white"
        })

    # Create Horizontal Bar Chart
        fig, ax = plt.subplots(figsize=(6, 4), facecolor="none")
        bars = ax.barh(
            list(extension_counts.keys()), 
            list(extension_counts.values()), 
            color=['blue', 'red', 'green', 'yellow', 'purple', 'orange', 'pink', 'cyan']
        )

    # Annotate bars with actual counts
        for bar, count in zip(bars, extension_counts.values()):
            ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height()/2, str(count),
                    va='center', fontsize=12, fontweight='bold', color='white')

    # Labeling and styling
        ax.set_xlabel("Count")
        ax.set_ylabel("File Extensions")
        ax.set_title("File Type Distribution")
        ax.set_xlim(0, max(extension_counts.values()) + 2)  # Ensure space for text
        ax.set_facecolor("none")  # Transparent background

    # Display in Streamlit
        st.pyplot(fig, transparent=True)
    else:
        st.warning("⚠️ Reports folder not found. Please download reports first.")
 
# **Activity Tab (Log File Viewer)**
# **Activity Tab (Log File Viewer)**
# **Activity Tab (Log File Viewer)**
# **Activity Tab (Log File Viewer)**
with tab3:
    st.markdown("<h4 style='text-align: center; color:#37f531;'>📜 Activity Log</h4>", unsafe_allow_html=True)

    if os.path.exists(LOG_FILE_PATH):
        with open(LOG_FILE_PATH, "r", encoding="utf-8") as log_file:
            log_content = log_file.read()  # Read the entire file content

        if log_content.strip():  # Check if log file is not empty
            # Custom CSS for fully transparent text area
            log_css = """
            <style>
            .log-container {
                background: none !important;  /* Fully transparent */
                color: white !important;  /* Ensure text is white */
                font-family: monospace;
                font-size: 14px;
                border: none !important;  /* No borders */
                padding: 10px;
                overflow: auto;
                max-height: 500px; /* Limit height with scrolling */
            }
            </style>
            """
            st.markdown(log_css, unsafe_allow_html=True)

            # Display log content using markdown with preformatted text
            st.markdown(f"<div class='log-container'>{log_content.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)

    else:
        st.warning("⚠️ Log file not found. Please check the path.")

with tab4:
    st.markdown("""
        <style>
        .transparent-container {
            background: rgba(0, 0, 0, 0.7); /* Semi-transparent dark background */
            padding: 20px;
            border-radius: 10px;
        }
        </style>
        """, unsafe_allow_html=True)

    st.markdown("<h4 style='text-align: center; color:#37f531;'>📈 Stock Analysis</h4>", unsafe_allow_html=True)

    # Create a transparent container
    with st.container():
        st.markdown('<div class="transparent-container">', unsafe_allow_html=True)

        # Define the directory and filename format
        folder_path = "D:/nse/reports/csv"
        today_date = datetime.today().strftime("%d%m%Y")  # Format as ddmmyyyy
        file_name = f"shortselling_{today_date}.csv"
        file_path = os.path.join(folder_path, file_name)

        if not os.path.exists(file_path):
            st.warning(f"⚠️ No stock report found for today ({today_date}).")
        else:
            # Read the CSV file
            df = pd.read_csv(file_path)

            if "Security Name" in df.columns and "Quantity" in df.columns:
                df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
                df = df.dropna(subset=["Quantity"])

                highest_sold = df.loc[df["Quantity"].idxmax()]
                lowest_sold = df.loc[df["Quantity"].idxmin()]

                # Display results with transparent effect
                st.markdown(
                    f"<p style='color:#37f531; font-weight:bold;'>📈 Highest Quantity Sold: {highest_sold['Security Name']} ({highest_sold['Quantity']})</p>",
                    unsafe_allow_html=True
                )
                st.markdown(
                    f"<p style='color:#ff4b4b; font-weight:bold;'>📉 Lowest Quantity Sold: {lowest_sold['Security Name']} ({lowest_sold['Quantity']})</p>",
                    unsafe_allow_html=True
                )

            else:
                st.warning("⚠️ Required columns ('Security Name' & 'Quantity Sold') not found in the CSV file.")

        st.markdown('</div>', unsafe_allow_html=True)  # Close the transparent container