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

base_download_path=r"D:\\nse\\reports"

chromedriver_path=r"D:\\nse\\driver\\chromedriver.exe"
   
def get_today_folder():
    """Returns the download folder path based on today's date."""
    today_date = datetime.now().strftime('%Y-%m-%d')
    today_folder = os.path.join(base_download_path, today_date)
    os.makedirs(today_folder, exist_ok=True)
    return today_folder

class NSEReports:
    def __init__(self):
        # Constants
        self.page_url = "https://www.nseindia.com/all-reports"
        self.base_url = "https://www.nseindia.com"
        self.download_path = get_today_folder()
        self.log_file_path = os.path.join(self.download_path, f'NSE_Report_{datetime.now().strftime("%Y-%m-%d")}.log')
        
        # File patterns to specifically look for
        self.FILE_PATTERNS = [
            "C_VAR1_", "APS_CL", "MF_VAR", "series_change", "shortselling",
            "price_band", "BhavCopy", "MA", "AUB", "cat_turnover",
            "eq_band_changes", "top10nifty50", "SLB_ELG_SEC"
        ]
        
        # Specific sections to check
        self.SPECIFIC_SECTIONS = [
            '//*[@id="cr_equity_daily_Current"]/div/div[1]',
            '//*[@id="cr_equity_daily_Previous"]/div/div[1]',
            '//div[contains(@class, "reportsDownload")]',
            '//div[contains(@class, "row col-12")]',
            '//div[contains(@class, "col-lg-4 col-md-4 col-sm-6 my-2")]'
        ]
        
        # File categories
        self.FILE_TYPES = {
            "csv": ["csv"],
            "pdf": ["pdf"],
            "xls": ["xls", "xlsx"],
            "zip": ["zip"],
            "dat": ["dat"],
            "dbf": ["dbf"],
            "txt": ["txt"]
        }
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(self.log_file_path)),
                logging.StreamHandler()
            ]
        )
        
        # Create download directory structure
        self._setup_directories()

    def _setup_directories(self):
        """Create necessary directories for downloads and organization"""
        os.makedirs(self.download_path, exist_ok=True)
        for folder in self.FILE_TYPES.keys():
            os.makedirs(os.path.join(self.download_path, folder), exist_ok=True)

    def _get_file_hash(self, file_path):
        """Calculate MD5 hash of a file"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    
    def _setup_driver(self):
        """Configure and return ChromeDriver instance"""
        options = Options()
        prefs = {
            "download.default_directory": os.path.abspath(self.download_path),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "profile.default_content_settings.popups": 0,
            "plugins.always_open_pdf_externally": True
        }
        
        options.add_experimental_option("prefs", prefs)
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--headless")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        service = Service(chromedriver_path)
        return webdriver.Chrome(service=service, options=options)

    def _extract_links(self, driver):
        """Extract all download links from the page"""
        all_links = set()
        
        # Method 1: Check specific sections
        for xpath in self.SPECIFIC_SECTIONS:
            try:
                sections = driver.find_elements(By.XPATH, xpath)
                for section in sections:
                    links = section.find_elements(By.TAG_NAME, "a")
                    for link in links:
                        href = link.get_attribute("href")
                        data_link = link.get_attribute("data-link")
                        if href and any(ext in href.lower() for exts in self.FILE_TYPES.values() for ext in exts):
                            all_links.add(href)
                        if data_link and any(ext in data_link.lower() for exts in self.FILE_TYPES.values() for ext in exts):
                            all_links.add(data_link)
            except Exception as e:
                logging.error(f"Error extracting links from section {xpath}: {str(e)}")

        # Method 2: Check specific file patterns
        for pattern in self.FILE_PATTERNS:
            try:
                elements = driver.find_elements(By.XPATH, f"//a[contains(@href, '{pattern}') or contains(@data-link, '{pattern}')]")
                for elem in elements:
                    href = elem.get_attribute("href")
                    data_link = elem.get_attribute("data-link")
                    if href:
                        all_links.add(href)
                    if data_link:
                        all_links.add(data_link)
            except Exception as e:
                logging.error(f"Error extracting links for pattern {pattern}: {str(e)}")

        return all_links

    def _download_file(self, url, session, cookies, max_retries=2):
        """Download a single file with retry mechanism"""
        filename = url.split('/')[-1]
        file_path = os.path.join(self.download_path, filename)
        
        # Handle duplicate files
        if os.path.exists(file_path):
            self._handle_duplicate_file(file_path)
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://www.nseindia.com/'
        }
        
        for attempt in range(max_retries):
            try:
                # Try different URL patterns
                urls_to_try = [
                    url,
                    url.replace('nsearchives.nseindia.com', 'archives.nseindia.com'),
                    url.replace('archives.nseindia.com', 'nsearchives.nseindia.com'),
                    urljoin(self.base_url, url.split('/')[-1])
                ]
                
                for try_url in urls_to_try:
                    try:
                        response = session.get(try_url, headers=headers, cookies=cookies, stream=True, timeout=30)
                        if response.status_code == 200:
                            with open(file_path, 'wb') as f:
                                for chunk in response.iter_content(chunk_size=8192):
                                    if chunk:
                                        f.write(chunk)
                            logging.info(f"Successfully downloaded {filename}")
                            return True
                    except Exception as e:
                        continue
                
                logging.warning(f"Download attempt {attempt + 1} failed for {filename}")
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                logging.error(f"Error downloading {filename}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(2, 5))
                    continue
                return False
        
        return False

    def _handle_duplicate_file(self, file_path):
        """Handle duplicate files by comparing content and timestamps"""
        if not os.path.exists(file_path):
            return False
            
        # Get the directory and filename
        directory = os.path.dirname(file_path)
        filename = os.path.basename(file_path)
        existing_hash = self._get_file_hash(file_path)
        
        # Delete the existing file
        try:
            os.remove(file_path)
            logging.info(f"Deleted duplicate file: {filename}")
            return True
        except Exception as e:
            logging.error(f"Error deleting duplicate file {filename}: {str(e)}")
            return False

    
    def _organize_files(self):
        """Organize downloaded files into type-specific folders"""
        logging.info("Organizing downloaded files...")
        
        for file in os.listdir(self.download_path):
            file_path = os.path.join(self.download_path, file)
            
            if os.path.isfile(file_path):
                file_ext = file.split(".")[-1].lower()
                
                for folder, extensions in self.FILE_TYPES.items():
                    if file_ext in extensions:
                        dest_folder = os.path.join(self.download_path, folder)
                        new_path = os.path.join(dest_folder, file)
                        
                        # Handle duplicates in destination folder
                        if os.path.exists(new_path):
                            self._handle_duplicate_file(new_path)
                        
                        shutil.move(file_path, new_path)
                        logging.info(f"Moved {file} to {folder}/")
                        break

    def download_reports(self):
        """Main method to download and organize NSE reports"""
        driver = self._setup_driver()
        session = requests.Session()
        
        try:
            logging.info("Starting download process...")
            driver.get(self.page_url)
            time.sleep(15)  # Wait for page load
            
            # Get cookies for authenticated requests
            cookies = {cookie['name']: cookie['value'] for cookie in driver.get_cookies()}
            
            # Extract download links
            download_links = self._extract_links(driver)
            
            if not download_links:
                logging.warning("No downloadable links found!")
                return
            
            logging.info(f"Found {len(download_links)} files to download")
            
            # Download files
            for link in download_links:
                if link and isinstance(link, str):
                    self._download_file(link, session, cookies)
            
            # Organize downloaded files
            self._organize_files()
            
            logging.info("Download and organization process completed successfully!")
            
        except Exception as e:
            logging.error(f"Error during download process: {str(e)}")
        finally:
            driver.quit()

if __name__ == "__main__":
    downloader = NSEReports()
    downloader.download_reports()