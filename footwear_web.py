import psycopg2
import customtkinter as ctk
from datetime import datetime
from tkinter import messagebox

# Setup modern theme
ctk.set_appearance_mode("System")  
ctk.set_default_color_theme("blue")  

# LOCAL DATABASE URI
DB_URI = "postgresql://postgres:Footwearshop2026@db.idnqabtleeogeazbcmtw.supabase.co:5432/postgres"

# DATABASE INITIALIZATION WITH EXPENSES TABLE
def init_database():
    try:
        conn = psycopg2.connect(DB_URI, connect_timeout=5)
        cursor = conn.cursor()
        print("🚀 Synchronizing Local Database with Analytics...")

        cursor.execute("CREATE TABLE IF NOT EXISTS shop_users (id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('Admin', 'Manager', 'Cashier')));")
        cursor.execute("CREATE TABLE IF NOT EXISTS items (id SERIAL PRIMARY KEY, barcode_sku TEXT UNIQUE, name TEXT NOT NULL, brand TEXT, size INTEGER, color TEXT, category TEXT CHECK (category IN ('Men', 'Women', 'Kids')), purchase_price REAL DEFAULT 0.0, selling_price REAL NOT NULL, stock INTEGER DEFAULT 0, low_stock_threshold INTEGER DEFAULT 5);")
        cursor.execute("CREATE TABLE IF NOT EXISTS stock_entries (id SERIAL PRIMARY KEY, item_id INTEGER REFERENCES items(id), quantity INTEGER NOT NULL, purchase_price REAL NOT NULL, purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP);")
        cursor.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, item_id INTEGER REFERENCES items(id), quantity INTEGER NOT NULL, total_amount REAL NOT NULL, sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP);")
        
        # NEW TABLE FOR EXPENSES MODULE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id SERIAL PRIMARY KEY,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                expense_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        cursor.execute("SELECT COUNT(*) FROM shop_users WHERE username='admin'")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO shop_users (username, password, role) VALUES (%s, %s, %s)", ("admin", "admin123", "Admin"))
            
        conn.commit()
    except Exception as e:
        print("❌ DB Initialization Error:", e)
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()

# MAIN APPLICATION WINDOW
class MainAppWindow(ctk.CTk):
    def __init__(self, username, role):
        super().__init__()
        
        self.title("Footwear Shop Management System Pro")
        self.geometry("950x700")
        
        self.cart_items = [] 
        
        info_text = f"Logged in as: {username} ({role})"
        self.info_label = ctk.CTkLabel(self, text=info_text, font=ctk.CTkFont(size=12, weight="bold"), text_color="gray")
        self.info_label.pack(anchor="ne", padx=20, pady=5)
        
        self.title_label = ctk.CTkLabel(self, text="FOOTWEAR ERP & ANALYTICS", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.pack(pady=10)
        
        self.tabview = ctk.CTkTabview(self, width=900, height=580)
        self.tabview.pack(pady=10, padx=20)
        
        self.tabview.add("Dashboard")
        self.tabview.add("Sales Billing")
        self.tabview.add("Stock Management")
        self.tabview.add("Expense Tracker")  # NEW TAB
        
        self.setup_dashboard_tab()
        self.setup_sales_tab()
        self.setup_stock_tab()
        self.setup_expense_tab() # INIALIZE NEW TAB

    def setup_dashboard_tab(self):
        tab = self.tabview.tab("Dashboard")
        tab.grid_columnconfigure((0, 1, 2), weight=1, pad=15)
        tab.grid_rowconfigure((0, 1), weight=1, pad=15)
        
        title_font = ctk.CTkFont(size=13, weight="normal")
        value_font = ctk.CTkFont(size=22, weight="bold")
        
        self.card1 = ctk.CTkFrame(tab, fg_color="#1e3d59")
        self.card1.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.card1, text="TODAY SALES", font=title_font, text_color="white").pack(pady=10)
        self.lbl_today_sales = ctk.CTkLabel(self.card1, text="Rs. 0.00", font=value_font, text_color="#ffc13b")
        self.lbl_today_sales.pack()

        self.card2 = ctk.CTkFrame(tab, fg_color="#ff4d4d")
        self.card2.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.card2, text="TOTAL EXPENSES (MONTH)", font=title_font, text_color="white").pack(pady=10)
        self.lbl_total_expenses = ctk.CTkLabel(self.card2, text="Rs. 0.00", font=value_font, text_color="white")
        self.lbl_total_expenses.pack()

        # NET PROFIT CARD (REAL BUSINESS METRIC)
        self.card3 = ctk.CTkFrame(tab, fg_color="#17b978")
        self.card3.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.card3, text="NET PROFIT (MONTH)", font=title_font, text_color="white").pack(pady=10)
        self.lbl_net_profit = ctk.CTkLabel(self.card3, text="Rs. 0.00", font=value_font, text_color="white")
        self.lbl_net_profit.pack()

        self.card4 = ctk.CTkFrame(tab, fg_color="#f5f5f5", border_width=1, border_color="gray")
        self.card4.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.card4, text="AVAILABLE STOCK", font=title_font, text_color="black").pack(pady=10)
        self.lbl_avail_stock = ctk.CTkLabel(self.card4, text="0 Items", font=value_font, text_color="black")
        self.lbl_avail_stock.pack()

        self.card5 = ctk.CTkFrame(tab, fg_color="orange")
        self.card5.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.card5, text="LOW STOCK ALERT", font=title_font, text_color="white").pack(pady=10)
        self.lbl_low_stock = ctk.CTkLabel(self.card5, text="0 Items", font=value_font, text_color="white")
        self.lbl_low_stock.pack()
        
        self.refresh_btn = ctk.CTkButton(tab, text="🔄 Refresh Analytics", font=ctk.CTkFont(weight="bold"), command=self.refresh_dashboard_data)
        self.refresh_btn.grid(row=1, column=2, padx=10, pady=10)
        
        self.refresh_dashboard_data()

    def refresh_dashboard_data(self):
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            
            # Today's Sales
            cursor.execute("SELECT SUM(total_amount) FROM orders WHERE DATE(sale_date) = CURRENT_DATE")
            self.lbl_today_sales.configure(text=f"Rs. {cursor.fetchone()[0] or 0.0:,.2f}")
            
            # Current Month's Total Expenses
            cursor.execute("SELECT SUM(amount) FROM expenses WHERE EXTRACT(MONTH FROM expense_date) = EXTRACT(MONTH FROM CURRENT_DATE)")
            monthly_expenses = cursor.fetchone()[0] or 0.0
            self.lbl_total_expenses.configure(text=f"Rs. {monthly_expenses:,.2f}")
            
            # Net Profit Calculation Logic: (Sales Revenue - Cost Price of Items Sold) - Total Expenses
            cursor.execute("""
                SELECT 
                    SUM(o.total_amount) as revenue,
                    SUM(o.quantity * i.purchase_price) as total_cost
                FROM orders o
                JOIN items i ON o.item_id = i.id
                WHERE EXTRACT(MONTH FROM o.sale_date) = EXTRACT(MONTH FROM CURRENT_DATE)
            """)
            rev_data = cursor.fetchone()
            monthly_revenue = rev_data[0] or 0.0
            cost_of_goods_sold = rev_data[1] or 0.0
            
            gross_profit = monthly_revenue - cost_of_goods_sold
            net_profit = gross_profit - monthly_expenses
            
            self.lbl_net_profit.configure(text=f"Rs. {net_profit:,.2f}")
            
            # Stock Data
            cursor.execute("SELECT SUM(stock) FROM items")
            self.lbl_avail_stock.configure(text=f"{cursor.fetchone()[0] or 0} Items")
            
            cursor.execute("SELECT COUNT(*) FROM items WHERE stock <= low_stock_threshold")
            self.lbl_low_stock.configure(text=f"{cursor.fetchone()[0] or 0} Items")
            
        except Exception as e: 
            print("Dashboard Refresh Error:", e)
        finally:
            if 'conn' in locals() and conn:
                cursor.close()
                conn.close()

    def setup_sales_tab(self):
        tab = self.tabview.tab("Sales Billing")
        
        left_frame = ctk.CTkFrame(tab, width=300)
        left_frame.pack(side="left", fill="y", padx=10, pady=10)
        
        ctk.CTkLabel(left_frame, text="Barcode or Product ID:", font=ctk.CTkFont(weight="bold")).pack(pady=(15,2))
        self.sales_pid_entry = ctk.CTkEntry(left_frame, width=220, placeholder_text="Scan Barcode / Enter ID")
        self.sales_pid_entry.pack(pady=5)
        self.sales_pid_entry.bind("<Return>", lambda e: self.add_to_cart())
        
        ctk.CTkLabel(left_frame, text="Quantity:", font=ctk.CTkFont(weight="bold")).pack(pady=(10,2))
        self.sales_qty_entry = ctk.CTkEntry(left_frame, width=220)
        self.sales_qty_entry.pack(pady=5)
        self.sales_qty_entry.insert(0, "1")
        
        self.add_cart_btn = ctk.CTkButton(left_frame, text="🛒 Add to Bill", fg_color="#ffc13b", text_color="black", font=ctk.CTkFont(weight="bold"), command=self.add_to_cart)
        self.add_cart_btn.pack(pady=15)
        
        self.clear_cart_btn = ctk.CTkButton(left_frame, text="🗑️ Clear Bill", fg_color="gray", command=self.clear_bill)
        self.clear_cart_btn.pack(pady=5)
        
        right_frame = ctk.CTkFrame(tab)
        right_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        self.bill_area = ctk.CTkTextbox(right_frame, width=450, height=300, font=ctk.CTkFont(family="Courier", size=12))
        self.bill_area.pack(pady=10, padx=10, fill="both", expand=True)
        
        self.lbl_bill_total = ctk.CTkLabel(right_frame, text="Total: Rs. 0.00", font=ctk.CTkFont(size=22, weight="bold"), text_color="#17b978")
        self.lbl_bill_total.pack(pady=5)
        
        self.checkout_btn = ctk.CTkButton(right_frame, text="🧾 Complete & Print Bill", fg_color="green", height=40, font=ctk.CTkFont(size=15, weight="bold"), command=self.complete_checkout)
        self.checkout_btn.pack(pady=10, fill="x", padx=20)
        
        self.sales_status = ctk.CTkLabel(right_frame, text="", font=ctk.CTkFont(size=13, weight="bold"))
        self.sales_status.pack(pady=5)
        
        self.update_bill_display()

    def add_to_cart(self):
        search_input = self.sales_pid_entry.get().strip()
        qty_input = self.sales_qty_entry.get().strip()
        if not search_input or not qty_input: return
            
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, selling_price, stock FROM items WHERE id = %s OR barcode_sku = %s", 
                           (int(search_input) if search_input.isdigit() else -1, search_input))
            product = cursor.fetchone()
            
            if not product:
                self.sales_status.configure(text="❌ Item not found!", text_color="red")
                return
                
            pid, name, price, stock = product
            qty = int(qty_input)
            
            if stock < qty:
                self.sales_status.configure(text=f"❌ Low Stock! Only {stock} available.", text_color="orange")
                return
                
            for item in self.cart_items:
                if item['id'] == pid:
                    item['qty'] += qty
                    item['total'] = item['qty'] * item['price']
                    break
            else:
                self.cart_items.append({'id': pid, 'name': name, 'price': price, 'qty': qty, 'total': price * qty})
                
            self.sales_status.configure(text=f"➕ Added {name}!", text_color="green")
            self.sales_pid_entry.delete(0, 'end')
            self.update_bill_display()
        except Exception as e: 
            print(e)
        finally:
            if 'conn' in locals() and conn: conn.close()

    def update_bill_display(self):
        self.bill_area.delete("1.0", "end")
        header = f"{'Item Name':<20} | {'Qty':<5} | {'Price':<8} | {'Total':<10}\n" + "-"*50 + "\n"
        self.bill_area.insert("end", header)
        grand_total = 0.0
        for item in self.cart_items:
            self.bill_area.insert("end", f"{item['name']:<20} | {item['qty']:<5} | {item['price']:<8.2f} | {item['total']:<10.2f}\n")
            grand_total += item['total']
        self.lbl_bill_total.configure(text=f"Total: Rs. {grand_total:,.2f}")

    def clear_bill(self):
        self.cart_items = []
        self.update_bill_display()

    def complete_checkout(self):
        if not self.cart_items: return
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            for item in self.cart_items:
                cursor.execute("UPDATE items SET stock = stock - %s WHERE id = %s", (item['qty'], item['id']))
                cursor.execute("INSERT INTO orders (item_id, quantity, total_amount) VALUES (%s, %s, %s)", (item['id'], item['qty'], item['total']))
            conn.commit()
            self.clear_bill()
            self.refresh_dashboard_data()
            self.sales_status.configure(text="✔️ Bill Saved Successfully!", text_color="green")
        except Exception as e: 
            messagebox.showerror("Error", str(e))
        finally:
            if 'conn' in locals() and conn: conn.close()

    def setup_stock_tab(self):
        tab = self.tabview.tab("Stock Management")
        tab.grid_columnconfigure((0, 1, 2, 3), weight=1, pad=10)
        
        ctk.CTkLabel(tab, text="Barcode / SKU:").grid(row=0, column=0, padx=15, pady=10, sticky="w")
        self.p_barcode = ctk.CTkEntry(tab, width=180)
        self.p_barcode.grid(row=0, column=1, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Product Name:").grid(row=0, column=2, padx=15, pady=10, sticky="w")
        self.p_name = ctk.CTkEntry(tab, width=180)
        self.p_name.grid(row=0, column=3, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Brand:").grid(row=1, column=0, padx=15, pady=10, sticky="w")
        self.p_brand = ctk.CTkEntry(tab, width=180)
        self.p_brand.grid(row=1, column=1, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Color:").grid(row=1, column=2, padx=15, pady=10, sticky="w")
        self.p_color = ctk.CTkEntry(tab, width=180)
        self.p_color.grid(row=1, column=3, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Size (UK/IND):").grid(row=2, column=0, padx=15, pady=10, sticky="w")
        self.p_size = ctk.CTkEntry(tab, width=180)
        self.p_size.grid(row=2, column=1, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Category:").grid(row=2, column=2, padx=15, pady=10, sticky="w")
        self.p_cat = ctk.CTkOptionMenu(tab, width=180, values=["Men", "Women", "Kids"])
        self.p_cat.grid(row=2, column=3, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Purchase Price:").grid(row=3, column=0, padx=15, pady=10, sticky="w")
        self.p_cost = ctk.CTkEntry(tab, width=180)
        self.p_cost.grid(row=3, column=1, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Selling Price:").grid(row=3, column=2, padx=15, pady=10, sticky="w")
        self.p_price = ctk.CTkEntry(tab, width=180)
        self.p_price.grid(row=3, column=3, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Opening Stock Qty:").grid(row=4, column=0, padx=15, pady=10, sticky="w")
        self.p_qty = ctk.CTkEntry(tab, width=180)
        self.p_qty.grid(row=4, column=1, padx=15, pady=10)
        
        ctk.CTkLabel(tab, text="Low Stock Alert:").grid(row=4, column=2, padx=15, pady=10, sticky="w")
        self.p_limit = ctk.CTkEntry(tab, width=180)
        self.p_limit.grid(row=4, column=3, padx=15, pady=10)
        self.p_limit.insert(0, "5")
        
        ctk.CTkButton(tab, text="➕ Save Product to Stock", font=ctk.CTkFont(weight="bold"), width=250, height=40, command=self.add_new_stock).grid(row=5, column=1, columnspan=2, pady=25)
        self.stock_status = ctk.CTkLabel(tab, text="")
        self.stock_status.grid(row=6, column=0, columnspan=4, pady=5)

    def add_new_stock(self):
        barcode = self.p_barcode.get().strip()
        name = self.p_name.get().strip()
        brand = self.p_brand.get().strip()
        color = self.p_color.get().strip()
        size = self.p_size.get().strip()
        category = self.p_cat.get()
        purchase_price = self.p_cost.get().strip()
        selling_price = self.p_price.get().strip()
        qty = self.p_qty.get().strip()
        limit = self.p_limit.get().strip()
        
        if not (name and size and purchase_price and selling_price and qty): return
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            query = "INSERT INTO items (barcode_sku, name, brand, size, color, category, purchase_price, selling_price, stock, low_stock_threshold) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;"
            cursor.execute(query, (barcode if barcode else None, name, brand if brand else None, int(size), color if color else None, category, float(purchase_price), float(selling_price), int(qty), int(limit)))
            product_id = cursor.fetchone()[0]
            cursor.execute("INSERT INTO stock_entries (item_id, quantity, purchase_price) VALUES (%s, %s, %s)", (product_id, int(qty), float(purchase_price)))
            conn.commit()
            self.stock_status.configure(text=f"✔️ Product '{name}' added!", text_color="green")
            self.refresh_dashboard_data()
        except Exception as e: 
            self.stock_status.configure(text=f"❌ Error: {e}", text_color="red")
        finally:
            if 'conn' in locals() and conn: conn.close()

    # NEW METHOD: EXPENSE TRACKER UI
    def setup_expense_tab(self):
        tab = self.tabview.tab("Expense Tracker")
        tab.grid_columnconfigure((0,1), weight=1)
        
        # Left Side Form
        form_frame = ctk.CTkFrame(tab, width=350)
        form_frame.pack(side="left", fill="both", padx=15, pady=15, expand=True)
        
        ctk.CTkLabel(form_frame, text="ADD SHOP EXPENSE", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=15)
        
        ctk.CTkLabel(form_frame, text="Expense Category:").pack(anchor="w", padx=30, pady=2)
        self.exp_category = ctk.CTkOptionMenu(form_frame, width=220, values=["Rent", "Electricity Bill", "Staff Salary", "Tea/Snacks", "Transport", "Marketing", "Others"])
        self.exp_category.pack(pady=5)
        
        ctk.CTkLabel(form_frame, text="Amount (Rs.): *").pack(anchor="w", padx=30, pady=2)
        self.exp_amount = ctk.CTkEntry(form_frame, width=220, placeholder_text="Enter Amount")
        self.exp_amount.pack(pady=5)
        
        ctk.CTkLabel(form_frame, text="Description / Notes:").pack(anchor="w", padx=30, pady=2)
        self.exp_desc = ctk.CTkEntry(form_frame, width=220, placeholder_text="e.g., June Month Rent")
        self.exp_desc.pack(pady=5)
        
        self.save_exp_btn = ctk.CTkButton(form_frame, text="💾 Save Expense", fg_color="#ff4d4d", hover_color="#cc0000", font=ctk.CTkFont(weight="bold"), command=self.save_expense)
        self.save_exp_btn.pack(pady=20)
        
        self.exp_status = ctk.CTkLabel(form_frame, text="")
        self.exp_status.pack()
        
        # Right Side History Log
        view_frame = ctk.CTkFrame(tab)
        view_frame.pack(side="right", fill="both", padx=15, pady=15, expand=True)
        
        ctk.CTkLabel(view_frame, text="RECENT EXPENSES LOG", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)
        self.expense_log_area = ctk.CTkTextbox(view_frame, width=400, font=ctk.CTkFont(family="Courier", size=11))
        self.expense_log_area.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.update_expense_log()

    def save_expense(self):
        cat = self.exp_category.get()
        amt = self.exp_amount.get().strip()
        desc = self.exp_desc.get().strip()
        
        if not amt:
            self.exp_status.configure(text="❌ Amount is required!", text_color="red")
            return
            
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO expenses (category, amount, description) VALUES (%s, %s, %s)", (cat, float(amt), desc if desc else None))
            conn.commit()
            
            self.exp_status.configure(text="✔️ Expense logged successfully!", text_color="green")
            self.exp_amount.delete(0, 'end')
            self.exp_desc.delete(0, 'end')
            
            self.update_expense_log()
            self.refresh_dashboard_data() # Instantly update P&L cards
        except Exception as e:
            self.exp_status.configure(text=f"❌ Error: {e}", text_color="red")
        finally:
            if 'conn' in locals() and conn: conn.close()

    def update_expense_log(self):
        self.expense_log_area.delete("1.0", "end")
        header = f"{'Date':<11} | {'Category':<15} | {'Amount':<10}\n" + "-"*42 + "\n"
        self.expense_log_area.insert("end", header)
        
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            cursor.execute("SELECT expense_date::date, category, amount FROM expenses ORDER BY expense_date DESC LIMIT 15")
            logs = cursor.fetchall()
            
            for log in logs:
                date_str = str(log[0])
                self.expense_log_area.insert("end", f"{date_str:<11} | {log[1]:<15} | Rs. {log[2]:<10.2f}\n")
        except Exception as e:
            print(e)
        finally:
            if 'conn' in locals() and conn: conn.close()

# SIMPLE USER LOGIN WINDOW
class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Login")
        self.geometry("400x400")
        self.resizable(False, False)
        
        self.label = ctk.CTkLabel(self, text="USER LOGIN", font=ctk.CTkFont(size=20, weight="bold"))
        self.label.pack(pady=30)
        
        self.username_entry = ctk.CTkEntry(self, width=250, placeholder_text="Username")
        self.username_entry.pack(pady=15)
        
        self.password_entry = ctk.CTkEntry(self, width=250, placeholder_text="Password", show="*")
        self.password_entry.pack(pady=15)
        
        self.login_btn = ctk.CTkButton(self, text="Login", width=250, command=self.check_login)
        self.login_btn.pack(pady=25)
        
        self.status_label = ctk.CTkLabel(self, text="", text_color="red")
        self.status_label.pack(pady=5)

    def check_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        try:
            conn = psycopg2.connect(DB_URI, connect_timeout=3)
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM shop_users WHERE username=%s AND password=%s", (username, password))
            user = cursor.fetchone()
            
            if user:
                role = user[0]
                self.withdraw()
                main_app = MainAppWindow(username, role)
                main_app.mainloop()
            else:
                self.status_label.configure(text="Invalid Username or Password!")
        except Exception as e:
            messagebox.showerror("Database Error", f"PostgreSQL ஆன்ல இருக்கான்னு பாருங்க:\n{e}")
        finally:
            if 'conn' in locals() and conn:
                cursor.close()
                conn.close()

if __name__ == "__main__":
    init_database()
    login_screen = LoginWindow()
    login_screen.mainloop()