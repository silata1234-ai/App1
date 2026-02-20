import streamlit as st
import pandas as pd
import altair as alt
import sqlite3
from datetime import datetime
from openai import OpenAI
import os

# ----------------- OpenAI key (local fallback) -----------------
try:
    openai_key = st.secrets["OPENAI_API_KEY"]
except KeyError:
    openai_key = os.getenv("OPENAI_API_KEY", None)

if openai_key is None:
    st.error("⚠️ OpenAI API key not found. Set it in secrets.toml or as an environment variable.")
    st.stop()

client = OpenAI(api_key=openai_key)

# ----------------- Dark mode toggle -----------------
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

def toggle_dark_mode():
    st.session_state.dark_mode = not st.session_state.dark_mode

st.checkbox("Dark Mode", value=st.session_state.dark_mode, key="dark_mode_checkbox", on_change=toggle_dark_mode)

bg_color = "#1e1e1e" if st.session_state.dark_mode else "#ffffff"
text_color = "#ffffff" if st.session_state.dark_mode else "#000000"
st.markdown(f"<div style='background-color:{bg_color};color:{text_color};padding:10px;border-radius:5px;'>", unsafe_allow_html=True)

# ----------------- SQLite setup -----------------
conn = sqlite3.connect("finance.db")
c = conn.cursor()

# Create tables if not exist
c.execute("""CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY,
                name TEXT,
                amount REAL,
                category TEXT,
                due_date TEXT
            )""")
c.execute("""CREATE TABLE IF NOT EXISTS savings (
                id INTEGER PRIMARY KEY,
                name TEXT,
                amount REAL,
                date TEXT
            )""")
c.execute("""CREATE TABLE IF NOT EXISTS temptations (
                id INTEGER PRIMARY KEY,
                name TEXT,
                amount REAL,
                category TEXT,
                date TEXT
            )""")
conn.commit()

# ----------------- Tabs -----------------
tab1, tab2, tab3, tab4 = st.tabs(["💳 Payments", "💵 Savings", "🍬 Temptations", "🧠 AI Advice"])

# ----------------- Payments -----------------
with tab1:
    st.header("Payments")
    name = st.text_input("Payment Name", key="pay_name")
    amount = st.number_input("Amount ($)", min_value=0.0, step=0.5, key="pay_amount")
    category = st.selectbox("Category", ["Subscription", "Utility", "Loan", "Other"], key="pay_cat")
    due = st.text_input("Due Date", key="pay_due")

    if st.button("Add Payment"):
        c.execute("INSERT INTO payments (name, amount, category, due_date) VALUES (?, ?, ?, ?)",
                  (name, amount, category, due))
        conn.commit()
        st.success("Payment added!")

    df = pd.read_sql("SELECT * FROM payments", conn)
    st.dataframe(df)

    if not df.empty:
        chart = alt.Chart(df).mark_bar().encode(
            x='category',
            y='amount',
            color=alt.Color('amount', scale=alt.Scale(scheme='redyellowgreen')),
            tooltip=['name', 'amount', 'category', 'due_date']
        ).properties(width=700, height=300)
        st.altair_chart(chart)

# ----------------- Savings -----------------
with tab2:
    st.header("Savings")
    save_name = st.text_input("Saving Name", key="save_name")
    save_amount = st.number_input("Amount ($)", min_value=0.0, step=0.5, key="save_amount")
    save_date = st.date_input("Date", key="save_date")

    if st.button("Add Saving"):
        c.execute("INSERT INTO savings (name, amount, date) VALUES (?, ?, ?)",
                  (save_name, save_amount, save_date.strftime("%Y-%m-%d")))
        conn.commit()
        st.success("Saved!")

    df_s = pd.read_sql("SELECT * FROM savings", conn)
    st.dataframe(df_s)

    if not df_s.empty:
        chart_s = alt.Chart(df_s).mark_bar(color='green').encode(
            x='date:T',
            y='amount:Q',
            tooltip=['name', 'amount', 'date']
        ).properties(width=700, height=300)
        st.altair_chart(chart_s)

# ----------------- Temptations -----------------
with tab3:
    st.header("Temptations")
    temp_name = st.text_input("Temptation Name", key="temp_name")
    temp_amount = st.number_input("Amount ($)", min_value=0.0, step=0.5, key="temp_amount")
    temp_cat = st.selectbox("Category", ["Food","Entertainment","Shopping","Other"], key="temp_cat")

    if st.button("Add Temptation"):
        c.execute("INSERT INTO temptations (name, amount, category, date) VALUES (?, ?, ?, ?)",
                  (temp_name, temp_amount, temp_cat, datetime.today().strftime("%Y-%m-%d")))
        conn.commit()
        st.success("Added!")

    df_t = pd.read_sql("SELECT * FROM temptations", conn)
    st.dataframe(df_t)

    if not df_t.empty:
        chart_t = alt.Chart(df_t).mark_bar(color='orange').encode(
            x='date:T',
            y='amount:Q',
            color='category:N',
            tooltip=['name','amount','category','date']
        ).properties(width=700, height=300)
        st.altair_chart(chart_t)

# ----------------- AI Advice -----------------
with tab4:
    st.header("AI Financial Advice")
    if st.button("Get Advice"):
        prompt = "Analyze my recent payments, savings, and temptations and give a short financial advice."
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        advice = response.choices[0].message.content
        st.info(advice)

st.markdown("</div>", unsafe_allow_html=True)
