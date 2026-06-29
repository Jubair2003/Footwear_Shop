import streamlit as st
import psycopg2
import pandas as pd
import plotly.express as px
from datetime import datetime

# 1. WEB PAGE SETTINGS
st.set_page_config(page_title="Footwear Cloud ERP Pro", layout="wide", page_icon="👟")

# Supabase Database URI
DB_URI = "postgresql://postgres:Footwearshop2026@db.idnqabtleeogeazbcmtw.supabase.co:5432/postgres"

# DATABASE CONNECTION FUNCTIONS
def execute_query(query, params=()):
    try:
        conn = psycopg2.connect(DB_URI)
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"❌ Error Executing Operation: {e}")
        return False

def get_data(query, params=()):
    try:
        conn = psycopg2.connect(DB_URI)
        df = pd.read_sql(query, conn, params=params)
        conn.close()
        return df
    except Exception as e:
        st.error(f"❌ Database Connection Error: {e}")
        return pd.DataFrame()

# Session State for Cart (பில்லிங் கார்ட் மெமரி எர்ரர் வராமல் தடுக்க)
if 'web_cart' not in st.session_state:
    st.session_state.web_cart = []

st.title("👟 FOOTWEAR ERP CLOUD SYSTEM")
st.markdown("கடையின் அனைத்து வேலைகளையும் ஆன்லைனில் இருந்தே நிர்வகிக்கவும்.")

# --- NAVIGATION MENU ---
menu = ["📊 Dashboard", "🧾 Sales Billing", "📦 Stock Management", "💸 Expense Tracker"]
choice = st.sidebar.selectbox("MENU NAVIGATION", menu)

st.sidebar.markdown("---")
if st.sidebar.button("🔄 Clear Cache & Sync Live Data", use_container_width=True):
    st.cache_data.clear()
    st.success("டேட்டா புதுப்பிக்கப்பட்டது!")
    st.rerun()

# ==========================================
# 1️⃣ DASHBOARD TAB
# ==========================================
if choice == "📊 Dashboard":
    st.subheader("📌 கடையின் தற்போதைய நிலை (Analytics)")
    
    # Metrics Calculation
    df_sales = get_data("SELECT SUM(total_amount) as total FROM orders WHERE DATE(sale_date) = CURRENT_DATE")
    val_sales = df_sales['total'].iloc[0] if not df_sales.empty else 0.0

    df_exp = get_data("SELECT SUM(amount) as total FROM expenses WHERE EXTRACT(MONTH FROM expense_date) = EXTRACT(MONTH FROM CURRENT_DATE)")
    val_exp = df_exp['total'].iloc[0] if not df_exp.empty else 0.0

    query_profit = """
        SELECT SUM(o.total_amount) as revenue, SUM(o.quantity * i.purchase_price) as total_cost
        FROM orders o JOIN items i ON o.item_id = i.id
        WHERE EXTRACT(MONTH FROM o.sale_date) = EXTRACT(MONTH FROM CURRENT_DATE)
    """
    df_profit = get_data(query_profit)
    rev = df_profit['revenue'].iloc[0] or 0.0 if not df_profit.empty else 0.0
    cost = df_profit['total_cost'].iloc[0] or 0.0 if not df_profit.empty else 0.0
    net_profit = (rev - cost) - (val_exp or 0.0)

    df_stock = get_data("SELECT SUM(stock) as total FROM items")
    val_stock = df_stock['total'].iloc[0] if not df_stock.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 TODAY'S SALES", f"Rs. {val_sales or 0.0:,.2f}")
    col2.metric("📉 MONTHLY EXPENSES", f"Rs. {val_exp or 0.0:,.2f}")
    col3.metric("🟩 NET PROFIT (MONTH)", f"Rs. {net_profit:,.2f}")
    col4.metric("📦 AVAILABLE STOCK", f"{int(val_stock or 0)} Items")
    
    st.markdown("---")
    
    col_l, col_r = st.columns([1, 2])
    with col_l:
        st.subheader("⚠️ Low Stock Alerts")
        df_low = get_data('SELECT name as "Item", stock as "Qty" FROM items WHERE stock <= low_stock_threshold')
        if not df_low.empty:
            st.warning(f"{len(df_low)} பொருட்கள் தீரப் போகிறது!")
            st.dataframe(df_low, use_container_width=True, hide_index=True)
        else:
            st.success("அனைத்து ஸ்டாக்குகளும் போதும்! 👍")
            
    with col_r:
        st.subheader("📈 Sales & Stock Analytics")
        df_cat = get_data("SELECT category, SUM(stock) as total_stock FROM items GROUP BY category")
        if not df_cat.empty:
            fig = px.pie(df_cat, values='total_stock', names='category', hole=0.3, title="Category Split")
            st.plotly_chart(fig, use_container_width=True)

# ==========================================
# 2️⃣ SALES BILLING TAB
# ==========================================
elif choice == "🧾 Sales Billing":
    st.subheader("🧾 ஆன்லைன் பில்லிங் கவுண்டர் (Sales Counter)")
    
    col_input, col_bill = st.columns([1, 1.5])
    
    with col_input:
        st.markdown("#### 🔍 பொருளை சேர்க்கவும்")
        cust_phone = st.text_input("Customer Phone (Optional)", placeholder="Enter phone number")
        search_item = st.text_input("Barcode SKU or Item ID", placeholder="Scan or type ID and press Enter")
        sale_qty = st.number_input("Quantity", min_value=1, value=1, step=1)
        
        if st.button("🛒 Add to Bill (கார்ட்டில் சேர்க்கவும்)", use_container_width=True):
            if search_item:
                query_find = "SELECT id, name, selling_price, stock FROM items WHERE id = %s OR barcode_sku = %s"
                param_id = int(search_item) if search_item.isdigit() else -1
                df_found = get_data(query_find, (param_id, search_item))
                
                if not df_found.empty:
                    pid = df_found.iloc[0]['id']
                    p_name = df_found.iloc[0]['name']
                    price = df_found.iloc[0]['selling_price']
                    stock = df_found.iloc[0]['stock']
                    
                    if stock < sale_qty:
                        st.error(f"❌ போதிய ஸ்டாக் இல்லை! இருப்பிலுள்ள அளவு: {stock}")
                    else:
                        for item in st.session_state.web_cart:
                            if item['id'] == pid:
                                item['qty'] += sale_qty
                                item['total'] = item['qty'] * item['price']
                                break
                        else:
                            st.session_state.web_cart.append({'id': pid, 'name': p_name, 'price': price, 'qty': sale_qty, 'total': price * sale_qty})
                        st.success(f"➕ Added {p_name} to bill!")
                        st.rerun()
                else:
                    st.error("❌ பொருள் கண்டறியப்படவில்லை!")
                    
        if st.button("🗑️ Clear Bill (பில்லை அழிக்க)", type="secondary", use_container_width=True):
            st.session_state.web_cart = []
            st.success("Bill cleared!")
            st.rerun()

    with col_bill:
        st.markdown("#### 🧾 நடப்பு பில் விபரம் (Current Invoice)")
        if st.session_state.web_cart:
            df_cart = pd.DataFrame(st.session_state.web_cart)
            st.dataframe(df_cart[['name', 'qty', 'price', 'total']], use_container_width=True, hide_index=True)
            
            total_bill_amount = df_cart['total'].sum()
            st.markdown(f"### 💰 Total Amount: **Rs. {total_bill_amount:,.2f}**")
            
            if st.button("🧾 Complete & Print Bill (ஆர்டரை முடிக்கவும்)", type="primary", use_container_width=True):
                if cust_phone:
                    df_c = get_data("SELECT id, visit_count, total_spent FROM customers WHERE phone = %s", (cust_phone,))
                    if not df_c.empty:
                        c_id = df_c.iloc[0]['id']
                        v_count = df_c.iloc[0]['visit_count']
                        t_spent = df_c.iloc[0]['total_spent']
                        execute_query("UPDATE customers SET visit_count = %s, total_spent = %s WHERE id = %s", (int(v_count)+1, float(t_spent)+total_bill_amount, int(c_id)))
                    else:
                        execute_query("INSERT INTO customers (name, phone, visit_count, total_spent) VALUES (%s, %s, %s, %s)", ("Walk-in Customer", cust_phone, 1, total_bill_amount))
                
                for item in st.session_state.web_cart:
                    execute_query("INSERT INTO orders (item_id, quantity, total_amount) VALUES (%s, %s, %s)", (int(item['id']), int(item['qty']), float(item['total'])))
                    execute_query("UPDATE items SET stock = stock - %s WHERE id = %s", (int(item['qty']), int(item['id'])))
                
                st.session_state.web_cart = []
                st.balloons()
                st.success("🎉 Bill Completed Successfully and Sync to Database!")
                st.rerun()
        else:
            st.info("கார்ட் காலியாக உள்ளது. பொருட்களை ஆட் செய்யவும்.")
            
    st.markdown("---")
    st.markdown("#### 🧾 சமீபத்திய விற்பனை பதிவுகள் (Recent Sales History)")
    query_recent = """SELECT o.sale_date as "Date", i.name as "Item Name", o.quantity as "Qty", o.total_amount as "Total Amount" FROM orders o JOIN items i ON o.item_id = i.id ORDER BY o.sale_date DESC LIMIT 10"""
    df_all_orders = get_data(query_recent)
    st.dataframe(df_all_orders, use_container_width=True)

# ==========================================
# 3️⃣ STOCK MANAGEMENT TAB
# ==========================================
elif choice == "📦 Stock Management":
    st.subheader("📦 புதிய சரக்குகளை ஏற்றவும் (Add New Footwear Stock)")
    
    with st.form("stock_form", clear_on_submit=True):
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            b_sku = st.text_input("Barcode / SKU")
            p_name = st.text_input("Product Name *")
            brand = st.text_input("Brand")
            color = st.text_input("Color")
            size = st.number_input("Size (UK/IND) *", min_value=1, max_value=15, value=7)
        with col_s2:
            cat = st.selectbox("Category", ["Men", "Women", "Kids"])
            p_cost = st.number_input("Purchase Price (Cost) *", min_value=0.0, step=50.0)
            p_price = st.number_input("Selling Price *", min_value=0.0, step=50.0)
            qty = st.number_input("Opening Stock Qty *", min_value=1, step=5)
            limit = st.number_input("Low Stock Threshold Alert", min_value=1, value=5)
            
        submitted = st.form_submit_button("➕ Save Product to Cloud Database", use_container_width=True)
        if submitted:
            if p_name and p_cost and p_price and qty:
                try:
                    conn = psycopg2.connect(DB_URI)
                    cursor = conn.cursor()
                    query = "INSERT INTO items (barcode_sku, name, brand, size, color, category, purchase_price, selling_price, stock, low_stock_threshold) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;"
                    cursor.execute(query, (b_sku if b_sku else None, p_name, brand if brand else None, int(size), color if color else None, cat, float(p_cost), float(p_price), int(qty), int(limit)))
                    product_id = cursor.fetchone()[0]
                    cursor.execute("INSERT INTO stock_entries (item_id, quantity, purchase_price) VALUES (%s, %s, %s)", (product_id, int(qty), float(p_cost)))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    st.success(f"✔️ Product '{p_name}' successfully added to database!")
                except Exception as e:
                    st.error(f"Error: {e}")
            else:
                st.error("❌ தயவுசெய்து நட்சத்திர (*) குறியிட்ட கட்டாய விபரங்களை நிரப்பவும்!")

    st.markdown("---")
    st.markdown("#### 👟 தற்போதைய கடை இருப்பு (Current Inventory Registry)")
    df_items = get_data('SELECT id as "ID", barcode_sku as "Barcode", name as "Item Name", brand as "Brand", size as "Size", category as "Category", selling_price as "Price", stock as "Available Stock" FROM items ORDER BY id DESC')
    st.dataframe(df_items, use_container_width=True)

# ==========================================
# 4️⃣ EXPENSE TRACKER TAB
# ==========================================
elif choice == "💸 Expense Tracker":
    st.subheader("💸 கடையின் தினசரி செலவு கணக்கு (Shop Expenses Tracker)")
    
    col_e1, col_e2 = st.columns([1, 1.5])
    
    with col_e1:
        st.markdown("#### ➕ புதிய செலவை சேர்க்க")
        exp_cat = st.selectbox("Expense Category", ["Rent", "Electricity Bill", "Staff Salary", "Tea/Snacks", "Transport", "Marketing", "Others"])
        exp_amt = st.number_input("Amount (Rs.) *", min_value=0.0, step=10.0)
        exp_desc = st.text_input("Description / Notes", placeholder="e.g., June Month Rent")
        
        if st.button("💾 Save Expense Details", use_container_width=True):
            if exp_amt > 0:
                success = execute_query("INSERT INTO expenses (category, amount, description) VALUES (%s, %s, %s)", (exp_cat, float(exp_amt), exp_desc if exp_desc else None))
                if success:
                    st.success("✔️ Expense registered successfully!")
                    st.rerun()
            else:
                st.error("❌ Critical: செல்லுபடியாகும் தொகையை உள்ளிடவும்!")

    with col_e2:
        st.markdown("#### 📋 சமீபத்திய செலவு பதிவுகள் (Recent Expenses Log)")
        df_exp_log = get_data('SELECT expense_date::date as "Date", category as "Category", amount as "Amount (Rs.)", description as "Description" FROM expenses ORDER BY expense_date DESC')
        if not df_exp_log.empty:
            st.dataframe(df_exp_log, use_container_width=True, hide_index=True)
        else:
            st.info("செலவினப் பதிவுகள் எதுவும் இல்லை.")