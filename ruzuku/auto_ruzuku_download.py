import os
import re
from dotenv import load_dotenv
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import requests

# ==============================================================================
# --- Configuration ---
# ==============================================================================
load_dotenv()

SHOW_BROWSER = os.getenv("SHOW_BROWSER", "False").lower() in ("true", "1", "t")
LOGIN_URL = os.getenv("LOGIN_URL")
CLAIMS_URL = os.getenv("CLAIMS_URL")
USERNAME = os.getenv("SCRIPT_USERNAME")
PASSWORD = os.getenv("SCRIPT_PASSWORD")
START_DATE_STR = "12/01/2025"
END_DATE_STR = "12/31/2025"

# --- Create a dynamic output directory based on the end date ---
try:
    end_date_obj = datetime.strptime(END_DATE_STR, "%m/%d/%Y")
    # Format as YYYY-MM-DD for clean sorting
    output_dir_name = f"invoices_{end_date_obj.strftime('%Y-%m-%d')}"
except ValueError:
    output_dir_name = "invoices_downloaded" # Fallback name

os.makedirs(output_dir_name, exist_ok=True)
print(f"PDFs will be saved in: '{output_dir_name}/'")

# ==============================================================================

# --- Helper Function to Force Date Values ---
def force_set_date(driver, element_id, date_value):
    """Sets value via JS and triggers necessary browser events."""
    try:
        element = driver.find_element(By.ID, element_id)
        driver.execute_script("""
            var el = arguments[0];
            el.value = arguments[1];
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            el.dispatchEvent(new Event('blur', { bubbles: true }));
        """, element, date_value)
    except NoSuchElementException:
        print(f"Error: Could not find the date input with ID '{element_id}'")
        raise

# --- Selenium Setup ---
options = webdriver.ChromeOptions()

if not SHOW_BROWSER:
    options.add_argument("--headless=new")
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)

try:
    # --- 1. Login ---
    print("Logging in...")
    driver.get(LOGIN_URL)
    wait.until(EC.visibility_of_element_located((By.ID, "username"))).send_keys(USERNAME)
    driver.find_element(By.ID, "password").send_keys(PASSWORD)
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))).click()
    wait.until(EC.url_changes(LOGIN_URL))
    print("✅ Login successful.")

    # --- 2. Navigate and Filter ---
    print("Navigating to claims page and applying filters...")
    driver.get(CLAIMS_URL)
    wait.until(EC.visibility_of_element_located((By.ID, "from_date")))
    force_set_date(driver, "from_date", START_DATE_STR)
    force_set_date(driver, "to_date", END_DATE_STR)
    
    # --- 3. Trigger Search and Wait for Results ---
    print("Triggering search...")
    driver.execute_script("searchTable();")
    time.sleep(0.5) # Crucial pause to allow the 'processing' indicator to appear
    wait.until(EC.invisibility_of_element_located((By.ID, "main_datatable_processing")))
    print("✅ Filtered results are loaded.")

    # --- 4. Prepare for Downloading ---
    session = requests.Session()
    for cookie in driver.get_cookies():
        session.cookies.set(cookie['name'], cookie['value'])

    # --- 5. Loop Through All Pages and Download Invoices ---
    page_number = 1
    while True:
        print(f"\n--- Processing Page {page_number} ---")
        
        # Give the table a moment to be fully interactive
        time.sleep(1)
        
        table = driver.find_element(By.ID, "main_datatable")
        rows = table.find_elements(By.XPATH, ".//tbody/tr")
        
        if len(rows) == 1 and "No matching records found" in rows[0].text:
            print("No invoices found to download.")
            break
        
        print(f"Found {len(rows)} rows on this page.")
        for row in rows:
            try:
                # Extract the entity name for the filename
                entity_cell = row.find_element(By.XPATH, "./td[4]")
                entity_name = entity_cell.text.split('[')[0].strip()
                # Sanitize the filename to remove invalid characters
                safe_filename = re.sub(r'[\\/*?:"<>|]', "", entity_name) + ".pdf"
                
                # Get the PDF download link
                print_button_link = row.find_element(By.CSS_SELECTOR, "a.btn-warning i.fa-print").find_element(By.XPATH, "..")
                pdf_url = print_button_link.get_attribute("href")
                
                filepath = os.path.join(output_dir_name, safe_filename)
                
                print(f"Downloading: {safe_filename}")
                response = session.get(pdf_url, stream=True)
                response.raise_for_status() # Raise an exception for bad status codes
                
                with open(filepath, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        
            except Exception as e:
                print(f"⚠️ Could not process a row. Error: {e}")

        # --- Check for the 'Next' button and navigate to the next page ---
        try:
            next_button_li = driver.find_element(By.ID, "main_datatable_next")
            if "disabled" in next_button_li.get_attribute("class"):
                print("\nLast page reached. Download process complete.")
                break
            else:
                # Use a JS click for reliability to avoid interception
                next_button_a = next_button_li.find_element(By.TAG_NAME, "a")
                driver.execute_script("arguments[0].click();", next_button_a)
                page_number += 1
                # Wait for the table to refresh after pagination
                time.sleep(0.5)
                wait.until(EC.invisibility_of_element_located((By.ID, "main_datatable_processing")))
        except NoSuchElementException:
            print("\nNo 'Next' button found. Assuming single page of results.")
            break

finally:
    print("Process finished. Closing browser.")
    if driver:
        driver.quit()