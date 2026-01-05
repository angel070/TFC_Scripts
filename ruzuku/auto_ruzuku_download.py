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
import openpyxl
from openpyxl.styles import Font, Alignment

# ==============================================================================
# --- Configuration ---
# ==============================================================================
load_dotenv()

SHOW_BROWSER = os.getenv("SHOW_BROWSER", "False").lower() in ("true", "1", "yes", "on", "y", "t", "enable", "enabled", "yeah")
LOGIN_URL = os.getenv("LOGIN_URL")
CLAIMS_URL = os.getenv("CLAIMS_URL")
USERNAME = os.getenv("SCRIPT_USERNAME")
PASSWORD = os.getenv("SCRIPT_PASSWORD")
START_DATE_STR = os.getenv("START_DATE_STR")
END_DATE_STR = os.getenv("END_DATE_STR")

try:
    end_date_obj = datetime.strptime(END_DATE_STR, "%m/%d/%Y")
    output_dir_name = f"invoices_{end_date_obj.strftime('%Y-%m-%d')}"
except ValueError:
    output_dir_name = "invoices_downloaded"

os.makedirs(output_dir_name, exist_ok=True)
print(f"PDFs will be saved in: '{output_dir_name}/'")

# ==============================================================================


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

def generate_summary_excel(data, directory):
    """Creates a formatted Excel summary from the collected data."""
    if not data:
        print("No data collected, skipping Excel summary generation.")
        return

    print("\n--- Generating Excel Summary ---")
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Download Summary"
    
    headers = ["S/N", "Date", "Entity", "Value"]
    ws.append(headers)
    
    for cell in ws["1:1"]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for item in data:
        ws.append([item["S/N"], item["Date"], item["Entity"], item["Value"]])

    total_value = sum(item['Value'] for item in data)
    
    total_row_num = len(data) + 2
    ws.append(["", "", "Total", total_value])
    for cell in ws[f"{total_row_num}:{total_row_num}"]:
        cell.font = Font(bold=True)
    
    value_column = ws['D']
    for cell in value_column:
        cell.number_format = '#,##0'
        
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column].width = adjusted_width

    excel_filename = f"summary_{os.path.basename(directory)}.xlsx"
    filepath = os.path.join(directory, excel_filename)
    wb.save(filepath)
    print(f"Excel summary saved successfully as '{filepath}'")


driver = None
summary_data_for_excel = []

try:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 30)

    print("Logging in...")
    driver.get(LOGIN_URL)
    wait.until(EC.visibility_of_element_located((By.ID, "username"))).send_keys(USERNAME)
    driver.find_element(By.ID, "password").send_keys(PASSWORD)
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))).click()
    wait.until(EC.url_changes(LOGIN_URL))
    print("Login successful.")

    print("Navigating to claims page and applying filters...")
    driver.get(CLAIMS_URL)
    wait.until(EC.visibility_of_element_located((By.ID, "from_date")))
    force_set_date(driver, "from_date", START_DATE_STR)
    force_set_date(driver, "to_date", END_DATE_STR)
    
    print("Triggering search...")
    driver.execute_script("searchTable();")
    time.sleep(0.5)
    wait.until(EC.invisibility_of_element_located((By.ID, "main_datatable_processing")))
    print("Filtered results are loaded.")

    session = requests.Session()
    for cookie in driver.get_cookies():
        session.cookies.set(cookie['name'], cookie['value'])

    page_number = 1
    total_downloaded = 0
    while True:
        print(f"\n--- Processing Page {page_number} ---")
        time.sleep(1)
        
        table = driver.find_element(By.ID, "main_datatable")
        rows = table.find_elements(By.XPATH, ".//tbody/tr")
        
        if len(rows) == 1 and "No matching records found" in rows[0].text:
            break
        
        for row in rows:
            try:
                cols = row.find_elements(By.TAG_NAME, "td")
                
                sn = cols[0].text
                date = cols[1].text
                value_str = ""
                for _ in range(5):
                    value_str = cols[10].text
                    if value_str:
                        break
                    time.sleep(0.4)
                
                value = int(value_str.replace(",", "")) if value_str.strip() else 0

                entity_cell_html = cols[3].get_attribute('innerHTML')
                entity_name = entity_cell_html.split('<br>')[0].strip()
                clean_name = entity_name.replace('\n', ' ').replace('\r', ' ')
                safe_filename = re.sub(r'[\\/*?:"<>|]', "", clean_name) + ".pdf"
                
                summary_data_for_excel.append({
                    "S/N": sn,
                    "Date": date,
                    "Entity": entity_name,
                    "Value": value
                })

                pdf_url = row.find_element(By.CSS_SELECTOR, "a.btn-warning").get_attribute("href")
                filepath = os.path.join(output_dir_name, safe_filename)
                
                print(f"Downloading: {safe_filename}")
                response = session.get(pdf_url, stream=True)
                response.raise_for_status()
                
                with open(filepath, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                total_downloaded += 1
                        
            except Exception as e:
                print(f"Could not process a row. Error: {e}")

        try:
            next_button_li = driver.find_element(By.ID, "main_datatable_next")
            if "disabled" in next_button_li.get_attribute("class"):
                print("\nLast page reached.")
                break
            else:
                next_button_a = next_button_li.find_element(By.TAG_NAME, "a")
                driver.execute_script("arguments[0].click();", next_button_a)
                page_number += 1
                time.sleep(0.5)
                wait.until(EC.invisibility_of_element_located((By.ID, "main_datatable_processing")))
        except NoSuchElementException:
            break

finally:
    if driver:
        print(f"\nDownload process complete. Total files downloaded: {total_downloaded}")
        generate_summary_excel(summary_data_for_excel, output_dir_name)
        print("Closing browser.")
        driver.quit()