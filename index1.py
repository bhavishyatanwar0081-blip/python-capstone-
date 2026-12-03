import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3
import csv
from datetime import date, datetime
from collections import defaultdict

# ==========================================================
# FOLIA 2.0 - PERSONAL EXPENSE TRACKER
# Python + Tkinter + SQLite (single-file capstone project)
# ==========================================================

DB_NAME = "folia_finance.db"

BG = "#0B100D"
SIDEBAR = "#101713"
PANEL = "#151D18"
CARD = "#1B261F"
CARD_ALT = "#202A23"
GREEN = "#B5FF65"
MINT = "#5ED9B2"
RED = "#FF7777"
YELLOW = "#EAC76A"
WHITE = "#F4F7F4"
MUTED = "#89968D"
BORDER = "#29352D"
PURPLE = "#A99BFF"

CATEGORIES = [
    "Food", "Travel", "Shopping", "Education", "Salary",
    "Bills", "Health", "Entertainment", "Home", "Other"
]


class FoliaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Folia 2.0 | Personal Finance Dashboard")
        self.root.geometry("1320x850")
        self.root.minsize(1050, 700)
        self.root.configure(bg=BG)

        self.conn = sqlite3.connect(DB_NAME)
        self.create_tables()

        self.month_var = tk.StringVar(value="All time")
        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="All")
        self.budget_var = tk.StringVar()
        self.goal_var = tk.StringVar()

        self.setup_style()
        self.build_interface()
        self.refresh_all()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    # ---------------- DATABASE ----------------

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                kind TEXT NOT NULL,
                category TEXT NOT NULL,
                tx_date TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL
            )
        """)
        cur.execute("""
            INSERT OR IGNORE INTO settings(setting_key, setting_value)
            VALUES ('monthly_budget', '15000')
        """)
        cur.execute("""
            INSERT OR IGNORE INTO settings(setting_key, setting_value)
            VALUES ('savings_goal', '20000')
        """)
        self.conn.commit()

    def get_setting(self, key, default="0"):
        row = self.conn.execute(
            "SELECT setting_value FROM settings WHERE setting_key=?", (key,)
        ).fetchone()
        return row[0] if row else default

    def set_setting(self, key, value):
        self.conn.execute("""
            INSERT INTO settings(setting_key, setting_value)
            VALUES (?, ?)
            ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value
        """, (key, str(value)))
        self.conn.commit()

    def fetch_transactions(self):
        return self.conn.execute("""
            SELECT id, description, amount, kind, category, tx_date
            FROM transactions ORDER BY tx_date DESC, id DESC
        """).fetchall()

    # ---------------- STYLING ----------------

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=PANEL,
            foreground=WHITE,
            fieldbackground=PANEL,
            rowheight=34,
            borderwidth=0,
            font=("Segoe UI", 9)
        )
        style.configure(
            "Treeview.Heading",
            background="#26362B",
            foreground=GREEN,
            font=("Segoe UI", 9, "bold"),
            padding=9,
            relief="flat"
        )
        style.map(
            "Treeview",
            background=[("selected", "#30452F")],
            foreground=[("selected", GREEN)]
        )
        style.configure(
            "TCombobox",
            fieldbackground=CARD_ALT,
            background=CARD_ALT,
            foreground=WHITE,
            arrowcolor=GREEN
        )

    def label(self, parent, text, size=10, color=WHITE, bold=False, bg=None):
        return tk.Label(
            parent, text=text, bg=bg or parent.cget("bg"), fg=color,
            font=("Segoe UI", size, "bold" if bold else "normal")
        )

    def button(self, parent, text, command, primary=False, compact=False):
        return tk.Button(
            parent, text=text, command=command,
            bg=GREEN if primary else CARD_ALT,
            fg=BG if primary else GREEN,
            activebackground="#D0FF9A" if primary else "#30452F",
            activeforeground=BG if primary else WHITE,
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=11 if compact else 15,
            pady=7 if compact else 10
        )

    def panel(self, parent, **kwargs):
        return tk.Frame(
            parent, bg=PANEL, highlightbackground=BORDER,
            highlightthickness=1, **kwargs
        )

    @staticmethod
    def money(value):
        return "₹{:,.2f}".format(float(value or 0))

    # ---------------- MAIN INTERFACE ----------------

    def build_interface(self):
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR, width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=18, pady=25)
        tk.Label(
            brand, text="✦", bg=GREEN, fg=BG,
            font=("Segoe UI", 17, "bold"), padx=9, pady=5
        ).pack(side="left")
        self.label(brand, "Folia 2.0", 19, WHITE, True, SIDEBAR).pack(side="left", padx=9)

        self.label(self.sidebar, "OVERVIEW", 8, MUTED, True, SIDEBAR).pack(
            anchor="w", padx=20, pady=(22, 9)
        )
        self.nav_button("▦   Dashboard", self.show_dashboard)
        self.nav_button("▤   Transactions", self.focus_transactions)
        self.nav_button("◈   Analytics", self.focus_analytics)

        self.label(self.sidebar, "MANAGE", 8, MUTED, True, SIDEBAR).pack(
            anchor="w", padx=20, pady=(24, 9)
        )
        self.nav_button("▣   Monthly Budget", self.set_budget)
        self.nav_button("◎   Savings Goal", self.set_goal)
        self.nav_button("↓   Export Report", self.export_csv)

        self.label(self.sidebar, "SETTINGS", 8, MUTED, True, SIDEBAR).pack(
            anchor="w", padx=20, pady=(24, 9)
        )
        self.nav_button("⚙   About Folia", self.about)

        self.label(
            self.sidebar, "PERSONAL FINANCE", 8, MUTED, False, SIDEBAR
        ).pack(side="bottom", pady=18)

        # Scrollable main dashboard area (sidebar stays fixed)
        scroll_host = tk.Frame(self.root, bg=BG)
        scroll_host.pack(side="left", fill="both", expand=True)

        self.dashboard_canvas = tk.Canvas(
            scroll_host, bg=BG, highlightthickness=0, borderwidth=0
        )
        dashboard_scrollbar = ttk.Scrollbar(
            scroll_host, orient="vertical",
            command=self.dashboard_canvas.yview
        )
        self.dashboard_canvas.configure(
            yscrollcommand=dashboard_scrollbar.set
        )

        dashboard_scrollbar.pack(side="right", fill="y")
        self.dashboard_canvas.pack(side="left", fill="both", expand=True)

        self.main = tk.Frame(self.dashboard_canvas, bg=BG)
        self.dashboard_window = self.dashboard_canvas.create_window(
            (0, 0), window=self.main, anchor="nw"
        )

        def update_scroll_region(event=None):
            self.dashboard_canvas.configure(
                scrollregion=self.dashboard_canvas.bbox("all")
            )

        def resize_dashboard(event):
            self.dashboard_canvas.itemconfigure(
                self.dashboard_window, width=event.width
            )

        self.main.bind("<Configure>", update_scroll_region)
        self.dashboard_canvas.bind("<Configure>", resize_dashboard)

        def on_mousewheel(event):
            # Windows and macOS
            if event.delta:
                self.dashboard_canvas.yview_scroll(
                    int(-1 * (event.delta / 120)), "units"
                )

        def bind_mousewheel(widget):
            widget.bind("<MouseWheel>", on_mousewheel, add="+")
            for child in widget.winfo_children():
                bind_mousewheel(child)

        # Bind after the interface has been created, so new widgets are included.
        self.root.after(500, lambda: bind_mousewheel(self.main))

        # Top header
        top = tk.Frame(self.main, bg=BG)
        top.pack(fill="x", padx=22, pady=(17, 12))

        left = tk.Frame(top, bg=BG)
        left.pack(side="left")
        self.label(left, "Home  /  Dashboard", 8, MUTED, bg=BG).pack(anchor="w")
        self.label(left, "Financial Overview", 22, WHITE, True, BG).pack(anchor="w", pady=(4, 0))

        actions = tk.Frame(top, bg=BG)
        actions.pack(side="right")
        self.button(actions, "＋ Add Transaction", self.add_transaction, True).pack(side="left", padx=4)
        self.button(actions, "Export CSV", self.export_csv).pack(side="left", padx=4)

        # Summary cards
        self.cards_frame = tk.Frame(self.main, bg=BG)
        self.cards_frame.pack(fill="x", padx=14, pady=5)

        self.balance_value = self.make_summary_card("Net Balance", "₹0.00", GREEN)
        self.expense_value = self.make_summary_card("Total Expenses", "₹0.00", RED)
        self.income_value = self.make_summary_card("Total Income", "₹0.00", MINT)
        self.savings_value = self.make_summary_card("Savings Rate", "0%", YELLOW)

        # Budget and savings progress
        progress_row = tk.Frame(self.main, bg=BG)
        progress_row.pack(fill="x", padx=22, pady=9)

        self.budget_panel = self.panel(progress_row)
        self.budget_panel.pack(side="left", fill="both", expand=True, padx=(0, 7))
        self.goal_panel = self.panel(progress_row)
        self.goal_panel.pack(side="left", fill="both", expand=True, padx=(7, 0))

        self.build_progress_panel(
            self.budget_panel, "Monthly Budget", "budget"
        )
        self.build_progress_panel(
            self.goal_panel, "Savings Goal", "goal"
        )

        # Analytics area
        analytics_row = tk.Frame(self.main, bg=BG)
        analytics_row.pack(fill="both", expand=True, padx=22, pady=8)

        self.chart_panel = self.panel(analytics_row)
        self.chart_panel.pack(side="left", fill="both", expand=True, padx=(0, 7))

        chart_header = tk.Frame(self.chart_panel, bg=PANEL)
        chart_header.pack(fill="x", padx=15, pady=(13, 3))
        self.label(chart_header, "Monthly Expense Analytics", 13, WHITE, True, PANEL).pack(side="left")
        self.month_combo = ttk.Combobox(
            chart_header, textvariable=self.month_var,
            values=["All time", "This month", "This year"],
            state="readonly", width=12
        )
        self.month_combo.pack(side="right")
        self.month_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        self.chart_total = self.label(
            self.chart_panel, "₹0.00", 20, GREEN, True, PANEL
        )
        self.chart_total.pack(anchor="w", padx=16, pady=5)

        self.chart = tk.Canvas(
            self.chart_panel, bg=PANEL, height=175, highlightthickness=0
        )
        self.chart.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.chart.bind("<Configure>", lambda e: self.draw_chart())

        self.category_panel = self.panel(analytics_row, width=270)
        self.category_panel.pack(side="right", fill="y", padx=(7, 0))
        self.category_panel.pack_propagate(False)
        self.label(
            self.category_panel, "Spending by Category", 13, WHITE, True, PANEL
        ).pack(anchor="w", padx=15, pady=(14, 8))
        self.category_canvas = tk.Canvas(
            self.category_panel, bg=PANEL, height=145, highlightthickness=0
        )
        self.category_canvas.pack(fill="x", padx=10)
        self.category_legend = tk.Frame(self.category_panel, bg=PANEL)
        self.category_legend.pack(fill="both", expand=True, padx=14, pady=5)

        # Transactions
        self.tx_panel = self.panel(self.main)
        self.tx_panel.pack(fill="both", expand=True, padx=22, pady=(4, 17))

        tx_head = tk.Frame(self.tx_panel, bg=PANEL)
        tx_head.pack(fill="x", padx=14, pady=12)
        self.label(tx_head, "Recent Transactions", 13, WHITE, True, PANEL).pack(side="left")

        tools = tk.Frame(tx_head, bg=PANEL)
        tools.pack(side="right")
        self.search_entry = tk.Entry(
            tools, textvariable=self.search_var, width=18,
            bg=CARD_ALT, fg=WHITE, insertbackground=WHITE,
            relief="flat", font=("Segoe UI", 9)
        )
        self.search_entry.pack(side="left", padx=4, ipady=7)
        self.search_entry.insert(0, "")
        self.search_var.trace_add("write", lambda *_: self.update_table())

        self.filter_combo = ttk.Combobox(
            tools, textvariable=self.filter_var,
            values=["All", "Income", "Expense"],
            state="readonly", width=9
        )
        self.filter_combo.pack(side="left", padx=4)
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self.update_table())

        self.button(tools, "Edit", self.edit_transaction, compact=True).pack(side="left", padx=3)
        self.button(tools, "Delete", self.delete_transaction, compact=True).pack(side="left", padx=3)

        table_frame = tk.Frame(self.tx_panel, bg=PANEL)
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        columns = ("description", "date", "category", "kind", "amount")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=5
        )
        headings = {
            "description": ("Description", 210),
            "date": ("Date", 105),
            "category": ("Category", 120),
            "kind": ("Type", 95),
            "amount": ("Amount", 135)
        }
        for col, (heading, width) in headings.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="w" if col == "description" else "center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.tag_configure("Income", foreground=GREEN)
        self.tree.tag_configure("Expense", foreground=RED)

        self.status = self.label(self.main, "  Folia 2.0  •  Scroll to explore your dashboard.", 8, MUTED, bg=BG)
        self.status.pack(anchor="w", padx=22, pady=(0, 7))

    def nav_button(self, text, command):
        tk.Button(
            self.sidebar, text=text, command=command,
            bg=SIDEBAR, fg="#B5C0B7",
            activebackground="#263B2B", activeforeground=GREEN,
            relief="flat", anchor="w", font=("Segoe UI", 10),
            padx=19, pady=11, cursor="hand2"
        ).pack(fill="x", padx=7)

    def make_summary_card(self, title, value, color):
        card = tk.Frame(
            self.cards_frame, bg=CARD,
            highlightbackground=BORDER, highlightthickness=1
        )
        card.pack(side="left", fill="both", expand=True, padx=6)
        self.label(card, title, 9, MUTED, bg=CARD).pack(anchor="w", padx=13, pady=(13, 5))
        val = self.label(card, value, 17, color, True, CARD)
        val.pack(anchor="w", padx=13, pady=(0, 12))
        tk.Frame(card, bg=color, height=3, width=58).pack(anchor="w", padx=13, pady=(0, 11))
        return val

    def build_progress_panel(self, parent, title, kind):
        header = tk.Frame(parent, bg=PANEL)
        header.pack(fill="x", padx=14, pady=(10, 3))
        self.label(header, title, 10, WHITE, True, PANEL).pack(side="left")
        if kind == "budget":
            self.button(header, "Set", self.set_budget, compact=True).pack(side="right")
            self.budget_text = self.label(parent, "", 9, MUTED, bg=PANEL)
            self.budget_text.pack(anchor="w", padx=14, pady=2)
            self.budget_bar = tk.Canvas(parent, height=9, bg=PANEL, highlightthickness=0)
            self.budget_bar.pack(fill="x", padx=14, pady=(3, 12))
        else:
            self.button(header, "Set", self.set_goal, compact=True).pack(side="right")
            self.goal_text = self.label(parent, "", 9, MUTED, bg=PANEL)
            self.goal_text.pack(anchor="w", padx=14, pady=2)
            self.goal_bar = tk.Canvas(parent, height=9, bg=PANEL, highlightthickness=0)
            self.goal_bar.pack(fill="x", padx=14, pady=(3, 12))

    # ---------------- TRANSACTIONS ----------------

    def add_transaction(self):
        self.transaction_form("Add Transaction")

    def edit_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Select a transaction", "Select a transaction from the table first.")
            return
        tx_id = int(selected[0])
        row = self.conn.execute(
            "SELECT description, amount, kind, category, tx_date FROM transactions WHERE id=?",
            (tx_id,)
        ).fetchone()
        if row:
            self.transaction_form("Edit Transaction", tx_id, row)

    def transaction_form(self, title, tx_id=None, existing=None):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("420x535")
        win.configure(bg=PANEL)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        self.label(win, "＋ " + title, 19, GREEN, True, PANEL).pack(pady=(20, 15))

        fields = {}
        defaults = existing or ("", "", "Expense", "Food", date.today().isoformat())

        def add_entry(label_text, key, initial):
            self.label(win, label_text, 9, MUTED, bg=PANEL).pack(anchor="w", padx=35, pady=(8, 4))
            entry = tk.Entry(
                win, bg=CARD_ALT, fg=WHITE, insertbackground=WHITE,
                relief="flat", font=("Segoe UI", 10)
            )
            entry.pack(fill="x", padx=35, ipady=8)
            entry.insert(0, str(initial))
            fields[key] = entry

        add_entry("Description", "description", defaults[0])
        add_entry("Amount (₹)", "amount", defaults[1])

        self.label(win, "Transaction Type", 9, MUTED, bg=PANEL).pack(anchor="w", padx=35, pady=(10, 4))
        kind_var = tk.StringVar(value=defaults[2])
        ttk.Combobox(
            win, textvariable=kind_var, values=["Income", "Expense"],
            state="readonly"
        ).pack(fill="x", padx=35, ipady=5)

        self.label(win, "Category", 9, MUTED, bg=PANEL).pack(anchor="w", padx=35, pady=(10, 4))
        category_var = tk.StringVar(value=defaults[3])
        ttk.Combobox(
            win, textvariable=category_var, values=CATEGORIES,
            state="readonly"
        ).pack(fill="x", padx=35, ipady=5)

        add_entry("Date (YYYY-MM-DD)", "tx_date", defaults[4])

        def save():
            try:
                description = fields["description"].get().strip()
                amount = float(fields["amount"].get().strip())
                tx_date = fields["tx_date"].get().strip()

                if not description:
                    raise ValueError("Please enter a description.")
                if amount <= 0:
                    raise ValueError("Amount must be greater than zero.")
                datetime.strptime(tx_date, "%Y-%m-%d")

                values = (
                    description, amount, kind_var.get(),
                    category_var.get(), tx_date
                )
                if tx_id is None:
                    self.conn.execute("""
                        INSERT INTO transactions(description, amount, kind, category, tx_date)
                        VALUES (?, ?, ?, ?, ?)
                    """, values)
                else:
                    self.conn.execute("""
                        UPDATE transactions
                        SET description=?, amount=?, kind=?, category=?, tx_date=?
                        WHERE id=?
                    """, values + (tx_id,))
                self.conn.commit()
                self.refresh_all()
                win.destroy()
                messagebox.showinfo("Success", "Transaction saved successfully.")
            except ValueError as err:
                messagebox.showerror("Invalid input", str(err))
            except sqlite3.Error as err:
                messagebox.showerror("Database error", str(err))

        self.button(win, "SAVE TRANSACTION", save, True).pack(fill="x", padx=35, pady=22)

    def delete_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Select a transaction", "Select a transaction first.")
            return
        if messagebox.askyesno("Confirm delete", "Delete the selected transaction?"):
            try:
                self.conn.execute("DELETE FROM transactions WHERE id=?", (int(selected[0]),))
                self.conn.commit()
                self.refresh_all()
            except (sqlite3.Error, ValueError) as err:
                messagebox.showerror("Delete error", str(err))

    # ---------------- FILTERING / CALCULATIONS ----------------

    def filtered_transactions(self):
        rows = self.fetch_transactions()
        today = date.today()
        mode = self.month_var.get()

        if mode == "This month":
            rows = [r for r in rows if r[5][:7] == today.strftime("%Y-%m")]
        elif mode == "This year":
            rows = [r for r in rows if r[5][:4] == str(today.year)]
        return rows

    def refresh_all(self):
        try:
            rows = self.filtered_transactions()
            income = sum(r[2] for r in rows if r[3] == "Income")
            expense = sum(r[2] for r in rows if r[3] == "Expense")
            balance = income - expense
            savings_rate = (balance / income * 100) if income else 0

            self.balance_value.config(text=self.money(balance))
            self.expense_value.config(text=self.money(expense))
            self.income_value.config(text=self.money(income))
            self.savings_value.config(text=f"{savings_rate:.1f}%")
            self.chart_total.config(text=self.money(expense))

            self.update_progress()
            self.update_table()
            self.draw_chart()
            self.draw_category_chart()
            self.status.config(text=f"  {len(self.fetch_transactions())} transaction(s) saved  •  Database: {DB_NAME}")
        except (sqlite3.Error, tk.TclError) as err:
            messagebox.showerror("Dashboard error", str(err))

    def update_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = self.search_var.get().strip().lower()
        kind_filter = self.filter_var.get()

        for row in self.filtered_transactions():
            tx_id, description, amount, kind, category, tx_date = row
            if query and query not in description.lower() and query not in category.lower():
                continue
            if kind_filter != "All" and kind != kind_filter:
                continue
            self.tree.insert(
                "", "end", iid=str(tx_id),
                values=(description, tx_date, category, kind, self.money(amount)),
                tags=(kind,)
            )

    # ---------------- BUDGET / SAVINGS GOAL ----------------

    def set_budget(self):
        current = self.get_setting("monthly_budget", "15000")
        value = simpledialog.askfloat(
            "Monthly Budget", "Set your monthly expense limit (₹):",
            initialvalue=float(current), minvalue=1, parent=self.root
        )
        if value is not None:
            self.set_setting("monthly_budget", value)
            self.update_progress()

    def set_goal(self):
        current = self.get_setting("savings_goal", "20000")
        value = simpledialog.askfloat(
            "Savings Goal", "Set your savings target (₹):",
            initialvalue=float(current), minvalue=1, parent=self.root
        )
        if value is not None:
            self.set_setting("savings_goal", value)
            self.update_progress()

    def update_progress(self):
        today = date.today()
        month_rows = [
            r for r in self.fetch_transactions()
            if r[5][:7] == today.strftime("%Y-%m")
        ]
        monthly_expense = sum(r[2] for r in month_rows if r[3] == "Expense")
        monthly_income = sum(r[2] for r in month_rows if r[3] == "Income")
        monthly_saving = max(0, monthly_income - monthly_expense)

        budget = float(self.get_setting("monthly_budget", "15000"))
        goal = float(self.get_setting("savings_goal", "20000"))

        budget_pct = monthly_expense / budget if budget else 0
        goal_pct = monthly_saving / goal if goal else 0

        self.budget_text.config(
            text=f"{self.money(monthly_expense)} spent of {self.money(budget)}  •  {max(0, budget-monthly_expense):,.2f} remaining"
        )
        self.goal_text.config(
            text=f"{self.money(monthly_saving)} saved of {self.money(goal)}"
        )

        self.draw_progress_bar(self.budget_bar, budget_pct, RED if budget_pct > 1 else GREEN)
        self.draw_progress_bar(self.goal_bar, goal_pct, MINT)

        if budget_pct > 1:
            self.status.config(text="  Budget alert: monthly spending has exceeded your set limit.")

    def draw_progress_bar(self, canvas, fraction, color):
        canvas.delete("all")
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 100)
        canvas.create_rectangle(0, 1, width, 9, fill="#354239", outline="")
        canvas.create_rectangle(
            0, 1, width * min(fraction, 1), 9, fill=color, outline=""
        )

    # ---------------- CHARTS ----------------

    def draw_chart(self):
        if not hasattr(self, "chart"):
            return
        self.chart.delete("all")
        width = max(self.chart.winfo_width(), 300)
        height = max(self.chart.winfo_height(), 150)

        monthly = defaultdict(float)
        for row in self.filtered_transactions():
            if row[3] == "Expense":
                try:
                    dt = datetime.strptime(row[5], "%Y-%m-%d")
                    monthly[dt.strftime("%b")] += row[2]
                except ValueError:
                    pass

        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        values = [monthly[m] for m in months]
        max_value = max(values) if max(values) else 1

        left, right = 25, width - 15
        base = height - 28
        chart_h = height - 60
        slot = (right - left) / 12
        bar_w = max(9, slot * 0.55)

        for i, (month, value) in enumerate(zip(months, values)):
            x = left + i * slot + (slot - bar_w) / 2
            bar_h = (value / max_value) * chart_h
            color = GREEN if i == date.today().month - 1 else "#354239"
            self.chart.create_rectangle(
                x, base - bar_h, x + bar_w, base,
                fill=color, outline=""
            )
            self.chart.create_text(
                x + bar_w / 2, base + 13, text=month,
                fill=MUTED, font=("Segoe UI", 7)
            )
        self.chart.create_line(left, base, right, base, fill=BORDER)

    def draw_category_chart(self):
        if not hasattr(self, "category_canvas"):
            return
        self.category_canvas.delete("all")
        for widget in self.category_legend.winfo_children():
            widget.destroy()

        totals = defaultdict(float)
        for row in self.filtered_transactions():
            if row[3] == "Expense":
                totals[row[4]] += row[2]

        total = sum(totals.values())
        if total <= 0:
            self.category_canvas.create_text(
                125, 65, text="No expense data yet",
                fill=MUTED, font=("Segoe UI", 9)
            )
            return

        palette = [GREEN, MINT, RED, YELLOW, PURPLE, "#66B8FF", "#FF9DCE", "#AAB5AE"]
        start = 0
        for index, (name, amount) in enumerate(
            sorted(totals.items(), key=lambda x: x[1], reverse=True)
        ):
            extent = amount / total * 360
            color = palette[index % len(palette)]
            self.category_canvas.create_arc(
                60, 5, 190, 135, start=start, extent=extent,
                fill=color, outline=PANEL, width=2, style=tk.PIESLICE
            )
            start += extent

            line = tk.Frame(self.category_legend, bg=PANEL)
            line.pack(fill="x", pady=2)
            tk.Label(line, text="●", fg=color, bg=PANEL).pack(side="left")
            tk.Label(
                line, text=f"{name}  {amount/total*100:.1f}%",
                fg=WHITE, bg=PANEL, font=("Segoe UI", 8)
            ).pack(side="left", padx=5)

    # ---------------- EXPORT / NAVIGATION ----------------

    def export_csv(self):
        rows = self.fetch_transactions()
        if not rows:
            messagebox.showinfo("No data", "There are no transactions to export.")
            return

        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".csv",
            filetypes=[("CSV file", "*.csv")],
            initialfile="Folia_Financial_Report.csv"
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(["ID", "Description", "Amount", "Type", "Category", "Date"])
                writer.writerows(rows)
            messagebox.showinfo("Export complete", f"Report saved successfully:\n{path}")
        except OSError as err:
            messagebox.showerror("Export error", str(err))

    def show_dashboard(self):
        self.month_var.set("All time")
        self.filter_var.set("All")
        self.search_var.set("")
        self.refresh_all()

    def focus_transactions(self):
        self.search_entry.focus_set()

    def focus_analytics(self):
        self.chart_panel.focus_set()

    def about(self):
        messagebox.showinfo(
            "About Folia 2.0",
            "Folia 2.0 - Personal Expense Tracker\n\n"
            "Built with Python, Tkinter and SQLite.\n"
            "Features: income and expense tracking, budget management, "
            "savings goals, charts, transaction editing, searching and CSV reports."
        )

    def close_app(self):
        try:
            self.conn.close()
        finally:
            self.root.destroy()


if __name__ == "__main__":
    try:
        window = tk.Tk()
        app = FoliaApp(window)
        window.mainloop()
    except Exception as error:
        messagebox.showerror("Folia startup error", str(error))