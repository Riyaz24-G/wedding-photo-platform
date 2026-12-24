
import streamlit as st
import hmac
from datetime import date
from supabase import create_client

st.set_page_config(
    page_title="Wedding Photo Platform",
    page_icon="📸",
    layout="wide"
)

# Connect to Supabase
@st.cache_resource
def get_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_SECRET_KEY"]
    )

st.title("📸 Wedding Photo Platform")

# Admin login
if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

if not st.session_state.admin_logged_in:
    st.header("Photographer Admin Login")

    password = st.text_input(
        "Enter Admin Password",
        type="password"
    )

    if st.button("Login"):
        if hmac.compare_digest(
            password,
            st.secrets["ADMIN_PASSWORD"]
        ):
            st.session_state.admin_logged_in = True
            st.rerun()
        else:
            st.error("Incorrect password.")

    st.stop()

# Admin dashboard
st.success("Admin login successful!")

if st.button("Logout"):
    st.session_state.admin_logged_in = False
    st.rerun()

try:
    supabase = get_supabase()

    st.header("Create Wedding Event")

    event_name = st.text_input("Wedding Name")
    event_date = st.date_input(
        "Wedding Date",
        value=date.today()
    )

    if st.button("Create Wedding Event"):
        if event_name.strip():
            supabase.table("weddings").insert({
                "event_name": event_name.strip(),
                "event_date": str(event_date)
            }).execute()

            st.success("Wedding event saved to cloud!")
            st.rerun()
        else:
            st.warning("Please enter a wedding name.")

    st.divider()

    st.header("Your Wedding Events")

    response = (
        supabase.table("weddings")
        .select("*")
        .order("id", desc=True)
        .execute()
    )

    events = response.data or []

    if events:
        for event in events:
            st.subheader(event["event_name"])
            st.write("Wedding Date:", event["event_date"])
            st.caption(f"Event ID: {event['id']}")
            st.divider()
    else:
        st.info("No wedding events created yet.")

except Exception as error:
    st.error("Unable to connect to Supabase.")
    st.code(str(error))
