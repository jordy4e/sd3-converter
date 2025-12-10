#!/usr/bin/env python3
"""
SD3 Converter - Loglig to Hy-Tek SD3 Converter
Hebrew GUI Application for converting swim meet files.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys

# Import the conversion logic
try:
    from converter_core import convert_meet
except ImportError:
    # When running as frozen executable
    import converter_core
    convert_meet = converter_core.convert_meet


class SD3ConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ממיר לוגליג ל-Hy-Tek SD3")
        self.root.geometry("600x550")
        self.root.resizable(False, False)
        
        # Variables for file paths
        self.lstconc_path = tk.StringVar()
        self.lstrace_path = tk.StringVar()
        self.lststart_path = tk.StringVar()
        self.output_path = tk.StringVar()
        
        # Variables for meet details
        self.meet_name = tk.StringVar()
        self.facility = tk.StringVar()
        self.city = tk.StringVar()
        self.meet_date = tk.StringVar()
        self.course_type = tk.StringVar(value="S")
        
        # Status variable
        self.status_text = tk.StringVar(value="מוכן")
        
        self.create_widgets()
        
    def create_widgets(self):
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Configure RTL-friendly style
        style = ttk.Style()
        style.configure("TLabel", font=("Arial", 11))
        style.configure("TButton", font=("Arial", 10))
        style.configure("Header.TLabel", font=("Arial", 14, "bold"))
        style.configure("Status.TLabel", font=("Arial", 10))
        
        # ===== Title =====
        title_label = ttk.Label(
            main_frame, 
            text="ממיר קבצי לוגליג ל-Hy-Tek SD3",
            style="Header.TLabel"
        )
        title_label.pack(pady=(0, 15))
        
        # ===== Input Files Section =====
        files_frame = ttk.LabelFrame(main_frame, text="קבצי קלט", padding="10")
        files_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Lstconc file
        self.create_file_row(
            files_frame, 
            "קובץ מתחרים (Lstconc):", 
            self.lstconc_path,
            0
        )
        
        # Lstrace file
        self.create_file_row(
            files_frame,
            "קובץ מקצים (Lstrace):",
            self.lstrace_path,
            1
        )
        
        # Lststart file
        self.create_file_row(
            files_frame,
            "קובץ סדר הזנקה (Lststart):",
            self.lststart_path,
            2
        )
        
        # ===== Meet Details Section =====
        details_frame = ttk.LabelFrame(main_frame, text="פרטי התחרות", padding="10")
        details_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Meet name
        row = 0
        ttk.Label(details_frame, text="שם התחרות:").grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(details_frame, textvariable=self.meet_name, width=45).grid(
            row=row, column=1, sticky=tk.W, pady=3
        )
        
        # Facility
        row = 1
        ttk.Label(details_frame, text="מקום/בריכה:").grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(details_frame, textvariable=self.facility, width=45).grid(
            row=row, column=1, sticky=tk.W, pady=3
        )
        
        # City
        row = 2
        ttk.Label(details_frame, text="עיר:").grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(details_frame, textvariable=self.city, width=45).grid(
            row=row, column=1, sticky=tk.W, pady=3
        )
        
        # Date
        row = 3
        ttk.Label(details_frame, text="תאריך (DD/MM/YYYY):").grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(details_frame, textvariable=self.meet_date, width=15).grid(
            row=row, column=1, sticky=tk.W, pady=3
        )
        
        # Course type
        row = 4
        ttk.Label(details_frame, text="סוג בריכה:").grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        course_frame = ttk.Frame(details_frame)
        course_frame.grid(row=row, column=1, sticky=tk.W, pady=3)
        
        ttk.Radiobutton(
            course_frame, 
            text="בריכה קצרה (25 מ')", 
            variable=self.course_type, 
            value="S"
        ).pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Radiobutton(
            course_frame, 
            text="בריכה ארוכה (50 מ')", 
            variable=self.course_type, 
            value="L"
        ).pack(side=tk.LEFT)
        
        # ===== Output Section =====
        output_frame = ttk.LabelFrame(main_frame, text="קובץ פלט", padding="10")
        output_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(output_frame, text="שמור כ:").grid(
            row=0, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(output_frame, textvariable=self.output_path, width=40).grid(
            row=0, column=1, sticky=tk.W, pady=3
        )
        ttk.Button(
            output_frame, 
            text="בחר...", 
            command=self.browse_output
        ).grid(row=0, column=2, padx=(5, 0), pady=3)
        
        # ===== Convert Button =====
        convert_btn = ttk.Button(
            main_frame,
            text="המר",
            command=self.convert,
            width=20
        )
        convert_btn.pack(pady=15)
        
        # ===== Status Bar =====
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        ttk.Label(status_frame, text="סטטוס:").pack(side=tk.LEFT)
        ttk.Label(
            status_frame, 
            textvariable=self.status_text,
            style="Status.TLabel"
        ).pack(side=tk.LEFT, padx=(5, 0))
        
    def create_file_row(self, parent, label_text, variable, row):
        """Create a file selection row."""
        ttk.Label(parent, text=label_text).grid(
            row=row, column=0, sticky=tk.E, padx=(0, 10), pady=3
        )
        ttk.Entry(parent, textvariable=variable, width=40).grid(
            row=row, column=1, sticky=tk.W, pady=3
        )
        ttk.Button(
            parent, 
            text="בחר...", 
            command=lambda: self.browse_input(variable)
        ).grid(row=row, column=2, padx=(5, 0), pady=3)
        
    def browse_input(self, variable):
        """Open file browser for input file."""
        filename = filedialog.askopenfilename(
            title="בחר קובץ",
            filetypes=[
                ("קבצי טקסט", "*.txt"),
                ("כל הקבצים", "*.*")
            ]
        )
        if filename:
            variable.set(filename)
            
    def browse_output(self):
        """Open file browser for output file."""
        filename = filedialog.asksaveasfilename(
            title="שמור קובץ SD3",
            defaultextension=".sd3",
            filetypes=[
                ("קבצי SD3", "*.sd3"),
                ("כל הקבצים", "*.*")
            ]
        )
        if filename:
            self.output_path.set(filename)
            
    def validate_inputs(self):
        """Validate all required inputs."""
        if not self.lstconc_path.get():
            messagebox.showerror("שגיאה", "יש לבחור קובץ מתחרים (Lstconc)")
            return False
        if not self.lstrace_path.get():
            messagebox.showerror("שגיאה", "יש לבחור קובץ מקצים (Lstrace)")
            return False
        if not self.lststart_path.get():
            messagebox.showerror("שגיאה", "יש לבחור קובץ סדר הזנקה (Lststart)")
            return False
        if not self.output_path.get():
            messagebox.showerror("שגיאה", "יש לבחור מיקום לשמירת קובץ הפלט")
            return False
        return True
    
    def convert(self):
        """Run the conversion."""
        if not self.validate_inputs():
            return
            
        self.status_text.set("ממיר...")
        self.root.update()
        
        try:
            record_count = convert_meet(
                lstconc_path=self.lstconc_path.get(),
                lstrace_path=self.lstrace_path.get(),
                lststart_path=self.lststart_path.get(),
                output_path=self.output_path.get(),
                meet_name=self.meet_name.get(),
                facility=self.facility.get(),
                city=self.city.get(),
                start_date=self.meet_date.get(),
                end_date=self.meet_date.get(),
                course=self.course_type.get()
            )
            
            self.status_text.set(f"הושלם! נוצרו {record_count} רשומות")
            messagebox.showinfo(
                "הצלחה",
                f"הקובץ נוצר בהצלחה!\n\nנשמר ב:\n{self.output_path.get()}\n\nמספר רשומות: {record_count}"
            )
            
        except FileNotFoundError as e:
            self.status_text.set("שגיאה")
            messagebox.showerror("קובץ לא נמצא", str(e))
            
        except Exception as e:
            self.status_text.set("שגיאה")
            messagebox.showerror("שגיאה", f"אירעה שגיאה בהמרה:\n{str(e)}")


def main():
    root = tk.Tk()
    
    # Set app icon if available
    try:
        if sys.platform == 'darwin':
            # macOS
            pass
        elif sys.platform == 'win32':
            # Windows - could set icon here
            pass
    except:
        pass
    
    app = SD3ConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

