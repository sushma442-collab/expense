
import streamlit as st
import requests
import pandas as pd
from datetime import date

# Page configuration
st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💰",
    layout="wide"
)

API_URL = " https://render.com/docs/troubleshooting-deploys"

CATEGORIES = [
    "Food",
    "Travel",
    "Shopping",
    "Bills",
    "Education",
    "Healthcare",
    "Entertainment",
    "Other"
]


# API helper
def api_request(method, endpoint, **kwargs):
    try:
        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            timeout=10,
            **kwargs
        )

        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", "Request failed")
            except ValueError:
                detail = "Request failed"

            st.error(detail)
            return None

        return response.json()

    except requests.exceptions.RequestException:
        st.error("Backend connection failed. Please check FastAPI.")
        return None


# Sidebar
st.sidebar.title("💰 Expense Tracker")

menu = st.sidebar.selectbox(
    "Select Operation",
    [
        "Dashboard",
        "Add Expense",
        "View Expenses",
        "Search Expense",
        "Update Expense",
        "Delete Expense"
    ]
)


# 1. Dashboard
if menu == "Dashboard":

    st.title("💰 Expense Tracker Dashboard")
    st.subheader("Welcome to Expense Management System")

    if st.button("Refresh Dashboard"):

        summary = api_request("GET", "/summary")
        expenses = api_request("GET", "/expenses")

        if summary is not None and expenses is not None:

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Expenses",
                f"₹ {summary['total_expenses']:,.2f}"
            )

            col2.metric(
                "Monthly Expenses",
                f"₹ {summary['monthly_expenses']:,.2f}"
            )

            col3.metric(
                "Total Transactions",
                summary["total_transactions"]
            )

            st.success("Backend Connected Successfully")

            st.subheader("Category-wise Expenses")

            if summary["category_summary"]:

                df = pd.DataFrame(
                    summary["category_summary"]
                )

                st.bar_chart(
                    df.set_index("category")["total"]
                )

            else:
                st.info("No expenses available")

            st.subheader("Recent Transactions")

            if expenses:
                df = pd.DataFrame(expenses)
                st.dataframe(
                    df.head(10),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No transactions found")


# 2. Add Expense
elif menu == "Add Expense":

    st.title("➕ Add New Expense")

    with st.form("add_expense_form"):

        title = st.text_input("Expense Title")

        amount = st.number_input(
            "Expense Amount (₹)",
            min_value=0.01,
            step=100.0
        )

        category = st.selectbox(
            "Select Category",
            CATEGORIES
        )

        expense_date = st.date_input(
            "Expense Date",
            value=date.today()
        )

        description = st.text_area(
            "Description"
        )

        submit = st.form_submit_button("Add Expense")

        if submit:

            if not title.strip():
                st.warning("Please enter expense title")

            else:

                data = {
                    "title": title.strip(),
                    "amount": amount,
                    "category": category,
                    "expense_date": expense_date.isoformat(),
                    "description": description
                }

                result = api_request(
                    "POST",
                    "/expenses",
                    json=data
                )

                if result:
                    st.success(result["message"])
                    st.write("Expense ID:", result["expense_id"])


# 3. View Expenses
elif menu == "View Expenses":

    st.title("📋 All Expenses")

    if st.button("Load Expenses"):

        expenses = api_request("GET", "/expenses")

        if expenses is not None:

            if expenses:

                df = pd.DataFrame(expenses)

                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True
                )

                st.metric(
                    "Total Amount",
                    f"₹ {df['amount'].sum():,.2f}"
                )

            else:
                st.info("No expenses found")


# 4. Search Expense
elif menu == "Search Expense":

    st.title("🔍 Search Expense")

    expense_id = st.number_input(
        "Enter Expense ID",
        min_value=1,
        step=1
    )

    if st.button("Search Expense"):

        result = api_request(
            "GET",
            f"/expenses/{int(expense_id)}"
        )

        if result is not None:

            st.success("Expense Found!")

            st.write("Title:", result["title"])
            st.write("Amount:", f"₹ {result['amount']:,.2f}")
            st.write("Category:", result["category"])
            st.write("Date:", result["expense_date"])
            st.write("Description:", result["description"])


# 5. Update Expense
elif menu == "Update Expense":

    st.title("✏️ Update Expense")

    expense_id = st.number_input(
        "Enter Expense ID",
        min_value=1,
        step=1
    )

    if st.button("Load Expense Details"):

        result = api_request(
            "GET",
            f"/expenses/{int(expense_id)}"
        )

        if result is not None:
            st.session_state["edit_expense"] = result
            st.session_state["edit_id"] = int(expense_id)

    if st.session_state.get("edit_id") == int(expense_id) and "edit_expense" in st.session_state:

        old = st.session_state["edit_expense"]

        with st.form("update_expense_form"):

            title = st.text_input(
                "Updated Title",
                value=old["title"]
            )

            amount = st.number_input(
                "Updated Amount",
                min_value=0.01,
                value=max(float(old["amount"]), 0.01)
            )

            category = st.selectbox(
                "Updated Category",
                CATEGORIES,
                index=CATEGORIES.index(old["category"])
                if old["category"] in CATEGORIES else 0
            )

            expense_date = st.date_input(
                "Updated Date",
                value=date.fromisoformat(old["expense_date"])
            )

            description = st.text_area(
                "Updated Description",
                value=old["description"] or ""
            )

            submit = st.form_submit_button("Update Expense")

            if submit:

                if not title.strip():
                    st.warning("Please enter expense title")
                else:

                    data = {
                        "title": title.strip(),
                        "amount": amount,
                        "category": category,
                        "expense_date": expense_date.isoformat(),
                        "description": description
                    }

                    result = api_request(
                        "PUT",
                        f"/expenses/{int(expense_id)}",
                        json=data
                    )

                    if result:
                        st.success(result["message"])
                        del st.session_state["edit_expense"]
                        del st.session_state["edit_id"]


# 6. Delete Expense
elif menu == "Delete Expense":

    st.title("🗑️ Delete Expense")

    expense_id = st.number_input(
        "Enter Expense ID",
        min_value=1,
        step=1
    )

    confirm = st.checkbox(
        "I confirm that I want to delete this expense"
    )

    if st.button("Delete Expense"):

        if confirm:

            result = api_request(
                "DELETE",
                f"/expenses/{int(expense_id)}"
            )

            if result:
                st.success(result["message"])

        else:
            st.warning("Please confirm deletion")
