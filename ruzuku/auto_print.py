# print_pdfs_windows.py

import os
import subprocess
import time

# --- CONFIGURATION: YOU MUST FILL THIS OUT ---

# 1. The path to your Adobe Reader executable. Find it in your Program Files.
#    Use double backslashes \\ in the path.
ADOBE_READER_PATH = "C:\\Program Files\\Adobe\\Acrobat DC\\Acrobat\\Acrobat.exe"

# 2. The EXACT name of your printer from Control Panel.
PRINTER_NAME = "EPSON AM-C4000 Series" 

# 3. The name of the folder where your PDFs are saved.
#    This script assumes the folder is in the same directory as the script.
PDF_FOLDER_NAME = "invoices_2025-12-31" 

# --- END OF CONFIGURATION ---


def print_all_pdfs_in_folder(pdf_folder, adobe_path, printer):
    """
    Finds all PDF files in a folder and sends them to the specified printer.
    """
    print(f"Searching for PDF files in '{pdf_folder}'...")
    
    # Check if the required paths exist
    if not os.path.exists(adobe_path):
        print(f"ERROR: Adobe Reader not found at '{adobe_path}'. Please check the ADOBE_READER_PATH.")
        return
        
    if not os.path.isdir(pdf_folder):
        print(f"ERROR: The folder '{pdf_folder}' was not found. Make sure it's in the same directory as this script.")
        return

    pdf_files = [f for f in os.listdir(pdf_folder) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        print("No PDF files found in the folder.")
        return
        
    print(f"Found {len(pdf_files)} PDF(s) to print. Starting print jobs...")
    
    for filename in pdf_files:
        filepath = os.path.join(pdf_folder, filename)
        
        # The command for Windows uses the /t switch for printing
        # "AcroRd32.exe" /t "path\to\file.pdf" "Printer Name"
        command = f'"{adobe_path}" /t "{filepath}" "{printer}"'
        
        print(f"Sending to printer: {filename}")
        subprocess.run(command, shell=True)
        
        # Wait a few seconds between print jobs to avoid overwhelming the printer spooler
        time.sleep(5) 
        
    print("\n✅ All print jobs have been sent to the queue.")


if __name__ == "__main__":
    print_all_pdfs_in_folder(PDF_FOLDER_NAME, ADOBE_READER_PATH, PRINTER_NAME)