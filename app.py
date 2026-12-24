
import streamlit as st
import sqlite3
import os
from datetime import date

st.set_page_config(
    page_title="Wedding Photo Platform",
    page_icon="📸",
    layout="wide"
)

UPLOAD_FOLDER = "wedding_uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def connect_db():
    return sqlite3.connect("wedding_photos.db")


def create_table():
    conn = connect_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS weddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name TEXT NOT NULL,
            event_date TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_event(name, event_date):
    conn = connect_db()
    conn.execute(
        "INSERT INTO weddings (event_name, event_date) VALUES (?, ?)",
        (name, str(event_date))
    )
    conn.commit()
    conn.close()


def get_events():
    conn = connect_db()
    events = conn.execute(
        "SELECT * FROM weddings ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return events


create_table()

st.title("📸 Wedding Photo Delivery Platform")
st.write("Manage your wedding events and photos.")

st.divider()

# CREATE EVENT
st.header("Create a Wedding Event")

event_name = st.text_input("Enter Wedding Name")
event_date = st.date_input("Wedding Date", value=date.today())

if st.button("Create Wedding Event"):
    if event_name.strip():
        save_event(event_name.strip(), event_date)
        st.success("Wedding event created successfully!")
        st.rerun()
    else:
        st.error("Please enter a wedding name.")

st.divider()

events = get_events()

# DISPLAY EVENTS
st.header("Your Wedding Events")

if events:
    for event in events:
        st.subheader(event[1])
        st.write("Wedding Date:", event[2])
        st.caption(f"Event ID: {event[0]}")
else:
    st.info("No wedding events created yet.")

st.divider()

# PHOTO UPLOAD
st.header("Upload Wedding Photos")

if events:
    event_options = {
        f"{event[1]} (ID: {event[0]})": event[0]
        for event in events
    }

    selected_event = st.selectbox(
        "Select Wedding Event",
        list(event_options.keys()),
        key="upload_event"
    )

    uploaded_files = st.file_uploader(
        "Choose wedding photos",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True
    )

    if st.button("Upload Photos"):
        if uploaded_files:
            event_id = event_options[selected_event]
            event_folder = os.path.join(UPLOAD_FOLDER, str(event_id))
            os.makedirs(event_folder, exist_ok=True)

            saved_count = 0

            for uploaded_file in uploaded_files:
                file_path = os.path.join(
                    event_folder, uploaded_file.name
                )

                with open(file_path, "wb") as file:
                    file.write(uploaded_file.getbuffer())

                saved_count += 1

            st.success(f"{saved_count} photos uploaded successfully!")
            st.rerun()
        else:
            st.warning("Please select at least one photo.")

st.divider()

# PHOTO GALLERY
st.header("Wedding Photo Gallery")

if events:
    gallery_event = st.selectbox(
        "Choose Wedding Event to View Photos",
        list(event_options.keys()),
        key="gallery_event"
    )

    gallery_event_id = event_options[gallery_event]

    gallery_folder = os.path.join(
        UPLOAD_FOLDER, str(gallery_event_id)
    )

    if os.path.exists(gallery_folder):
        photos = [
            f for f in os.listdir(gallery_folder)
            if f.lower().endswith((".jpg", ".jpeg", ".png"))
            and os.path.isfile(os.path.join(gallery_folder, f))
        ]

        if photos:
            st.write(f"Total photos: {len(photos)}")

            columns = st.columns(3)

            for index, photo in enumerate(photos):
                photo_path = os.path.join(gallery_folder, photo)

                with columns[index % 3]:
                    st.image(
                        photo_path,
                        caption=photo,
                        use_container_width=True
                    )
        else:
            st.info("No photos uploaded for this wedding yet.")
    else:
        st.info("No photos uploaded for this wedding yet.")
