import json
import sys
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.parse import quote


def get_data_file():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).with_name("attendance_data.json")
    return Path(__file__).with_name("attendance_data.json")


def get_icon_file():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).with_name("student_attendance_icon.ico")
    return Path(__file__).with_name("student_attendance_icon.ico")


def get_installer_file():
    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).parent
        possible_paths = [
            base_dir / "StudentAttendanceAppInstaller.exe",
            base_dir.parent / "installer" / "dist" / "StudentAttendanceAppInstaller.exe",
        ]
    else:
        base_dir = Path(__file__).parent
        possible_paths = [
            base_dir / "installer" / "dist" / "StudentAttendanceAppInstaller.exe",
        ]

    for path in possible_paths:
        if path.exists():
            return path
    return possible_paths[0]


DATA_FILE = get_data_file()
ICON_FILE = get_icon_file()
INSTALLER_FILE = get_installer_file()
TEACHER_PASSWORD = "yasir123"


def default_data():
    return {"students": [], "subjects": [], "attendance": []}


def load_data():
    if not DATA_FILE.exists():
        return default_data()

    with DATA_FILE.open("r", encoding="utf-8") as file:
        raw_data = json.load(file)

    data = default_data()
    data["subjects"] = raw_data.get("subjects", [])

    raw_students = raw_data.get("students", [])
    if raw_students and isinstance(raw_students[0], str):
        data["students"] = [
            {"roll_no": str(index), "name": student, "class_name": "Not Set"}
            for index, student in enumerate(raw_students, start=1)
        ]
    else:
        data["students"] = raw_students

    name_to_roll = {student["name"]: student["roll_no"] for student in data["students"]}
    for record in raw_data.get("attendance", []):
        if "roll_no" in record:
            data["attendance"].append(record)
            continue

        student_name = record.get("student", "")
        if student_name in name_to_roll:
            data["attendance"].append(
                {
                    "date": record.get("date", datetime.now().strftime("%Y-%m-%d")),
                    "subject": record.get("subject", "General"),
                    "roll_no": name_to_roll[student_name],
                    "status": record.get("status", "Absent"),
                }
            )

    return data


def save_data(data):
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


class AttendanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Attendance App - Yasir Sultan")
        self.root.geometry("1120x760")
        self.root.minsize(980, 680)

        if ICON_FILE.exists():
            try:
                self.root.iconbitmap(str(ICON_FILE))
            except tk.TclError:
                pass

        self.data = load_data()
        self.selected_student_roll = None
        self.attendance_vars = {}
        self.current_role = None

        self.build_styles()
        self.build_layout()
        self.refresh_all_views()
        self.prompt_role_login()

    def build_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11))
        style.configure("Card.TFrame", background="#f5f7fb")
        style.configure("CardTitle.TLabel", font=("Segoe UI", 10, "bold"), background="#f5f7fb")
        style.configure("CardValue.TLabel", font=("Segoe UI", 22, "bold"), background="#f5f7fb")
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def build_layout(self):
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 12))

        ttk.Label(header, text="Student Attendance App", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Manage students, subjects, attendance, and reports in one place. Owner: Yasir Sultan",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        ttk.Button(header, text="About App", command=self.show_about_info).pack(anchor="e", pady=(8, 0))

        self.role_label = ttk.Label(header, text="Role: Not logged in", style="Subtitle.TLabel")
        self.role_label.pack(anchor="w", pady=(4, 0))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)

        self.dashboard_tab = ttk.Frame(self.notebook, padding=16)
        self.students_tab = ttk.Frame(self.notebook, padding=16)
        self.subjects_tab = ttk.Frame(self.notebook, padding=16)
        self.attendance_tab = ttk.Frame(self.notebook, padding=16)
        self.reports_tab = ttk.Frame(self.notebook, padding=16)

        self.notebook.add(self.dashboard_tab, text="Dashboard")
        self.notebook.add(self.students_tab, text="Students")
        self.notebook.add(self.subjects_tab, text="Subjects")
        self.notebook.add(self.attendance_tab, text="Attendance")
        self.notebook.add(self.reports_tab, text="Reports")

        self.build_dashboard_tab()
        self.build_students_tab()
        self.build_subjects_tab()
        self.build_attendance_tab()
        self.build_reports_tab()

    def build_dashboard_tab(self):
        card_row = ttk.Frame(self.dashboard_tab)
        card_row.pack(fill="x", pady=(0, 20))

        self.total_students_var = tk.StringVar(value="0")
        self.total_subjects_var = tk.StringVar(value="0")
        self.total_records_var = tk.StringVar(value="0")
        self.present_rate_var = tk.StringVar(value="0%")

        cards = [
            ("Total Students", self.total_students_var),
            ("Total Subjects", self.total_subjects_var),
            ("Attendance Records", self.total_records_var),
            ("Present Rate", self.present_rate_var),
        ]

        for title, variable in cards:
            card = ttk.Frame(card_row, style="Card.TFrame", padding=16)
            card.pack(side="left", fill="both", expand=True, padx=6)
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=variable, style="CardValue.TLabel").pack(anchor="w", pady=(12, 0))

        quick_actions = ttk.LabelFrame(self.dashboard_tab, text="Quick Actions", padding=16)
        quick_actions.pack(fill="x", pady=(0, 16))

        self.demo_button = ttk.Button(quick_actions, text="Add Demo Data", command=self.seed_demo_data)
        self.demo_button.pack(side="left", padx=(0, 8))
        self.refresh_button = ttk.Button(quick_actions, text="Refresh Dashboard", command=self.refresh_all_views)
        self.refresh_button.pack(side="left", padx=(0, 8))
        self.share_button = ttk.Button(quick_actions, text="Share on WhatsApp", command=self.share_on_whatsapp)
        self.share_button.pack(side="left", padx=(0, 8))
        self.clear_button = ttk.Button(quick_actions, text="Clear All Data", command=self.clear_all_data)
        self.clear_button.pack(side="left")

        recent_frame = ttk.LabelFrame(self.dashboard_tab, text="Recent Attendance", padding=12)
        recent_frame.pack(fill="both", expand=True)

        self.recent_tree = ttk.Treeview(
            recent_frame,
            columns=("date", "subject", "roll_no", "student", "status"),
            show="headings",
            height=14,
        )
        for column, text, width in [
            ("date", "Date", 120),
            ("subject", "Subject", 160),
            ("roll_no", "Roll No", 100),
            ("student", "Student", 220),
            ("status", "Status", 120),
        ]:
            self.recent_tree.heading(column, text=text)
            self.recent_tree.column(column, width=width, anchor="center")
        self.recent_tree.pack(fill="both", expand=True)

    def build_students_tab(self):
        container = ttk.Frame(self.students_tab)
        container.pack(fill="both", expand=True)

        form = ttk.LabelFrame(container, text="Student Form", padding=16)
        form.pack(side="left", fill="y", padx=(0, 12))

        ttk.Label(form, text="Roll Number").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Student Name").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Label(form, text="Class/Section").grid(row=4, column=0, sticky="w", pady=(10, 0))

        self.roll_entry = ttk.Entry(form, width=28)
        self.name_entry = ttk.Entry(form, width=28)
        self.class_entry = ttk.Entry(form, width=28)

        self.roll_entry.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.name_entry.grid(row=3, column=0, sticky="ew", pady=(4, 0))
        self.class_entry.grid(row=5, column=0, sticky="ew", pady=(4, 0))

        self.add_student_button = ttk.Button(form, text="Add Student", command=self.add_student)
        self.add_student_button.grid(
            row=6, column=0, sticky="ew", pady=(16, 6)
        )
        self.update_student_button = ttk.Button(form, text="Update Student", command=self.update_student)
        self.update_student_button.grid(
            row=7, column=0, sticky="ew", pady=6
        )
        self.delete_student_button = ttk.Button(form, text="Delete Student", command=self.delete_student)
        self.delete_student_button.grid(
            row=8, column=0, sticky="ew", pady=6
        )
        self.clear_form_button = ttk.Button(form, text="Clear Form", command=self.clear_student_form)
        self.clear_form_button.grid(
            row=9, column=0, sticky="ew", pady=6
        )

        table_frame = ttk.LabelFrame(container, text="Student List", padding=12)
        table_frame.pack(side="left", fill="both", expand=True)

        self.students_tree = ttk.Treeview(
            table_frame,
            columns=("roll_no", "name", "class_name"),
            show="headings",
            height=18,
        )
        for column, text, width in [
            ("roll_no", "Roll No", 120),
            ("name", "Name", 260),
            ("class_name", "Class", 160),
        ]:
            self.students_tree.heading(column, text=text)
            self.students_tree.column(column, width=width, anchor="center")
        self.students_tree.pack(fill="both", expand=True)
        self.students_tree.bind("<<TreeviewSelect>>", self.on_student_select)

    def build_subjects_tab(self):
        top = ttk.LabelFrame(self.subjects_tab, text="Add Subject", padding=16)
        top.pack(fill="x", pady=(0, 12))

        ttk.Label(top, text="Subject Name").pack(anchor="w")
        self.subject_entry = ttk.Entry(top, width=36)
        self.subject_entry.pack(anchor="w", pady=(4, 10))

        button_row = ttk.Frame(top)
        button_row.pack(anchor="w")
        self.add_subject_button = ttk.Button(button_row, text="Add Subject", command=self.add_subject)
        self.add_subject_button.pack(side="left", padx=(0, 8))
        self.delete_subject_button = ttk.Button(
            button_row, text="Delete Selected Subject", command=self.delete_subject
        )
        self.delete_subject_button.pack(side="left")

        list_frame = ttk.LabelFrame(self.subjects_tab, text="Subjects", padding=12)
        list_frame.pack(fill="both", expand=True)

        self.subjects_listbox = tk.Listbox(list_frame, font=("Segoe UI", 11), height=16)
        self.subjects_listbox.pack(fill="both", expand=True)

    def build_attendance_tab(self):
        top = ttk.LabelFrame(self.attendance_tab, text="Attendance Details", padding=16)
        top.pack(fill="x", pady=(0, 12))

        ttk.Label(top, text="Date (YYYY-MM-DD)").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Subject").grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.date_entry = ttk.Entry(top, width=18)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.subject_combobox = ttk.Combobox(top, width=24, state="readonly")

        self.date_entry.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.subject_combobox.grid(row=1, column=1, sticky="w", padx=(12, 0), pady=(4, 0))

        self.load_students_button = ttk.Button(top, text="Load Students", command=self.render_attendance_form)
        self.load_students_button.grid(
            row=1, column=2, padx=(12, 0)
        )
        self.save_attendance_button = ttk.Button(top, text="Save Attendance", command=self.save_attendance)
        self.save_attendance_button.grid(
            row=1, column=3, padx=(8, 0)
        )

        self.attendance_form_frame = ttk.LabelFrame(
            self.attendance_tab, text="Mark Attendance", padding=12
        )
        self.attendance_form_frame.pack(fill="both", expand=True)

        self.attendance_canvas = tk.Canvas(self.attendance_form_frame, highlightthickness=0)
        self.attendance_scrollbar = ttk.Scrollbar(
            self.attendance_form_frame, orient="vertical", command=self.attendance_canvas.yview
        )
        self.attendance_inner = ttk.Frame(self.attendance_canvas)

        self.attendance_inner.bind(
            "<Configure>",
            lambda event: self.attendance_canvas.configure(scrollregion=self.attendance_canvas.bbox("all")),
        )

        self.attendance_canvas.create_window((0, 0), window=self.attendance_inner, anchor="nw")
        self.attendance_canvas.configure(yscrollcommand=self.attendance_scrollbar.set)
        self.attendance_canvas.pack(side="left", fill="both", expand=True)
        self.attendance_scrollbar.pack(side="right", fill="y")

    def build_reports_tab(self):
        controls = ttk.LabelFrame(self.reports_tab, text="Report Controls", padding=16)
        controls.pack(fill="x", pady=(0, 12))

        ttk.Button(controls, text="Show All Records", command=self.populate_reports_tree).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(controls, text="Show Student Summary", command=self.show_student_summary).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(controls, text="Show Date Summary", command=self.show_date_summary).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(controls, text="Show Overall Summary", command=self.show_overall_summary).pack(side="left")

        self.report_text = tk.Text(self.reports_tab, height=10, font=("Consolas", 11))
        self.report_text.pack(fill="x", pady=(0, 12))

        records_frame = ttk.LabelFrame(self.reports_tab, text="Attendance Records", padding=12)
        records_frame.pack(fill="both", expand=True)

        self.reports_tree = ttk.Treeview(
            records_frame,
            columns=("date", "subject", "roll_no", "student", "status"),
            show="headings",
            height=16,
        )
        for column, text, width in [
            ("date", "Date", 120),
            ("subject", "Subject", 160),
            ("roll_no", "Roll No", 100),
            ("student", "Student", 220),
            ("status", "Status", 120),
        ]:
            self.reports_tree.heading(column, text=text)
            self.reports_tree.column(column, width=width, anchor="center")
        self.reports_tree.pack(fill="both", expand=True)

    def get_student_by_roll(self, roll_no):
        for student in self.data["students"]:
            if student["roll_no"] == roll_no:
                return student
        return None

    def add_student(self):
        roll_no = self.roll_entry.get().strip()
        name = self.name_entry.get().strip()
        class_name = self.class_entry.get().strip()

        if not roll_no or not name or not class_name:
            messagebox.showerror("Missing Data", "Roll number, name, and class are required.")
            return

        if self.get_student_by_roll(roll_no):
            messagebox.showerror("Duplicate Roll Number", "A student with this roll number already exists.")
            return

        self.data["students"].append(
            {"roll_no": roll_no, "name": name.title(), "class_name": class_name.upper()}
        )
        save_data(self.data)
        self.clear_student_form()
        self.refresh_all_views()
        messagebox.showinfo("Success", "Student added successfully.")

    def update_student(self):
        if not self.selected_student_roll:
            messagebox.showerror("No Selection", "Select a student from the list first.")
            return

        name = self.name_entry.get().strip()
        class_name = self.class_entry.get().strip()
        if not name or not class_name:
            messagebox.showerror("Missing Data", "Name and class are required.")
            return

        student = self.get_student_by_roll(self.selected_student_roll)
        if not student:
            messagebox.showerror("Not Found", "Selected student could not be found.")
            return

        student["name"] = name.title()
        student["class_name"] = class_name.upper()
        save_data(self.data)
        self.clear_student_form()
        self.refresh_all_views()
        messagebox.showinfo("Success", "Student updated successfully.")

    def delete_student(self):
        if not self.selected_student_roll:
            messagebox.showerror("No Selection", "Select a student from the list first.")
            return

        student = self.get_student_by_roll(self.selected_student_roll)
        if not student:
            messagebox.showerror("Not Found", "Selected student could not be found.")
            return

        confirmed = messagebox.askyesno(
            "Delete Student",
            f"Delete {student['name']} and all linked attendance records?",
        )
        if not confirmed:
            return

        self.data["students"] = [
            item for item in self.data["students"] if item["roll_no"] != self.selected_student_roll
        ]
        self.data["attendance"] = [
            record for record in self.data["attendance"] if record["roll_no"] != self.selected_student_roll
        ]
        save_data(self.data)
        self.clear_student_form()
        self.refresh_all_views()
        messagebox.showinfo("Success", "Student deleted successfully.")

    def clear_student_form(self):
        self.selected_student_roll = None
        self.roll_entry.configure(state="normal")
        self.roll_entry.delete(0, "end")
        self.name_entry.delete(0, "end")
        self.class_entry.delete(0, "end")
        self.students_tree.selection_remove(*self.students_tree.selection())

    def on_student_select(self, _event):
        selection = self.students_tree.selection()
        if not selection:
            return

        values = self.students_tree.item(selection[0], "values")
        if not values:
            return

        self.selected_student_roll = values[0]
        self.roll_entry.configure(state="normal")
        self.roll_entry.delete(0, "end")
        self.roll_entry.insert(0, values[0])
        self.roll_entry.configure(state="disabled")
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, values[1])
        self.class_entry.delete(0, "end")
        self.class_entry.insert(0, values[2])

    def add_subject(self):
        subject = self.subject_entry.get().strip().title()
        if not subject:
            messagebox.showerror("Missing Data", "Enter a subject name.")
            return

        if subject in self.data["subjects"]:
            messagebox.showerror("Duplicate Subject", "This subject already exists.")
            return

        self.data["subjects"].append(subject)
        self.data["subjects"].sort()
        save_data(self.data)
        self.subject_entry.delete(0, "end")
        self.refresh_all_views()
        messagebox.showinfo("Success", "Subject added successfully.")

    def delete_subject(self):
        selection = self.subjects_listbox.curselection()
        if not selection:
            messagebox.showerror("No Selection", "Select a subject first.")
            return

        subject = self.subjects_listbox.get(selection[0])
        confirmed = messagebox.askyesno(
            "Delete Subject",
            f"Delete subject '{subject}' and its attendance records?",
        )
        if not confirmed:
            return

        self.data["subjects"] = [item for item in self.data["subjects"] if item != subject]
        self.data["attendance"] = [
            record for record in self.data["attendance"] if record["subject"] != subject
        ]
        save_data(self.data)
        self.refresh_all_views()
        messagebox.showinfo("Success", "Subject deleted successfully.")

    def render_attendance_form(self):
        for child in self.attendance_inner.winfo_children():
            child.destroy()

        self.attendance_vars = {}

        if not self.data["students"]:
            ttk.Label(self.attendance_inner, text="Add students first.").pack(anchor="w")
            return

        if not self.data["subjects"]:
            ttk.Label(self.attendance_inner, text="Add subjects first.").pack(anchor="w")
            return

        selected_subject = self.subject_combobox.get().strip()
        selected_date = self.date_entry.get().strip()

        existing = {}
        for record in self.data["attendance"]:
            if record["date"] == selected_date and record["subject"] == selected_subject:
                existing[record["roll_no"]] = record["status"]

        header = ttk.Frame(self.attendance_inner)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Roll No", width=16).pack(side="left")
        ttk.Label(header, text="Name", width=26).pack(side="left")
        ttk.Label(header, text="Class", width=16).pack(side="left")
        ttk.Label(header, text="Status", width=16).pack(side="left")

        for student in sorted(self.data["students"], key=lambda item: item["roll_no"]):
            row = ttk.Frame(self.attendance_inner)
            row.pack(fill="x", pady=4)

            ttk.Label(row, text=student["roll_no"], width=16).pack(side="left")
            ttk.Label(row, text=student["name"], width=26).pack(side="left")
            ttk.Label(row, text=student["class_name"], width=16).pack(side="left")

            var = tk.StringVar(value=existing.get(student["roll_no"], "Present"))
            self.attendance_vars[student["roll_no"]] = var
            ttk.Radiobutton(row, text="Present", value="Present", variable=var).pack(side="left", padx=(0, 8))
            ttk.Radiobutton(row, text="Absent", value="Absent", variable=var).pack(side="left")

    def save_attendance(self):
        selected_date = self.date_entry.get().strip()
        selected_subject = self.subject_combobox.get().strip()

        if not selected_subject:
            messagebox.showerror("Missing Subject", "Select a subject first.")
            return

        try:
            datetime.strptime(selected_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Enter the date in YYYY-MM-DD format.")
            return

        if not self.attendance_vars:
            self.render_attendance_form()
            if not self.attendance_vars:
                return

        self.data["attendance"] = [
            record
            for record in self.data["attendance"]
            if not (record["date"] == selected_date and record["subject"] == selected_subject)
        ]

        for roll_no, variable in self.attendance_vars.items():
            self.data["attendance"].append(
                {
                    "date": selected_date,
                    "subject": selected_subject,
                    "roll_no": roll_no,
                    "status": variable.get(),
                }
            )

        save_data(self.data)
        self.refresh_all_views()
        messagebox.showinfo("Success", "Attendance saved successfully.")

    def seed_demo_data(self):
        if self.data["students"] or self.data["subjects"] or self.data["attendance"]:
            messagebox.showwarning("Demo Data", "Demo data was not added because app data already exists.")
            return

        self.data["students"] = [
            {"roll_no": "101", "name": "Ayaan", "class_name": "12A"},
            {"roll_no": "102", "name": "Fatima", "class_name": "12A"},
            {"roll_no": "103", "name": "Rahul", "class_name": "12A"},
        ]
        self.data["subjects"] = ["Accounts", "Economics", "English"]
        self.data["attendance"] = [
            {"date": "2026-03-26", "subject": "Accounts", "roll_no": "101", "status": "Present"},
            {"date": "2026-03-26", "subject": "Accounts", "roll_no": "102", "status": "Absent"},
            {"date": "2026-03-26", "subject": "Accounts", "roll_no": "103", "status": "Present"},
            {"date": "2026-03-27", "subject": "Economics", "roll_no": "101", "status": "Present"},
            {"date": "2026-03-27", "subject": "Economics", "roll_no": "102", "status": "Present"},
            {"date": "2026-03-27", "subject": "Economics", "roll_no": "103", "status": "Absent"},
        ]
        save_data(self.data)
        self.refresh_all_views()
        messagebox.showinfo("Success", "Demo data added successfully.")

    def show_about_info(self):
        about_text = (
            "Student Attendance App\n\n"
            "Owner Name: Yasir Sultan\n"
            "Built For: Student attendance management\n"
            "Project Type: Desktop GUI application\n"
            "Technology: Python + Tkinter + JSON\n"
            "Main Features:\n"
            "- Student management\n"
            "- Subject management\n"
            "- Attendance marking\n"
            "- Reports and summaries\n"
            "- Local data saving\n"
            "- WhatsApp share helper\n\n"
            "This app was customized for Yasir Sultan."
        )
        messagebox.showinfo("About Student Attendance App", about_text)

    def prompt_role_login(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Login")
        dialog.geometry("360x240")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        role_var = tk.StringVar(value="Student")
        password_var = tk.StringVar()

        container = ttk.Frame(dialog, padding=16)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Choose Login Role", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            container,
            text="Teacher can edit data. Student gets view-only access.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 12))

        ttk.Radiobutton(container, text="Student Login", value="Student", variable=role_var).pack(anchor="w")
        ttk.Radiobutton(container, text="Teacher Login", value="Teacher", variable=role_var).pack(anchor="w", pady=(4, 8))

        ttk.Label(container, text="Teacher Password").pack(anchor="w")
        password_entry = ttk.Entry(container, textvariable=password_var, show="*", width=24)
        password_entry.pack(anchor="w", pady=(4, 12))

        def update_password_state():
            if role_var.get() == "Teacher":
                password_entry.configure(state="normal")
            else:
                password_entry.delete(0, "end")
                password_entry.configure(state="disabled")

        def login():
            selected_role = role_var.get()
            if selected_role == "Teacher" and password_var.get() != TEACHER_PASSWORD:
                messagebox.showerror("Wrong Password", "Teacher password is incorrect.", parent=dialog)
                return

            self.current_role = selected_role
            self.apply_role_permissions()
            dialog.destroy()

        update_password_state()
        role_var.trace_add("write", lambda *_args: update_password_state())

        ttk.Button(container, text="Login", command=login).pack(anchor="e")
        dialog.protocol("WM_DELETE_WINDOW", login)
        self.root.wait_window(dialog)

    def apply_role_permissions(self):
        role_text = self.current_role or "Not logged in"
        self.role_label.configure(text=f"Role: {role_text}")

        if self.current_role == "Teacher":
            self.notebook.tab(self.students_tab, state="normal")
            self.notebook.tab(self.subjects_tab, state="normal")
            self.notebook.tab(self.attendance_tab, state="normal")

            for widget in [
                self.demo_button,
                self.share_button,
                self.clear_button,
                self.add_student_button,
                self.update_student_button,
                self.delete_student_button,
                self.clear_form_button,
                self.add_subject_button,
                self.delete_subject_button,
                self.load_students_button,
                self.save_attendance_button,
                self.roll_entry,
                self.name_entry,
                self.class_entry,
                self.subject_entry,
                self.date_entry,
                self.subject_combobox,
            ]:
                widget.configure(state="normal")
            self.subject_combobox.configure(state="readonly")
        else:
            self.notebook.tab(self.students_tab, state="hidden")
            self.notebook.tab(self.subjects_tab, state="hidden")
            self.notebook.tab(self.attendance_tab, state="hidden")
            self.notebook.select(self.dashboard_tab)

            for widget in [
                self.demo_button,
                self.clear_button,
                self.add_student_button,
                self.update_student_button,
                self.delete_student_button,
                self.clear_form_button,
                self.add_subject_button,
                self.delete_subject_button,
                self.load_students_button,
                self.save_attendance_button,
                self.roll_entry,
                self.name_entry,
                self.class_entry,
                self.subject_entry,
                self.date_entry,
                self.subject_combobox,
            ]:
                widget.configure(state="disabled")

            self.share_button.configure(state="normal")

    def share_on_whatsapp(self):
        share_target = INSTALLER_FILE if INSTALLER_FILE.exists() else Path(sys.executable if getattr(sys, "frozen", False) else __file__)
        share_text = (
            "Hello! Yasir Sultan shared a Student Attendance App with you.\n\n"
            "Features:\n"
            "- Student and subject management\n"
            "- Attendance marking\n"
            "- Reports and summaries\n\n"
            f"Installer/App path: {share_target}\n\n"
            "Please send this file to your friend in WhatsApp after WhatsApp Web opens."
        )

        self.root.clipboard_clear()
        self.root.clipboard_append(str(share_target))
        self.root.update()

        whatsapp_url = f"https://wa.me/?text={quote(share_text)}"
        webbrowser.open(whatsapp_url)

        messagebox.showinfo(
            "WhatsApp Share Ready",
            "WhatsApp Web was opened with a ready-made message.\n\n"
            "The installer/app path has also been copied to your clipboard.\n"
            "If needed, attach the installer file manually in WhatsApp.",
        )

    def clear_all_data(self):
        confirmed = messagebox.askyesno(
            "Clear All Data",
            "This will remove all students, subjects, and attendance records. Continue?",
        )
        if not confirmed:
            return

        self.data = default_data()
        save_data(self.data)
        self.clear_student_form()
        self.refresh_all_views()
        messagebox.showinfo("Success", "All data cleared.")

    def populate_students_tree(self):
        self.students_tree.delete(*self.students_tree.get_children())
        for student in sorted(self.data["students"], key=lambda item: item["roll_no"]):
            self.students_tree.insert(
                "",
                "end",
                values=(student["roll_no"], student["name"], student["class_name"]),
            )

    def populate_subjects_list(self):
        self.subjects_listbox.delete(0, "end")
        for subject in sorted(self.data["subjects"]):
            self.subjects_listbox.insert("end", subject)

        self.subject_combobox["values"] = sorted(self.data["subjects"])
        if self.data["subjects"]:
            current = self.subject_combobox.get().strip()
            if current not in self.data["subjects"]:
                self.subject_combobox.set(sorted(self.data["subjects"])[0])
        else:
            self.subject_combobox.set("")

    def populate_recent_tree(self):
        self.recent_tree.delete(*self.recent_tree.get_children())
        records = sorted(
            self.data["attendance"],
            key=lambda item: (item["date"], item["subject"], item["roll_no"]),
            reverse=True,
        )[:10]
        for record in records:
            student = self.get_student_by_roll(record["roll_no"])
            student_name = student["name"] if student else "Unknown"
            self.recent_tree.insert(
                "",
                "end",
                values=(
                    record["date"],
                    record["subject"],
                    record["roll_no"],
                    student_name,
                    record["status"],
                ),
            )

    def populate_reports_tree(self):
        self.reports_tree.delete(*self.reports_tree.get_children())
        for record in sorted(
            self.data["attendance"], key=lambda item: (item["date"], item["subject"], item["roll_no"])
        ):
            student = self.get_student_by_roll(record["roll_no"])
            student_name = student["name"] if student else "Unknown"
            self.reports_tree.insert(
                "",
                "end",
                values=(
                    record["date"],
                    record["subject"],
                    record["roll_no"],
                    student_name,
                    record["status"],
                ),
            )

    def refresh_dashboard(self):
        total_students = len(self.data["students"])
        total_subjects = len(self.data["subjects"])
        total_records = len(self.data["attendance"])
        present_records = sum(
            1 for record in self.data["attendance"] if record["status"] == "Present"
        )
        present_rate = (present_records / total_records) * 100 if total_records else 0

        self.total_students_var.set(str(total_students))
        self.total_subjects_var.set(str(total_subjects))
        self.total_records_var.set(str(total_records))
        self.present_rate_var.set(f"{present_rate:.2f}%")

    def show_student_summary(self):
        selection = self.students_tree.selection()
        if not selection:
            self.report_text.delete("1.0", "end")
            self.report_text.insert(
                "end",
                "Select a student in the Students tab first, then open this report.\n",
            )
            return

        roll_no = self.students_tree.item(selection[0], "values")[0]
        student = self.get_student_by_roll(roll_no)
        if not student:
            return

        records = [record for record in self.data["attendance"] if record["roll_no"] == roll_no]
        output = [f"Attendance Summary for {student['name']} ({student['roll_no']})", ""]

        if not records:
            output.append("No attendance records found.")
        else:
            subjects = sorted({record["subject"] for record in records})
            for subject in subjects:
                subject_records = [record for record in records if record["subject"] == subject]
                present_count = sum(
                    1 for record in subject_records if record["status"] == "Present"
                )
                total = len(subject_records)
                percentage = (present_count / total) * 100 if total else 0
                output.append(
                    f"{subject}: Present {present_count} / {total} | Percentage {percentage:.2f}%"
                )

        self.report_text.delete("1.0", "end")
        self.report_text.insert("end", "\n".join(output))

    def show_date_summary(self):
        selected_date = self.date_entry.get().strip()
        records = [record for record in self.data["attendance"] if record["date"] == selected_date]

        output = [f"Attendance Summary for {selected_date}", ""]
        if not records:
            output.append("No attendance found for this date.")
        else:
            for record in sorted(records, key=lambda item: (item["subject"], item["roll_no"])):
                student = self.get_student_by_roll(record["roll_no"])
                student_name = student["name"] if student else "Unknown"
                output.append(
                    f"{record['subject']} | {record['roll_no']} | {student_name} | {record['status']}"
                )

        self.report_text.delete("1.0", "end")
        self.report_text.insert("end", "\n".join(output))

    def show_overall_summary(self):
        output = ["Overall Attendance Summary", ""]

        if not self.data["students"]:
            output.append("No students available.")
        else:
            for student in sorted(self.data["students"], key=lambda item: item["roll_no"]):
                records = [
                    record for record in self.data["attendance"] if record["roll_no"] == student["roll_no"]
                ]
                present_count = sum(
                    1 for record in records if record["status"] == "Present"
                )
                total = len(records)
                percentage = (present_count / total) * 100 if total else 0
                output.append(
                    f"{student['roll_no']} | {student['name']} | Present {present_count} / {total} | {percentage:.2f}%"
                )

        self.report_text.delete("1.0", "end")
        self.report_text.insert("end", "\n".join(output))

    def refresh_all_views(self):
        self.refresh_dashboard()
        self.populate_students_tree()
        self.populate_subjects_list()
        self.populate_recent_tree()
        self.populate_reports_tree()
        self.render_attendance_form()


def main():
    root = tk.Tk()
    app = AttendanceApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
