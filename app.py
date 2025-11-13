import streamlit as st
from pymongo import MongoClient
import bcrypt
import pandas as pd
import numpy as np

# ---------------------------
#  MongoDB Connection
# ---------------------------
def get_db():
    client = MongoClient(st.secrets["mongo"]["uri"])
    return client[st.secrets["mongo"]["database"]]

db = get_db()
users_col = db["users"]
bookings_col = db["bookings"]

# ---------------------------
#  Ensure Admin Exists
# ---------------------------
def ensure_admin():
    """Ensures default admin 'shambhavi' exists."""
    admin = users_col.find_one({"username": "shambhavi", "role": "admin"})
    if not admin:
        hashed_pw = bcrypt.hashpw("shambhavi04".encode(), bcrypt.gensalt())
        users_col.insert_one({
            "user_id": "A001",
            "name": "Admin Shambhavi",
            "username": "shambhavi",
            "password": hashed_pw,
            "role": "admin"
        })
        print("✅ Admin created: shambhavi / shambhavi04")
ensure_admin()

# ---------------------------
#  Helper Database Functions
# ---------------------------
def add_user(user_id, name, username, password):
    if users_col.find_one({"username": username}):
        st.warning("⚠️ Username already exists!")
        return False
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    users_col.insert_one({
        "user_id": user_id,
        "name": name,
        "username": username,
        "password": hashed,
        "role": "user"
    })
    st.success(f"✅ User '{username}' created successfully!")
    return True

def validate_user(username, password, role):
    user = users_col.find_one({"username": username, "role": role})
    if user and bcrypt.checkpw(password.encode(), user["password"]):
        return user
    return None

def create_booking(username, destination, date, num_people):
    bookings_col.insert_one({
        "username": username,
        "destination": destination,
        "date": str(date),
        "num_people": num_people
    })
    st.success(f"🎉 Booking confirmed for {destination} on {date} for {num_people} traveler(s)!")

def get_user_bookings(username):
    data = list(bookings_col.find({"username": username}, {"_id": 0}))
    if not data:
        return pd.DataFrame()
    return pd.DataFrame(data)

# ---------------------------
#  UI Header
# ---------------------------
def show_header():
    st.markdown("""
        <h1 style='text-align:center; color:#2E86C1;'>🌍 Travel Booking Portal</h1>
        <p style='text-align:center; color:gray;'>Plan your dream trips with ease and comfort!</p>
        <hr>
    """, unsafe_allow_html=True)

# ---------------------------
#  Streamlit Main
# ---------------------------
st.set_page_config(page_title="Travel Booking App", page_icon="🌍", layout="wide")
show_header()

menu = ["Login", "About"]
choice = st.sidebar.selectbox("Menu", menu)

# ---------------------------
#  LOGIN PAGE
# ---------------------------
if choice == "Login":
    st.sidebar.header("🔐 Login")
    role = st.sidebar.radio("Login as:", ["Admin", "User"])
    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")
    login_btn = st.sidebar.button("Login")

    if login_btn:
        user = validate_user(username, password, role.lower())
        if user:
            st.session_state["user"] = user
            st.session_state["role"] = role
            st.rerun()
        else:
            st.error("❌ Invalid credentials. Please try again.")

# ---------------------------
#  AFTER LOGIN
# ---------------------------
if "user" in st.session_state:
    user = st.session_state["user"]
    role = st.session_state["role"]

    st.sidebar.success(f"✅ Logged in as {user['username']} ({role})")
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    # ----------------- ADMIN PAGE -----------------
    if role == "Admin":
        st.subheader("👩‍💼 Admin Dashboard")

        with st.expander("➕ Create New User"):
            with st.form("create_user_form"):
                user_id = st.text_input("User ID")
                name = st.text_input("Name")
                new_username = st.text_input("Username")
                new_password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Create User")
                if submit and all([user_id, name, new_username, new_password]):
                    add_user(user_id, name, new_username, new_password)

        st.write("---")
        st.subheader("📋 Registered Users")

        users = list(users_col.find({}, {"_id": 0, "user_id": 1, "name": 1, "username": 1, "role": 1}))
        df_users = pd.DataFrame(users)
        if not df_users.empty:
            df_users["Name Length"] = df_users["name"].apply(len)
            st.dataframe(df_users.style.highlight_max(axis=0, color="#AED6F1"))
        else:
            st.info("No users found.")

    # ----------------- USER PAGE -----------------
    else:
        st.subheader(f"Welcome, {user['name']} 🌴")
        st.write("Fill the form below to book your next trip:")

        with st.form("booking_form"):
            destination = st.selectbox("Destination", ["Paris", "New York", "Bali", "Tokyo", "London", "Sydney"])
            date = st.date_input("Travel Date")
            num_people = st.number_input("Number of Travelers", min_value=1, max_value=10)
            submit = st.form_submit_button("Book Now")

            if submit:
                create_booking(user["username"], destination, date, num_people)

        st.write("---")
        st.subheader("🧾 Your Booking History")

        bookings_df = get_user_bookings(user["username"])
        if bookings_df.empty:
            st.info("You have no bookings yet.")
        else:
            avg_people = np.mean(bookings_df["num_people"])
            st.write(f"**Average Travelers per Booking:** {avg_people:.2f}")
            st.dataframe(bookings_df)

# ---------------------------
#  ABOUT PAGE
# ---------------------------
elif choice == "About":
    st.title("🌎 About Travel Booking App")
    st.markdown("""
    Welcome to the **Travel Booking App** — a simple and elegant platform built with **Streamlit**, **MongoDB**, **NumPy**, and **Pandas**.

    **Features:**
    - 👩‍💼 Admin: Create and manage users  
    - 🧳 User: Book trips and view history  
    - ☁️ MongoDB for secure data storage  
    - 📊 NumPy & Pandas for analytics  
    """)
