
import streamlit as st
import hmac
import uuid
import os
from datetime import date
from supabase import create_client

st.set_page_config(
    page_title="Wedding Photo Platform",
    page_icon="📸",
    layout="wide"
)

BUCKET = "wedding-photos"


@st.cache_resource
def get_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_SECRET_KEY"]
    )


supabase = get_supabase()

st.title("📸 Wedding Photo Platform")

# GUEST PAGE
guest_token = st.query_params.get("guest")

if guest_token:
    st.header("Wedding Guest Photo Access")

    try:
        response = (
            supabase.table("weddings")
            .select("event_name,event_date")
            .eq("guest_token", guest_token)
            .limit(1)
            .execute()
        )

        events = response.data or []

        if events:
            event = events[0]

            st.success("Wedding event verified!")
            st.subheader(event["event_name"])
            st.write("Wedding Date:", event["event_date"])

            st.divider()

            st.info(
                "Your selfie will be used only to find your photos "
                "from this wedding."
            )

            consent = st.checkbox(
                "I agree to use my live selfie for finding my wedding photos."
            )

            if consent:
                selfie = st.camera_input("Take your selfie")

                if selfie:
                    st.success("Selfie captured successfully!")
                    st.image(
                        selfie,
                        caption="Your captured selfie"
                    )

        else:
            st.error("Invalid or expired wedding access link.")

    except Exception:
        st.error("Unable to verify this wedding link. Please try again.")

    st.stop()


# ADMIN LOGIN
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


if st.button("Logout"):
    st.session_state.admin_logged_in = False
    st.rerun()


try:
    # CREATE WEDDING EVENT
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

    # GET WEDDING EVENTS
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

            if event.get("guest_token"):
                guest_url = (
                    f"{st.context.url.split('?')[0]}"
                    f"?guest={event['guest_token']}"
                )

                st.code(guest_url)
                st.caption("Guest access link")

    else:
        st.info("No wedding events created yet.")

    st.divider()

    # PHOTO UPLOAD
    st.header("Upload Wedding Photos")

    if events:
        event_options = {
            f"{event['event_name']} (ID: {event['id']})": event["id"]
            for event in events
        }

        selected_event = st.selectbox(
            "Select Wedding Event",
            list(event_options.keys())
        )

        event_id = event_options[selected_event]

        uploaded_files = st.file_uploader(
            "Select multiple wedding photos",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True
        )

        if st.button("Upload Photos"):
            if uploaded_files:
                success_count = 0

                for photo in uploaded_files:
                    try:
                        extension = os.path.splitext(photo.name)[1].lower()
                        unique_name = f"{uuid.uuid4().hex}{extension}"
                        storage_path = f"{event_id}/{unique_name}"

                        supabase.storage.from_(BUCKET).upload(
                            storage_path,
                            photo.getvalue(),
                            file_options={
                                "content-type": photo.type,
                                "upsert": "false"
                            }
                        )

                        success_count += 1

                    except Exception as upload_error:
                        st.error(
                            f"Could not upload {photo.name}: {upload_error}"
                        )

                if success_count:
                    st.success(
                        f"{success_count} photos uploaded to cloud successfully!"
                    )
                    st.rerun()

            else:
                st.warning("Please select photos first.")

    st.divider()

    # CLOUD PHOTO GALLERY
    st.header("Wedding Photo Gallery")

    if events:
        gallery_event = st.selectbox(
            "Choose Wedding Event",
            list(event_options.keys()),
            key="gallery_event"
        )

        gallery_id = event_options[gallery_event]

        photo_list = (
            supabase.storage
            .from_(BUCKET)
            .list(str(gallery_id))
        )

        photos = [
            item for item in photo_list
            if item.get("name", "").lower().endswith(
                (".jpg", ".jpeg", ".png")
            )
        ]

        if photos:
            st.write(f"Total cloud photos: {len(photos)}")

            columns = st.columns(3)

            for index, photo in enumerate(photos):
                photo_path = f"{gallery_id}/{photo['name']}"

                signed_result = (
                    supabase.storage
                    .from_(BUCKET)
                    .create_signed_url(photo_path, 3600)
                )

                signed_url = (
                    signed_result.get("signedURL")
                    or signed_result.get("signedUrl")
                )

                if signed_url:
                    with columns[index % 3]:
                        st.image(
                            signed_url,
                            caption=photo["name"],
                            use_container_width=True
                        )
        else:
            st.info("No cloud photos uploaded for this wedding yet.")

except Exception as error:
    st.error("Something went wrong.")
    st.code(str(error))
