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



def setup_logging():
    logging.basicConfig(
        filename="download_logs.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

def format_date(date_str):
    """Converts DDMMYYYY to 'DD-MMM-YYYY' format."""
    return datetime.strptime(date_str, "%d%m%Y").strftime("%d-%b-%Y")

class NSEReports:
    url = "https://www.nseindia.com//all-reports"

    def __init__(self, date_input):
        self.report_date = date_input
        self.formatted_date = format_date(self.report_date)
        self.download_dir = f"D://nse//reports//{self.formatted_date}"
        os.makedirs(self.download_dir, exist_ok=True)
        
        chrome_options = Options()
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        chrome_options.add_argument("--disable-usb-keyboard-detect")  # Disable USB error
        chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])  # Remove unnecessary logs
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        }
        chrome_options.add_experimental_option("prefs", prefs)
        service = Service("D://nse//driver//chromedriver.exe") 
        self.driver = webdriver.Chrome(service=service,options=chrome_options)
        self.driver.implicitly_wait(10)

    def land_first_page(self):
        self.driver.get(self.url)
        time.sleep(2)
        WebDriverWait(self.driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        logging.info("✅ Page loaded successfully.")


    def get_download_buttons(self):
        """Fetches all valid download buttons containing the correct date."""
        try:
            # Wait for download links to appear
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_all_elements_located((By.XPATH, "//a[contains(@href, '.pdf') or contains(@href, '.xlsx') or contains(@href, '.csv') or contains(@href, '.DAT')]"))
            )
        
            buttons = self.driver.find_elements(By.XPATH, "//a[contains(@href, '.pdf') or contains(@href, '.xlsx') or contains(@href, '.csv') or contains(@href, '.DAT')]")
            valid_buttons = []

            for button in buttons:
                file_link = button.get_attribute("href")
                if not file_link:
                    continue  # Skip if no link

                file_name = os.path.basename(file_link)
                extracted_date = self.extract_date_from_filename(file_name)

                if extracted_date == self.report_date:
                    valid_buttons.append(button)
                else:
                    logging.info(f"⏩ Skipping {file_name} (Extracted Date: {extracted_date} | Expected: {self.report_date})")

            logging.info(f"📁 Found {len(valid_buttons)} matching reports for {self.report_date}.")
            return valid_buttons

        except Exception as e:
            logging.error(f"❌ Error fetching download buttons: {e}")
            return []



    def extract_date_from_filename(self, filename):
        """Extracts date from filenames like C_VAR1_20022025_1.DAT."""
        matches = re.findall(r'\d{8}', filename)  # Find all 8-digit sequences
    
        for potential_date in matches:
            day, month, year = potential_date[:2], potential_date[2:4], potential_date[4:]
        
        # Validate the date
            try:
                datetime.strptime(f"{day}-{month}-{year}", "%d-%m-%Y")  # Check if it's a real date
                return potential_date  # Return the first valid date
            except ValueError:
                continue  # Ignore invalid dates
        
        return None
        

    def download_reports(self):
        """Finds and downloads reports for the given date."""
        try:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            download_buttons = self.get_download_buttons()
            
            if not download_buttons:
                logging.info("No reports available for download.")
                return
            
            logging.info(f"📁 Found {len(download_buttons)} reports.")
            
            for index, button in enumerate(download_buttons):
                try:
                    download_buttons = self.get_download_buttons()
                    button = download_buttons[index]
                    file_url = button.get_attribute("href")
                    file_name = os.path.basename(file_url)
                    file_extension = file_name.split(".")[-1]
                    ext_folder = os.path.join(self.download_dir, file_extension)
                    os.makedirs(ext_folder, exist_ok=True)
                    file_path = os.path.join(ext_folder, file_name)
                    
                    if os.path.exists(file_path):
                        logging.info(f"⏩ Skipping {file_name} (Already downloaded)")
                        continue
                    
                    self.driver.execute_script("arguments[0].scrollIntoView();", button)
                    time.sleep(1)
                    self.driver.execute_script("arguments[0].click();", button)
                    self.handle_alerts()
                    self.wait_for_download(ext_folder)
                    logging.info(f"✅ Downloaded {file_name} -> {file_path}")
                
                except StaleElementReferenceException:
                    logging.warning(f"🔄 Retrying download for report {index + 1} due to stale element...")
                    time.sleep(2)
                except Exception as e:
                    logging.error(f"❌ Failed to download report {index + 1}: {e}")
        
        except Exception as e:
            logging.error(f"❌ Error finding download links: {e}")
        finally:
            self.close_browser()

    def handle_alerts(self):
        """Handles pop-ups that may appear while downloading."""
        try:
            WebDriverWait(self.driver, 5).until(EC.alert_is_present())
            alert = self.driver.switch_to.alert
            alert.accept()
            logging.info("⚠️ Alert handled successfully.")
        except TimeoutException:
            pass

    def wait_for_download(self, download_dir, timeout=30):
        """Waits for files to finish downloading."""
        start_time = time.time()
        while True:
            downloading = any(file.endswith(".crdownload") for file in os.listdir(download_dir))
            if not downloading:
                break
            if time.time() - start_time > timeout:
                logging.error("⚠️ Download timeout exceeded.")
                break
            time.sleep(2)

    def close_browser(self):
        self.driver.quit()
        logging.info("❌ Browser closed.")

if __name__ == "__main__":
    setup_logging()
    date_input = input("Enter the date (DDMMYYYY): ")
    nse_reports = NSEReports(date_input)
    nse_reports.land_first_page()
    nse_reports.download_reports()
