from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import base64
import pickle
from email.mime.text import MIMEText
import smtplib
import schedule
import threading
from fake_useragent import UserAgent
import PyPDF2
import zipfile
import gzip
from dbfread import DBF
import os
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"  # Disable TensorFlow optimizations
os.environ["TF_USE_CUDNN"] = "0"  # Disable GPU delegates
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"  # Force CPU only
os.environ["TF_LITE_USE_XNNPACK"] = "0"  # Disable XNNPACK delegate
import time
import random
import requests
import logging
import shutil
import hashlib
from datetime import datetime
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    StaleElementReferenceException, 
    NoSuchElementException, 
    TimeoutException
)
import pandas as pd

page_url="https://www.nseindia.com/all-reports"
page_base_url="https://www.nseindia.com"
download_folder=r"D:\\nse\\reports"
chrome_driver_folder=r"D:\\nse\\driver\\chromedriver.exe"
# Define OAuth 2.0 Scopes
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


class NSEBOT:
    def _driver_setup(self):
        options = Options()
        prefs = {
            "download.default_directory": os.path.abspath(download_folder),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "profile.default_content_settings.popups": 0,
            "plugins.always_open_pdf_externally": True
        }
        
        options.add_experimental_option("prefs", prefs)
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-webgl")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--ignore-gpu-blocklist")
        options.add_argument("--disable-gpu-sandbox")
        options.add_argument("--disable-accelerated-2d-canvas")
        options.add_argument("--disable-accelerated-jpeg-decoding")
        options.add_argument("--disable-accelerated-mjpeg-decode")
        options.add_argument("--disable-accelerated-video-decode")
        options.add_argument("--disable-compositor-file-system")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        service = Service(chrome_driver_folder)
        return webdriver.Chrome(service=service, options=options)

    def __init__(self):
        
        self.FILE_PATTERNS = [
            "C_VAR1_", "APS_CL", "MF_VAR", "series_change", "shortselling",
            "price_band", "BhavCopy", "MA", "AUB", "cat_turnover",
            "eq_band_changes", "top10nifty50", "SLB_ELG_SEC", "zip"
        ]

        self.SPECIFIC_SECTIONS = [
            '//*[@id="cr_equity_daily_Current"]/div/div[1]',
            '//*[@id="cr_equity_daily_Previous"]/div/div[1]',
            '//div[contains(@class, "reportsDownload")]',
            '//*[@id="cr_equity_daily_Current"]/div/div[9]/div/div',
            '//div[contains(@class, "card-body")]',
            '//div[contains(@class, "reportCardSegment")]',
            '//div[contains(@class, "card h-100")]',
            '//div[contains(@class, "row col-12")]',
            '//div[contains(@class, "col-lg-4 col-md-4 col-sm-6 my-2")]'
        ]

        self.FILE_TYPES = {
            "csv": ["csv"],
            "pdf": ["pdf"],
            "xls": ["xls", "xlsx"],
            "zip": ["zip"],
            "dat": ["dat"],
            "dbf": ["dbf"],
            "doc": ["doc"],
            "txt": ["txt"]
        }

        self.log()
        self.set_directory()

    def set_directory(self):
        os.makedirs(download_folder, exist_ok=True)
        for folder in self.FILE_TYPES.keys():
            os.makedirs(os.path.join(download_folder, folder), exist_ok=True)


    def log(self):
        self.logger = logging.getLogger('NSEDownloader')
        self.logger.setLevel(logging.INFO)  # Set logging level

        # Create a file handler to write logs to a file
        file_handler = logging.FileHandler('nse_downloader.log', mode='a')  # 'a' for append mode
        file_handler.setLevel(logging.INFO)  # Set level for file handler

        # Create a formatter for log messages
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        # Add file handler to the logger
        self.logger.addHandler(file_handler)

        # Also log to console
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
    
    def _get_file_hash(self, file_path):
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    
    def _handle_duplicate_file(self, file_path):
        if not os.path.exists(file_path):
            return False
        
        directory = os.path.dirname(file_path)
        filename = os.path.basename(file_path)
        existing_hash = self._get_file_hash(file_path)
        
        try:
            os.remove(file_path)
            logging.info(f"Deleted duplicate file: {filename}")
            return True
        except Exception as e:
            logging.error(f"Error deleting duplicate file {filename}: {str(e)}")
            return False
        
    def _validate_file(self, file_path):
  
        try:
            file_ext = file_path.split('.')[-1].lower()
            if os.path.getsize(file_path) == 0:
                return False, "File is empty"

            validators = {
                'csv': lambda: pd.read_csv(file_path).empty and (False, "CSV file is empty") or (True, ""),
            'pdf': lambda: (True, "") if PyPDF2.PdfReader(file_path).pages else (False, "PDF file has no pages"),
            'xls': lambda: pd.read_excel(file_path).empty and (False, "Excel file is empty") or (True, ""),
            'zip': lambda: (False, "ZIP file is corrupted") if zipfile.ZipFile(file_path).testzip() else (True, ""),
            'txt': lambda: (False, "Text/DAT file is empty") if not open(file_path, 'r', encoding='utf-8').readline() else (True, ""),
            'dat': lambda: (False, "Text/DAT file is empty") if not open(file_path, 'r', encoding='utf-8').readline() else (True, ""),
            'dbf': lambda: (False, "DBF file is empty") if len(DBF(file_path)) == 0 else (True, "")
            }

            return validators.get(file_ext, lambda: (True, ""))()
    
        except Exception as e:
            return False, f"Validation error: {str(e)}"
        
    def _handle_invalid_file(self, file_path, error_message):
        invalid_folder = os.path.join(download_folder, 'invalid')
        filename = os.path.basename(file_path)
        new_path = os.path.join(invalid_folder, filename)
        
        try:
            shutil.move(file_path, new_path)
            self.logger.debug(f"Moved invalid file {filename} to invalid folder. Error: {error_message}")
        except Exception as e:
            self.logger.error(f"Error moving invalid file {filename}: {str(e)}")

    def _extract_links(self, driver):
        
        all_links = set()
        current_date = datetime.now().strftime('%d%m%Y')
        
        def is_valid_extension(url):
            return any(url.lower().endswith(ext) for exts in self.FILE_TYPES.values() for ext in exts)

        def is_current_date(url):
            try:
                return current_date in url
            except:
                return False

        # Method 1: Check specific sections
        for xpath in self.SPECIFIC_SECTIONS:
            try:
                wait = WebDriverWait(driver, 10)
                sections = wait.until(EC.presence_of_all_elements_located((By.XPATH, xpath)))
                
                for section in sections:
                    # Check data-link attributes
                    data_links = section.find_elements(By.CSS_SELECTOR, '[data-link]')
                    for link in data_links:
                        data_link = link.get_attribute("data-link")
                        if data_link and is_valid_extension(data_link) and is_current_date(data_link):
                            all_links.add(data_link)
                            self.logger.debug(f"Found data-link: {data_link}")

                    # Check href attributes
                    href_links = section.find_elements(By.TAG_NAME, 'a')
                    for link in href_links:
                        href = link.get_attribute("href")
                        if href and is_valid_extension(href) and is_current_date(href):
                            all_links.add(href)
                            self.logger.debug(f"Found href: {href}")
                            
            except Exception as e:
                self.logger.debug(f"Error extracting links from section {xpath}: {str(e)}")

        # Method 2: Check specific file patterns
        for pattern in self.FILE_PATTERNS:
            try:
                elements = driver.find_elements(By.XPATH, f"//*[contains(@data-link, '{pattern}')]")
                for elem in elements:
                    data_link = elem.get_attribute("data-link")
                    if data_link and is_valid_extension(data_link) and is_current_date(data_link):
                        all_links.add(data_link)
                        self.logger.debug(f"Found pattern data-link: {data_link}")

                elements = driver.find_elements(By.XPATH, f"//a[contains(@href, '{pattern}')]")
                for elem in elements:
                    href = elem.get_attribute("href")
                    if href and is_valid_extension(href) and is_current_date(href):
                        all_links.add(href)
                        self.logger.debug(f"Found pattern href: {href}")

            except Exception as e:
                self.logger.debug(f"Error extracting links for pattern {pattern}: {str(e)}")

        # Method 3: Generic search for files with today's date
        try:
            for ext in [ext for exts in self.FILE_TYPES.values() for ext in exts]:
                xpath = f"//a[contains(@href, '{current_date}') and contains(@href, '.{ext}')]"
                elements = driver.find_elements(By.XPATH, xpath)
                for elem in elements:
                    href = elem.get_attribute("href")
                    if href:
                        all_links.add(href)
                        self.logger.debug(f"Found date-specific href: {href}")
        except Exception as e:
            self.logger.debug(f"Error in generic link search: {str(e)}")

        self.logger.info(f"Total links found: {len(all_links)}")
        return all_links

    def _download_file(self, url, session, cookies, max_retries=3, timeout=120):
        """Download a single file with improved retry mechanism"""
        filename = url.split('/')[-1]
        file_path = os.path.join(download_folder, filename)
        ua = UserAgent()
        fake_ua = ua.random

        headers = {
            'User-Agent': fake_ua,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://www.nseindia.com/',
            'Connection': 'keep-alive'
        }
        
        for attempt in range(max_retries):
            try:
                urls_to_try = [
                    url,
                    url.replace('nsearchives.nseindia.com', 'archives.nseindia.com'),
                    url.replace('archives.nseindia.com', 'nsearchives.nseindia.com')
                ]
                
                for try_url in urls_to_try:
                    try:
                        response = session.get(
                            try_url, 
                            headers=headers, 
                            cookies=cookies, 
                            stream=True, 
                            timeout=timeout,
                            verify=True
                        )
                        
                        if response.status_code == 200:
                            with open(file_path, 'wb') as f:
                                for chunk in response.iter_content(chunk_size=8192):
                                    if chunk:
                                        f.write(chunk)
                            
                            # Log initial download success
                            self.logger.info(f"Successfully downloaded: {filename}")
                            
                            # Validate the downloaded file
                            is_valid, error_message = self._validate_file(file_path)
                            if not is_valid:
                                self._handle_invalid_file(file_path, error_message)
                                return False
                            
                            # Move file to appropriate folder after validation
                            if filename.lower().endswith('.zip'):
                                zip_folder = os.path.join(download_folder, 'zip')
                                zip_path = os.path.join(zip_folder, filename)
                                shutil.move(file_path, zip_path)
                            
                            # Log validation success
                            self.logger.info(f"Successfully validated: {filename}")
                            return True
                            
                    except requests.exceptions.Timeout:
                        continue
                    except requests.exceptions.RequestException as e:
                        continue
                
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(2, 5))
                continue
        
        self.logger.debug(f"Failed to download {filename} after {max_retries} attempts")
        return False

    def _process_zip_files(self):
        zip_folder = os.path.join(download_folder, 'zip')
        zip_files = [f for f in os.listdir(zip_folder) if f.lower().endswith('.zip')]
        
        if not zip_files:
            return False
            
        for zip_file in zip_files:
            zip_path = os.path.join(zip_folder, zip_file)
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    # Extract to a temporary folder first
                    temp_extract_path = os.path.join(self.DOWNLOAD_FOLDER, 'temp_extract')
                    os.makedirs(temp_extract_path, exist_ok=True)
                    zip_ref.extractall(temp_extract_path)
                    
                    # Move extracted files to appropriate folders
                    for extracted_file in os.listdir(temp_extract_path):
                        src_path = os.path.join(temp_extract_path, extracted_file)
                        file_ext = extracted_file.split('.')[-1].lower()
                        
                        # Determine destination folder based on extension
                        dest_folder = next(
                            (folder for folder, extensions in self.FILE_TYPES.items() 
                             if file_ext in extensions),
                            'invalid'
                        )
                        
                        dest_path = os.path.join(self.DOWNLOAD_FOLDER, dest_folder, extracted_file)
                        
                        # Handle duplicates in destination
                        if os.path.exists(dest_path):
                            self._handle_duplicate_file(dest_path)
                        
                        # Validate file before moving
                        is_valid, error_message = self._validate_file(src_path)
                        if not is_valid:
                            invalid_path = os.path.join(self.DOWNLOAD_FOLDER, 'invalid', extracted_file)
                            shutil.move(src_path, invalid_path)
                            self.logger.debug(f"Invalid file from zip: {extracted_file}. Error: {error_message}")
                            continue
                            
                        shutil.move(src_path, dest_path)
                        self.logger.info(f"Extracted and validated: {extracted_file}")
                    
                    # Clean up
                    shutil.rmtree(temp_extract_path)
                    os.remove(zip_path)
                    self.logger.info(f"Successfully processed zip file: {zip_file}")
                    
            except (zipfile.BadZipFile, Exception) as e:
                self.logger.debug(f"Error processing zip file {zip_file}: {str(e)}")
                # Move corrupted zip to invalid folder
                invalid_path = os.path.join(self.DOWNLOAD_FOLDER, 'invalid', zip_file)
                shutil.move(zip_path, invalid_path)
                
        return True

    def _organize_files(self):
        self.logger.info("Organizing downloaded files...")
        
        for file in os.listdir(download_folder):
            file_path = os.path.join(download_folder, file)
            
            if os.path.isfile(file_path) and file != 'NSE_Report.log':
                file_ext = file.split('.')[-1].lower()
                moved = False
                
                # Find appropriate folder based on extension
                dest_folder = next(
                    (folder for folder, extensions in self.FILE_TYPES.items() 
                     if file_ext in extensions),
                    'invalid'
                )
                
                if dest_folder != 'invalid':
                    dest_path = os.path.join(download_folder, dest_folder, file)
                    
                    # Handle duplicates in destination folder
                    if os.path.exists(dest_path):
                        self._handle_duplicate_file(dest_path)
                    
                    # Validate before moving
                    is_valid, error_message = self._validate_file(file_path)
                    if not is_valid:
                        self._handle_invalid_file(file_path, error_message)
                        continue
                    
                    # Move the file
                    shutil.move(file_path, dest_path)
                    self.logger.info(f"Organized and validated: {file}")
                    moved = True
                
                if not moved:
                    invalid_path = os.path.join(download_folder, 'invalid', file)
                    shutil.move(file_path, invalid_path)
                    self.logger.debug(f"Moved unrecognized file {file} to invalid folder")

    def download_reports(self):
        """Main method to download and organize NSE reports"""
        driver = None
        try:
            driver = self._driver_setup()
            session = requests.Session()
            
            self.logger.info("Starting download process...")
            driver.get(page_url)
            
            # Wait for page to load
            wait = WebDriverWait(driver, 20)
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "navbar-brand")))
            time.sleep(5)  # Additional wait for dynamic content
            
            # Get cookies for authenticated requests
            cookies = {cookie['name']: cookie['value'] for cookie in driver.get_cookies()}
            
            # Extract download links
            download_links = self._extract_links(driver)
            
            if not download_links:
                self.logger.warning("No downloadable links found!")
                return
            
            self.logger.info(f"Found {len(download_links)} files to download")
            
            # Download files with improved handling
            for link in download_links:
                if link and isinstance(link, str):
                    self._download_file(link, session, cookies)
            
            # Process downloaded files
            self._organize_files()
            
            # Process zip files and re-organize until no more zip files are found
            while self._process_zip_files():
                self._organize_files()
            
            self.logger.info("Download process completed successfully!")
            
        except Exception as e:
            self.logger.error(f"Error during download process: {str(e)}")
        finally:
            if driver:
                driver.quit()

    def authenticate_gmail(self):
        """Authenticates the user and returns a Gmail service object."""
        creds = None

        # Load saved credentials if available
        if os.path.exists("token.pickle"):
            with open("token.pickle", "rb") as token:
                creds = pickle.load(token)

        # If no valid credentials, authenticate via OAuth
        if not creds or not creds.valid:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)

            # Save the credentials for future use
            with open("token.pickle", "wb") as token:
                pickle.dump(creds, token)

        return build("gmail", "v1", credentials=creds)

    def send_email(self, recipient_email, scheduled_time):
        """Sends an email notification about the scheduled download."""
        service = self.authenticate_gmail()

        subject = "✅ NSE Report Download Scheduled"
        body = f"Your report download has been scheduled for {scheduled_time.strftime('%Y-%m-%d %H:%M')}."

        # Create MIME message
        message = MIMEText(body)
        message["to"] = recipient_email
        message["subject"] = subject
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

        # Send email
        try:
            service.users().messages().send(userId="me", body={"raw": raw_message}).execute()
            print(f"📧 Email sent successfully to {recipient_email}")
        except Exception as e:
            print(f"⚠️ Failed to send email: {e}")

    def schedule_download(self, date, time_input, email):
        """
        Schedules a report download at the given date and time, then sends an email confirmation.
        """
        # Convert to datetime object
        schedule_datetime = datetime.combine(date, time_input)
        now = datetime.now()

        if schedule_datetime <= now:
            return "⏳ Please select a future date and time."

        def job():
            """Runs the download and sends an email notification."""
            self.download_reports()  # Call the download function
            print("📂 Report downloaded successfully!")

        # Schedule the job
        schedule.every().day.at(time_input.strftime("%H:%M")).do(job)

        # Run scheduling in the background
        thread = threading.Thread(target=self.run_scheduler)
        thread.daemon = True
        thread.start()

        # Send email confirmation
        self.send_email(email, schedule_datetime)

        return f"✅ Download scheduled for {schedule_datetime.strftime('%Y-%m-%d %H:%M')}."

    def run_scheduler(self):
        """Runs the scheduler continuously in a background thread."""
        while True:
            schedule.run_pending()
            time.sleep(1)

