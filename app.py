import streamlit as st
import pandas as pd
import yfinance as yf
from openai import OpenAI
import json
import re

# -------- API CONFIG --------
client = OpenAI(
    api_key="rc_c56699c2ea6c1867dbf28a139358ef1d056ef47b0cbcea383c7b8ae7aef8650e",
    base_url="https://api.featherless.ai/v1"
)

# -------- PAGE CONFIG --------
st.set_page_config(page_title="AI Finance Autopilot", layout="wide")

# -------- UI STYLE --------
st.markdown("""
<style>
.stMetric {
    border-radius: 10px;
    background-color: #4CAF50;
    color: white;
}
.stButton>button {
    border-radius: 10px;
    background-color: #4CAF50;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# -------- LOGIN --------
USERNAME = "admin"
PASSWORD = "1234"

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 Login")

    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")

    if st.button("Login"):
        if user == USERNAME and pwd == PASSWORD:
            st.session_state.logged_in = True
            st.success("Login successful")
        else:
            st.error("Invalid credentials")

    st.stop()

# -------- LOGOUT --------
if st.sidebar.button("Logout"):
    st.session_state.logged_in = False

# -------- STORAGE --------
if "transactions" not in st.session_state:
    st.session_state.transactions = []

if "analysis" not in st.session_state:
    st.session_state.analysis = ""

st.title("💰 AI Finance Autopilot")

# -------- AI PARSER --------
def ai_parse(message):
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{
                "role": "user",
                "content": f"""
Extract:
amount (number)
type (Income or Expense)
category (Food, Transport, Bills, Fun, Other)

Message: {message}

Return ONLY JSON.
"""
            }]
        )

        text = response.choices[0].message.content.strip()
        text = text.replace("```json", "").replace("```", "")

        data = json.loads(text)
        return data["amount"], data["type"], data["category"]

    except:
        amount = int(re.findall(r"\d+", message)[0]) if re.findall(r"\d+", message) else 0
        t_type = "Income" if "credited" in message.lower() else "Expense"

        msg = message.lower()

        if "food" in msg:
            category = "Food"
        elif "uber" in msg or "bus" in msg:
            category = "Transport"
        elif "bill" in msg:
            category = "Bills"
        elif "movie" in msg or "party" in msg:
            category = "Fun"
        else:
            category = "Other"

        return amount, t_type, category

# -------- INPUT --------
st.sidebar.header("📩 SMS / UPI Input")
msg = st.sidebar.text_area("Paste transaction message")

if st.sidebar.button("Parse & Add"):
    if msg.strip():
        amount, t_type, category = ai_parse(msg)

        st.session_state.transactions.append({
            "name": msg,
            "amount": amount,
            "type": t_type,
            "category": category
        })

        # -------- ADVANCED ANALYSIS --------
        if "salary" in msg.lower():
            df = pd.DataFrame(st.session_state.transactions)

            income = df[df["type"] == "Income"]["amount"].sum()
            expenses = df[df["type"] == "Expense"]["amount"].sum()
            savings = income - expenses

            percent = (savings / income * 100) if income > 0 else 0

            category_expense = df[df["type"] == "Expense"].groupby("category")["amount"].sum()

            food = category_expense.get("Food", 0)
            bills = category_expense.get("Bills", 0)
            transport = category_expense.get("Transport", 0)
            fun = category_expense.get("Fun", 0)

            ideal_needs = income * 0.5
            ideal_wants = income * 0.3
            ideal_savings = income * 0.2

            needs = food + bills + transport
            wants = fun

            analysis = f"""
📊 Smart Financial Analysis

💰 Income: ₹{income}
💸 Expenses: ₹{expenses}
💵 Current Savings: ₹{savings} ({percent:.2f}%)

📂 Spending Breakdown:
• Needs: ₹{needs} / Ideal ₹{int(ideal_needs)}
• Wants: ₹{wants} / Ideal ₹{int(ideal_wants)}
• Target Savings: ₹{int(ideal_savings)}

💡 AI Recommendations:
"""

            if needs > ideal_needs:
                analysis += f"\n• Reduce essential expenses by ₹{int(needs - ideal_needs)}"

            if wants > ideal_wants:
                analysis += f"\n• Cut entertainment by ₹{int(wants - ideal_wants)}"

            if savings < ideal_savings:
                analysis += f"\n• Increase savings by ₹{int(ideal_savings - savings)}"
            else:
                analysis += f"\n• You are saving extra ₹{int(savings - ideal_savings)} — consider investing more"

            st.session_state.analysis = analysis

# -------- MANUAL ENTRY --------
st.sidebar.header("➕ Manual Entry")

name = st.sidebar.text_input("Name")
amount = st.sidebar.number_input("Amount", value=0)
type_ = st.sidebar.selectbox("Type", ["Income", "Expense"])
category = st.sidebar.selectbox("Category", ["Food", "Transport", "Bills", "Fun", "Other"])

if st.sidebar.button("Add Manually"):
    st.session_state.transactions.append({
        "name": name,
        "amount": amount,
        "type": type_,
        "category": category
    })

# -------- DATA --------
df = pd.DataFrame(st.session_state.transactions)

income = df[df["type"] == "Income"]["amount"].sum() if not df.empty else 0
expenses = df[df["type"] == "Expense"]["amount"].sum() if not df.empty else 0
savings = income - expenses

savings_ratio = savings / income if income > 0 else 0
expense_ratio = expenses / income if income > 0 else 0

# -------- DASHBOARD --------
col1, col2, col3 = st.columns(3)
col1.metric("💰 Income", f"₹{income}")
col2.metric("💸 Expenses", f"₹{expenses}")
col3.metric("💵 Savings", f"₹{savings}")

# -------- EXPENSE CATEGORY TREND --------
st.subheader("📊 Expense Categories Trend")

if not df.empty:
    expense_df = df[df["type"] == "Expense"]

    if not expense_df.empty:
        cat = expense_df.groupby("category")["amount"].sum().reset_index()
        cat = cat.sort_values(by="amount", ascending=False)
        st.bar_chart(cat.set_index("category"))
    else:
        st.info("No expense data available yet")

# -------- SAVINGS TREND --------
st.subheader("📈 Savings Trend")

if not df.empty and len(df) > 1:
    running_balance = []
    total = 0

    for _, row in df.iterrows():
        if row["type"] == "Income":
            total += row["amount"]
        else:
            total -= row["amount"]
        running_balance.append(total)

    trend_df = pd.DataFrame({
        "Transaction": range(1, len(running_balance) + 1),
        "Savings": running_balance
    })

    st.line_chart(trend_df.set_index("Transaction"))
else:
    st.info("Add more transactions to view savings trend")

# -------- INSIGHTS --------
st.subheader("🧠 Smart Insights")

if not df.empty:
    if expense_ratio > 0.8:
        st.error("⚠️ Overspending detected")

    elif savings_ratio > 0.3:
        st.success("✅ Excellent savings — increase investments")

    elif savings_ratio > 0.2:
        st.success("👍 Good savings — maintain and invest gradually")

    elif savings_ratio > 0.1:
        st.warning("⚡ Moderate savings — optimize expenses")

    else:
        st.error("❌ Low savings — focus on saving first")

# -------- INVESTMENT (FINAL AI ADVISOR) --------
st.subheader("📈 Investment Decision (AI Advisor)")

if st.button("Run Investment AI"):

    try:
        stock = yf.Ticker("AAPL")
        data = stock.history(period="5d")

        if data is None or data.empty:
            st.error("⚠️ Stock data not available. Try again later.")
        else:
            trend = "UP" if data["Close"].iloc[-1] > data["Close"].iloc[0] else "DOWN"

            st.write("### 📊 Financial Profile")
            st.write(f"Savings Ratio: {savings_ratio:.2f}")
            st.write(f"Expense Ratio: {expense_ratio:.2f}")
            st.write(f"Market Trend (AAPL): {trend}")

            # -------- Dynamic Allocation --------
            if savings_ratio > 0.35:
                allocation = 0.6
            elif savings_ratio > 0.25:
                allocation = 0.5
            elif savings_ratio > 0.15:
                allocation = 0.3
            else:
                allocation = 0.1

            invest_amount = savings * allocation

            st.write("### 🎯 Dynamic Investment Strategy")

            if savings_ratio > 0.3:
                st.success("High savings → Increase investment allocation")
            elif savings_ratio > 0.15:
                st.info("Balanced approach → Moderate investment")
            else:
                st.warning("Low savings → Be conservative")

            st.success(f"💰 Recommended Investment: ₹{int(invest_amount)}")

            # -------- Investment Suggestions --------
            st.write("### 📌 Suggested Investment Options")

            if savings_ratio >= 0.3:
                st.write("""
- Large Cap Stocks  
- Index Funds (Nifty 50 / S&P 500)  
- Mutual Funds (SIP)  
- ETFs  
""")

            elif savings_ratio >= 0.1:
                st.write("""
- Balanced Mutual Funds  
- Conservative Equity Funds  
- Small SIP investments  
""")

            else:
                st.write("""
- Savings Account  
- Fixed Deposits (FD)  
- Emergency Fund  
""")

    except Exception as e:
        st.error(f"⚠️ Error: {str(e)}")

# -------- ANALYSIS --------
st.subheader("🤖 Monthly AI Analysis")

if st.session_state.analysis:
    st.info(st.session_state.analysis)
else:
    st.write("Add salary to generate analysis")

# -------- TABLE --------
st.subheader("📜 Transactions")

if not df.empty:
    st.dataframe(df)
else:
    st.write("No data yet")