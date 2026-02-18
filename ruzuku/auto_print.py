import os
import subprocess
import time
import sys

def print_pdfs_clean(folder_name, printer_name):
    target_dir = os.path.abspath(folder_name)
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    
    if not os.path.exists(target_dir):
        print(f"Error: Folder '{target_dir}' not found.")
        return

    # 1. Get current default printer to restore later
    try:
        current_default = subprocess.check_output(
            "wmic printer where default='TRUE' get name", shell=True
        ).decode().split('\n')[1].strip()
    except:
        current_default = None

    # 2. Set the target printer as default
    print(f"Setting printer to: {printer_name}")
    subprocess.run(f'wmic printer where name="{printer_name}" call setdefaultprinter', shell=True, capture_output=True)

    # 3. Get file list
    files = [f for f in os.listdir(target_dir) if f.lower().endswith('.pdf')]
    total = len(files)
    print(f"Found {total} PDFs. Starting quiet batch print...")

    # Edge sandbox profile to prevent 'stacking'
    temp_profile = os.path.join(os.environ['TEMP'], 'edge_batch_print')

    try:
        for index, file in enumerate(files):
            file_path = os.path.join(target_dir, file)
            print(f"[{index + 1}/{total}] Printing: {file}", end='\r')
            
            try:
                # Launch Edge with 'Quiet' flags
                subprocess.run([
                    edge_path, 
                    "--headless", 
                    "--disable-gpu",
                    "--log-level=3", # Suppresses the 'ERROR:chrome' noise
                    f"--user-data-dir={temp_profile}",
                    "--print-to-default", 
                    file_path
                ], 
                stdout=subprocess.DEVNULL, # Hides standard output
                stderr=subprocess.DEVNULL, # Hides those 'ERROR:chrome' logs
                timeout=30)
                
                # Small delay to allow the printer spooler to catch up
                time.sleep(2) 

            except subprocess.TimeoutExpired:
                print(f"\nTimed out on: {file}")
            except Exception as e:
                print(f"\nError printing {file}: {e}")

    except KeyboardInterrupt:
        print("\n\nProcess stopped by user.")
    
    finally:
        # 4. Restore the original printer
        if current_default:
            print(f"\nRestoring system default printer to: {current_default}")
            subprocess.run(f'wmic printer where name="{current_default}" call setdefaultprinter', shell=True, capture_output=True)
        print("Done.")

if __name__ == "__main__":
    # SET YOUR INFO HERE
    MY_FOLDER = "invoices_2026-01-31"
    # Make sure this name matches exactly what you saw in 'wmic printer get name'
    MY_PRINTER = "EPSON AM-C4000 Series" 
    
    print_pdfs_clean(MY_FOLDER, MY_PRINTER)