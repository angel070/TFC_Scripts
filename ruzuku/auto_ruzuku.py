import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- Configuration ---
LOGIN_URL = "https://ruzuku.tfra.go.tz/login"
CLAIMS_URL = "https://ruzuku.tfra.go.tz/entities/taVe3DikOVJsKbt15murVQjFFEeUZ37z0zSprFCdM10,/claims/submitted"
USERNAME = "your_actual_username"
PASSWORD = "your_actual_password"
START_DATE_STR = "01/09/2025"
END_DATE_STR = "30/09/2025"

# --- Helper Function to Force Date Values ---
def force_set_date(driver, element_id, date_value):
    """Sets value via JS and triggers change events."""
    element = driver.find_element(By.ID, element_id)
    driver.execute_script("""
        var el = arguments[0];
        el.value = arguments[1];
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        // Sometimes specifically for datepickers, blur helps
        el.dispatchEvent(new Event('blur', { bubbles: true })); 
    """, element, date_value)
    print(f"Force-set {element_id} to {date_value} and triggered events.")

# --- Selenium Setup (HEADED MODE) ---
options = webdriver.ChromeOptions()
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 20)

try:
    # --- 1. Login ---
    print("Logging in...")
    driver.get(LOGIN_URL)
    wait.until(EC.visibility_of_element_located((By.ID, "username"))).send_keys(USERNAME)
    driver.find_element(By.ID, "password").send_keys(PASSWORD)
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))).click()
    wait.until(EC.url_changes(LOGIN_URL))
    print("✅ Login successful.")

    # --- 2. Navigate and Set Filters Aggressively ---
    print("Navigating to claims page...")
    driver.get(CLAIMS_URL)
    
    # Wait for inputs to be ready
    wait.until(EC.visibility_of_element_located((By.ID, "from_date")))
    
    # Use the helper function to force the dates
    print("--- Forcing Date Values and Events ---")
    force_set_date(driver, "from_date", START_DATE_STR)
    force_set_date(driver, "to_date", END_DATE_STR)
    
    # --- 3. Trigger Search ---
    print("Locating Search button...")
    search_button = driver.find_element(By.XPATH, "//button[contains(@onclick,'searchTable')]")
    
    print("Executing JS click on Search button...")
    driver.execute_script("arguments[0].click();", search_button)

    # === DEBUGGING PAUSE ===
    print("\n" + "="*60)
    print("!!! SCRIPT PAUSED FOR 15 SECONDS !!!")
    print("Look at the browser:")
    print("1. Are dates 01/09/2025 and 30/09/2025 in the boxes?")
    print("2. DID THE TABLE UPDATE? (Look for many rows)")
    print("="*60 + "\n")
    time.sleep(15)

    # --- 4. Check Results (Post-Pause) ---
    print("Resuming. Checking table state...")
    # (Skipping the 'processing' wait for this debug test, just checking results)
    
    table = driver.find_element(By.ID, "main_datatable")
    rows = table.find_elements(By.XPATH, ".//tbody/tr")
    
    print(f"Found {len(rows)} rows in the table.")
    if len(rows) > 1:
        print("SUCCESS! Multiple rows found. The filter worked.")
        print(f"Sample row ref: {rows[0].find_elements(By.TAG_NAME, 'td')[2].text}")
    elif len(rows) == 1:
        print("FAILURE. Still only one row. The filter did not take effect.")
        print(f"Row text: {rows[0].text}")

finally:
    print("Closing browser.")
    driver.quit()