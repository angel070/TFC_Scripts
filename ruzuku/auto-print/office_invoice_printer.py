import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import time
from pathlib import Path
import win32print

# Update if needed
ACROBAT_PATH = r'C:\Program Files\Adobe\Acrobat DC\Acrobat\Acrobat.exe'


class OfficeInvoicePrinter:

    def __init__(self, root):
        self.root = root
        self.root.title("Office Invoice Printing System")
        self.root.geometry("650x450")
        self.root.configure(bg="#f5f5f5")
        self.root.resizable(False, False)

        self.build_ui()

    def build_ui(self):

        # ===== TITLE =====
        tk.Label(
            self.root,
            text="INVOICE PRINTING SYSTEM",
            font=("Segoe UI", 18, "bold"),
            bg="#f5f5f5"
        ).pack(pady=25)

        # ===== FOLDER SECTION =====
        tk.Label(self.root,
                 text="1. Select Invoice Folder",
                 font=("Segoe UI", 12),
                 bg="#f5f5f5").pack()

        self.folder_label = tk.Label(
            self.root,
            text="No folder selected",
            fg="gray",
            bg="#f5f5f5"
        )
        self.folder_label.pack(pady=5)

        tk.Button(
            self.root,
            text="Browse Folder",
            width=25,
            height=2,
            command=self.select_folder
        ).pack(pady=10)

        # ===== PRINTER SECTION =====
        tk.Label(self.root,
                 text="2. Select Printer",
                 font=("Segoe UI", 12),
                 bg="#f5f5f5").pack(pady=(20, 5))

        self.printer_combo = ttk.Combobox(
            self.root,
            width=50,
            state="readonly"
        )
        self.printer_combo.pack()

        self.load_printers()

        # ===== PRINT BUTTON =====
        self.print_button = tk.Button(
            self.root,
            text="PRINT INVOICES",
            font=("Segoe UI", 14, "bold"),
            bg="#2e8b57",
            fg="white",
            width=25,
            height=2,
            command=self.start_printing
        )
        self.print_button.pack(pady=30)

        # ===== PROGRESS BAR =====
        self.progress = ttk.Progressbar(
            self.root,
            length=500,
            mode="determinate"
        )
        self.progress.pack(pady=10)

        self.status_label = tk.Label(
            self.root,
            text="Ready",
            bg="#f5f5f5"
        )
        self.status_label.pack()

    # ==========================
    # FUNCTIONS
    # ==========================

    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_path = folder
            self.folder_label.config(text=folder, fg="black")

    def load_printers(self):
        printers = [printer[2] for printer in win32print.EnumPrinters(2)]
        self.printer_combo["values"] = printers

        try:
            default = win32print.GetDefaultPrinter()
            self.printer_combo.set(default)
        except:
            pass

    def start_printing(self):
        if not hasattr(self, "folder_path"):
            messagebox.showerror("Error", "Please select a folder first.")
            return

        if not self.printer_combo.get():
            messagebox.showerror("Error", "Please select a printer.")
            return

        thread = threading.Thread(target=self.print_files)
        thread.start()

    def print_files(self):

        base_dir = Path(self.folder_path)
        printer_name = self.printer_combo.get()

        pdf_files = list(base_dir.glob("*.pdf"))

        if not pdf_files:
            messagebox.showinfo("Info", "No PDF files found.")
            return

        self.print_button.config(state=tk.DISABLED)
        self.progress["maximum"] = len(pdf_files)
        self.progress["value"] = 0

        for index, file_path in enumerate(pdf_files):

            self.status_label.config(text=f"Printing: {file_path.name}")

            try:
                subprocess.Popen([
                    ACROBAT_PATH,
                    "/t",
                    str(file_path.absolute()),
                    printer_name
                ])
                time.sleep(5)

            except Exception as e:
                messagebox.showerror("Printing Error", str(e))

            self.progress["value"] = index + 1
            self.root.update_idletasks()

        self.status_label.config(text="Printing Completed Successfully")
        messagebox.showinfo("Done", "All invoices printed successfully.")
        self.print_button.config(state=tk.NORMAL)


if __name__ == "__main__":
    root = tk.Tk()
    app = OfficeInvoicePrinter(root)
    root.mainloop()

