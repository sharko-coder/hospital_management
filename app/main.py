"""
main.py — entry point. Run with: streamlit run main.py
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
import auth
import patient as patient_logic
import doctor as doctor_logic
import beds as beds_logic
import chatbot
import styles
import pdf_utils

st.set_page_config(page_title="MedConnect", page_icon="🏥", layout="wide")
styles.inject()


# ---------------------------------------------------------------------
# Session state setup
# ---------------------------------------------------------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_role = None
    st.session_state.user_data = None
if "patient_page" not in st.session_state:
    st.session_state.patient_page = "Overview"
if "doctor_page" not in st.session_state:
    st.session_state.doctor_page = "My appointments"
if "selected_doctor_id" not in st.session_state:
    st.session_state.selected_doctor_id = None


def log_out():
    st.session_state.logged_in = False
    st.session_state.user_role = None
    st.session_state.user_data = None
    st.rerun()


# ---------------------------------------------------------------------
# SYMPTOM CHECKER — conversational flow
# ---------------------------------------------------------------------

def _init_symptom_chat():
    st.session_state.symptom_chat = {
        "stage": "collect",
        "history": [],
        "symptoms": set(),
        "duration": None,
        "severity": None,
    }
    st.session_state.symptom_chat["history"].append((
        "assistant",
        "Hi! Tell me what you're experiencing — type it in your own words, "
        "or use the checklist below to pick from common symptoms. "
        "You can add as many as apply, then click **I'm done describing symptoms**."
    ))


def show_symptom_checker_chat():
    st.caption(chatbot.DISCLAIMER)

    if "symptom_chat" not in st.session_state:
        _init_symptom_chat()

    chat = st.session_state.symptom_chat

    for role, text in chat["history"]:
        with st.chat_message(role):
            if text.startswith("__URGENCY_BADGE__:"):
                urgency = text.split(":", 1)[1]
                st.markdown("Urgency: " + styles.badge(urgency), unsafe_allow_html=True)
            else:
                st.markdown(text)

    if chat["stage"] == "collect":
        with st.expander("📋 Or pick from a checklist", expanded=False):
            categories = chatbot.get_categories()
            for category, symptom_ids in categories.items():
                st.markdown(f"**{category}**")
                cols = st.columns(2)
                for i, sid in enumerate(symptom_ids):
                    label = chatbot.SYMPTOMS[sid]["label"]
                    checked = sid in chat["symptoms"]
                    new_val = cols[i % 2].checkbox(label, value=checked, key=f"chk_{sid}")
                    if new_val:
                        chat["symptoms"].add(sid)
                    else:
                        chat["symptoms"].discard(sid)

        user_text = st.chat_input("Describe a symptom and press Enter...")
        if user_text:
            chat["history"].append(("user", user_text))
            found = chatbot.extract_symptoms(user_text)
            chat["symptoms"] |= found

            if found:
                labels = ", ".join(chatbot.SYMPTOMS[s]["label"] for s in found)
                chat["history"].append(("assistant", f"Got it — noted: **{labels}**. Anything else? "
                                                       f"Or click **I'm done describing symptoms** below."))
            else:
                chat["history"].append(("assistant", "I didn't recognize a specific symptom in that — "
                                                       "try rephrasing, or use the checklist above. "
                                                       "You can also just continue when ready."))
            st.rerun()

        if chat["symptoms"]:
            st.caption("Currently noted: " + ", ".join(chatbot.SYMPTOMS[s]["label"] for s in chat["symptoms"]))

        if st.button("I'm done describing symptoms ➜", disabled=not chat["symptoms"]):
            chat["history"].append(("user", "I'm done describing symptoms."))
            chat["history"].append(("assistant", "How long have you had these symptoms?"))
            chat["stage"] = "duration"
            st.rerun()

    elif chat["stage"] == "duration":
        choice = st.radio("Duration", chatbot.DURATION_OPTIONS, key="duration_choice", label_visibility="collapsed")
        if st.button("Continue ➜"):
            chat["duration"] = choice
            chat["history"].append(("user", choice))
            chat["history"].append(("assistant", "And how severe would you say it is?"))
            chat["stage"] = "severity"
            st.rerun()

    elif chat["stage"] == "severity":
        choice = st.radio("Severity", chatbot.SEVERITY_OPTIONS, key="severity_choice", label_visibility="collapsed")
        if st.button("Get my recommendation ➜"):
            chat["severity"] = choice
            chat["history"].append(("user", choice))
            chat["stage"] = "result"
            st.rerun()

    elif chat["stage"] == "result":
        result = chatbot.compute_result(chat["symptoms"], chat["duration"], chat["severity"])

        if result and not any(h[0] == "assistant" and "Suggested department" in h[1] for h in chat["history"]):
            summary = f"Based on what you told me:\n\n**Suggested department: {result['recommended_department']}**"
            chat["history"].append(("assistant", summary))
            chat["history"].append(("assistant", "__URGENCY_BADGE__:" + result["overall_urgency"]))
            if result["is_emergency"]:
                chat["history"].append(("assistant", chatbot.EMERGENCY_MESSAGE))
            st.rerun()

        with st.expander("Why this suggestion?"):
            for m in result["matched"]:
                st.write(f"- **{m['label']}** → {m['department']} ({m['urgency']} base urgency)")
            st.caption(f"Adjusted for: duration = {chat['duration']}, severity = {chat['severity']}")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Go to 'Find a doctor' for this department"):
                st.session_state.suggested_department = result["recommended_department"]
                st.session_state.patient_page = "Find a doctor"
                st.rerun()
        with col2:
            if st.button("Start over"):
                _init_symptom_chat()
                st.rerun()


# ---------------------------------------------------------------------
# PATIENT PAGES
# ---------------------------------------------------------------------

def patient_page_overview(user):
    admission = beds_logic.get_patient_current_admission(user["patient_id"])
    if admission:
        st.warning(
            f"🏥 You are currently admitted — Room {admission['room_number']} "
            f"({admission['room_type']}), Bed {admission['bed_number']}, "
            f"under Dr. {admission['doctor_name']}, since {admission['admission_date']}."
        )

    appointments = patient_logic.get_patient_appointments(user["patient_id"])
    upcoming = [a for a in appointments if a["status"] in ("Pending", "Confirmed")]

    col1, col2, col3 = st.columns(3)
    col1.metric("Upcoming appointments", len(upcoming))
    col2.metric("Total visits", len([a for a in appointments if a["status"] == "Completed"]))
    col3.metric("Blood group", user["blood_group"] or "Not set")

    if appointments:
        st.subheader("Visits by department")
        df = pd.DataFrame(appointments)
        counts = df["department_name"].value_counts().reset_index()
        counts.columns = ["Department", "Visits"]
        st.bar_chart(counts.set_index("Department"), color="#0F6E6A")

    st.subheader("Next appointments")
    if upcoming:
        for appt in upcoming[:5]:
            col_a, col_b = st.columns([5, 1])
            with col_a:
                st.write(
                    f"**{appt['doctor_name']}** ({appt['department_name']}) — "
                    f"{appt['appointment_date']} at {appt['appointment_time']}"
                )
            with col_b:
                st.markdown(styles.badge(appt["status"]), unsafe_allow_html=True)
    else:
        st.caption("No upcoming appointments. Use 'Find a doctor' to book one.")


def patient_page_find_doctor(user):
    departments = patient_logic.get_all_departments()
    dept_lookup = {d["name"]: d for d in departments}
    dept_names = list(dept_lookup.keys())

    default_index = 0
    suggested = st.session_state.get("suggested_department")
    if suggested in dept_names:
        default_index = dept_names.index(suggested)

    chosen_dept_name = st.selectbox("Department", dept_names, index=default_index)
    chosen_dept = dept_lookup[chosen_dept_name]
    st.caption(chosen_dept["description"])

    doctors = patient_logic.get_doctors_by_department(chosen_dept["department_id"])

    if not doctors:
        st.info("No doctors registered in this department yet.")
        return

    cols = st.columns(3)
    for i, doc in enumerate(doctors):
        initials = "".join([p[0].upper() for p in doc["name"].split()][:2]) or "DR"
        avg_rating, review_count = patient_logic.get_doctor_rating(doc["doctor_id"])
        rating_html = styles.render_stars(avg_rating, review_count)
        with cols[i % 3]:
            st.markdown(
                styles.render_doctor_card_html(initials, doc["name"], doc["specialization"], rating_html),
                unsafe_allow_html=True,
            )
            if st.button("View & book", key=f"select_doc_{doc['doctor_id']}", use_container_width=True):
                st.session_state.selected_doctor_id = doc["doctor_id"]
                st.rerun()
            st.markdown("<br>", unsafe_allow_html=True)

    if st.session_state.selected_doctor_id:
        selected = patient_logic.get_doctor_by_id(st.session_state.selected_doctor_id)
        if selected and selected["department_id"] == chosen_dept["department_id"]:
            st.divider()
            st.subheader(f"Dr. {selected['name']}")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Email:** {selected['email']}")
                st.write(f"**Phone:** {selected['phone']}")
            with col2:
                st.write(f"**Experience:** {selected['experience_years']} years")
                avg_rating, review_count = patient_logic.get_doctor_rating(selected["doctor_id"])
                st.markdown(styles.render_stars(avg_rating, review_count), unsafe_allow_html=True)

            if selected.get("bio"):
                st.caption(selected["bio"])

            appt_date = st.date_input(
                "Pick a date", min_value=date.today(), max_value=date.today() + timedelta(days=90),
                key="book_date",
            )
            available_slots = patient_logic.get_available_slots(selected["doctor_id"], appt_date)

            if not available_slots:
                st.warning("No available slots on this date. Try another date, or the doctor hasn't set their availability yet.")
            else:
                slot_labels = [t.strftime("%I:%M %p") for t in available_slots]
                chosen_label = st.selectbox("Pick a time", slot_labels, key="book_time")
                chosen_time = available_slots[slot_labels.index(chosen_label)]

                reason = st.text_area("Reason for visit", key="book_reason")
                if st.button("Confirm booking", type="primary"):
                    if not reason:
                        st.error("Please enter a reason for the visit.")
                    else:
                        success, result = patient_logic.book_appointment(
                            user["patient_id"], selected["doctor_id"], appt_date, chosen_time, reason
                        )
                        if success:
                            st.toast("Appointment booked!", icon="✅")
                            st.session_state.selected_doctor_id = None
                            st.rerun()
                        else:
                            st.error(result)


def patient_page_appointments(user):
    appointments = patient_logic.get_patient_appointments(user["patient_id"])

    if not appointments:
        st.info("You have no appointments yet.")
        return

    for appt in appointments:
        status_color = {"Pending": "🟡", "Confirmed": "🟢", "Completed": "✅", "Cancelled": "🔴"}.get(appt["status"], "")

        with st.expander(
            f"{status_color} {appt['appointment_date']} at {appt['appointment_time']} — "
            f"Dr. {appt['doctor_name']} ({appt['department_name']}) — {appt['status']}"
        ):
            st.markdown(styles.badge(appt["status"]) + " " + styles.badge(appt["urgency"]), unsafe_allow_html=True)
            st.write(f"**Reason:** {appt['reason']}")

            if appt["status"] in ("Pending", "Confirmed"):
                col_cancel, col_reschedule = st.columns(2)
                with col_cancel:
                    if st.button("Cancel appointment", key=f"cancel_{appt['appointment_id']}"):
                        patient_logic.cancel_appointment(appt["appointment_id"], user["patient_id"])
                        st.toast("Appointment cancelled.", icon="🗑️")
                        st.rerun()
                with col_reschedule:
                    reschedule_key = f"reschedule_open_{appt['appointment_id']}"
                    if st.button("Reschedule", key=f"reschedule_btn_{appt['appointment_id']}"):
                        st.session_state[reschedule_key] = True

                if st.session_state.get(reschedule_key):
                    st.markdown("**Pick a new date & time**")
                    new_date = st.date_input(
                        "New date", min_value=date.today(), max_value=date.today() + timedelta(days=90),
                        key=f"resched_date_{appt['appointment_id']}",
                    )
                    slots = patient_logic.get_available_slots(
                        appt["doctor_id"], new_date, exclude_appointment_id=appt["appointment_id"]
                    )
                    if not slots:
                        st.warning("No available slots on this date.")
                    else:
                        slot_labels = [t.strftime("%I:%M %p") for t in slots]
                        chosen_label = st.selectbox(
                            "New time", slot_labels, key=f"resched_time_{appt['appointment_id']}"
                        )
                        chosen_time = slots[slot_labels.index(chosen_label)]

                        if st.button("Confirm reschedule", key=f"resched_confirm_{appt['appointment_id']}"):
                            success, error = patient_logic.reschedule_appointment(
                                appt["appointment_id"], user["patient_id"], appt["doctor_id"], new_date, chosen_time
                            )
                            if success:
                                st.toast("Appointment rescheduled.", icon="🔄")
                                st.session_state[reschedule_key] = False
                                st.rerun()
                            else:
                                st.error(error)

            if appt["status"] == "Completed":
                st.markdown("**Prescriptions**")
                prescriptions = patient_logic.get_prescriptions_for_appointment(appt["appointment_id"])
                if prescriptions:
                    for p in prescriptions:
                        st.write(f"- {p['medicines'] or 'See attached file'} ({p['created_at']})")
                        pdf_bytes = pdf_utils.generate_prescription_pdf(
                            user["name"], appt["doctor_name"], appt["department_name"],
                            appt["appointment_date"], p["medicines"], p["notes"],
                        )
                        st.download_button(
                            "Download as PDF", data=pdf_bytes,
                            file_name=f"prescription_{appt['appointment_id']}.pdf",
                            mime="application/pdf", key=f"pdf_{p['prescription_id']}",
                        )
                else:
                    st.caption("No prescription uploaded yet.")

                st.markdown("**Reports**")
                reports = patient_logic.get_reports_for_appointment(appt["appointment_id"])
                if reports:
                    for r in reports:
                        st.write(f"- {r['report_type']} ({r['uploaded_at']})")
                else:
                    st.caption("No reports uploaded yet.")

                st.markdown("**Rate this doctor**")
                if patient_logic.has_reviewed(appt["appointment_id"]):
                    st.caption("You've already rated this appointment. Thank you!")
                else:
                    rating = st.slider("Rating", 1, 5, 5, key=f"rating_{appt['appointment_id']}")
                    comment = st.text_input("Comment (optional)", key=f"comment_{appt['appointment_id']}")
                    if st.button("Submit rating", key=f"submit_rating_{appt['appointment_id']}"):
                        patient_logic.submit_review(
                            appt["appointment_id"], appt["doctor_id"], user["patient_id"], rating, comment
                        )
                        st.toast("Thanks for your feedback!", icon="⭐")
                        st.rerun()


def patient_page_history(user):
    history = patient_logic.get_medical_history(user["patient_id"])

    st.subheader("Add a condition to your history")
    with st.form("add_history_form"):
        condition_name = st.text_input("Condition")
        diagnosis_date = st.date_input("Diagnosis date", max_value=date.today())
        notes = st.text_area("Notes (optional)")
        add_submitted = st.form_submit_button("Add")

    if add_submitted:
        if not condition_name:
            st.error("Please enter a condition name.")
        else:
            patient_logic.add_self_reported_history(user["patient_id"], condition_name, diagnosis_date, notes)
            st.toast("Added to your medical history.", icon="📝")
            st.rerun()

    st.subheader("Your history")
    if not history:
        st.caption("No medical history recorded yet.")
    else:
        for h in history:
            source = f"Added by Dr. {h['added_by_doctor']}" if h["added_by_doctor"] else "Self-reported"
            st.write(f"**{h['condition_name']}** — {h['diagnosis_date']} ({source})")
            if h["notes"]:
                st.caption(h["notes"])


def patient_page_profile(user):
    profile = patient_logic.get_patient_profile(user["patient_id"])

    with st.form("edit_profile_form"):
        st.text_input("Name", value=profile["name"], disabled=True)
        st.text_input("Email", value=profile["email"], disabled=True)
        phone = st.text_input("Phone", value=profile["phone"])
        address = st.text_area("Address", value=profile["address"] or "")
        bg_options = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
        blood_group = st.selectbox(
            "Blood group", bg_options,
            index=bg_options.index(profile["blood_group"]) if profile["blood_group"] in bg_options else 0,
        )
        emergency_name = st.text_input("Emergency contact name", value=profile["emergency_contact_name"] or "")
        emergency_phone = st.text_input("Emergency contact phone", value=profile["emergency_contact_phone"] or "")
        save = st.form_submit_button("Save changes")

    if save:
        patient_logic.update_patient_profile(
            user["patient_id"], phone, address, blood_group, emergency_name, emergency_phone
        )
        st.toast("Profile updated.", icon="✅")
        st.session_state.user_data = patient_logic.get_patient_profile(user["patient_id"])
        st.rerun()


def patient_page_capacity():
    st.subheader("Bed availability by department")
    summary = beds_logic.get_capacity_summary()

    if not summary:
        st.caption("No room/bed data available.")
        return

    cols = st.columns(len(summary))
    for col, dept in zip(cols, summary):
        col.metric(dept["department_name"], f"{dept['available_beds']} / {dept['total_beds']} free")

    df = pd.DataFrame(summary)[["department_name", "available_beds", "occupied_beds"]]
    df.columns = ["Department", "Available", "Occupied"]
    st.bar_chart(df.set_index("Department"))


PATIENT_PAGES = [
    ("Overview", "Overview", "🏠"),
    ("Symptom checker", "Symptom checker", "💬"),
    ("Find a doctor", "Find a doctor", "🩺"),
    ("My appointments", "My appointments", "📅"),
    ("Medical history", "Medical history", "📋"),
    ("Hospital capacity", "Hospital capacity", "🛏️"),
    ("My profile", "My profile", "👤"),
]


def show_patient_dashboard(user):
    styles.render_header("MedConnect", "Your health, one appointment away.", "🩺")

    st.session_state.patient_page = styles.render_sidebar_nav(
        PATIENT_PAGES, st.session_state.patient_page, key_prefix="ppage"
    )
    page = st.session_state.patient_page

    if page == "Overview":
        patient_page_overview(user)
    elif page == "Symptom checker":
        show_symptom_checker_chat()
    elif page == "Find a doctor":
        patient_page_find_doctor(user)
    elif page == "My appointments":
        patient_page_appointments(user)
    elif page == "Medical history":
        patient_page_history(user)
    elif page == "Hospital capacity":
        patient_page_capacity()
    elif page == "My profile":
        patient_page_profile(user)


# ---------------------------------------------------------------------
# DOCTOR PAGES
# ---------------------------------------------------------------------

def doctor_page_appointments(user):
    appointments = doctor_logic.get_doctor_appointments(user["doctor_id"])

    if not appointments:
        st.info("You have no appointments yet.")
        return

    status_filter = st.selectbox("Filter by status", ["All", "Pending", "Confirmed", "Completed", "Cancelled"])
    if status_filter != "All":
        appointments = [a for a in appointments if a["status"] == status_filter]

    for appt in appointments:
        status_color = {"Pending": "🟡", "Confirmed": "🟢", "Completed": "✅", "Cancelled": "🔴"}.get(appt["status"], "")

        with st.expander(
            f"{status_color} {appt['appointment_date']} at {appt['appointment_time']} — "
            f"{appt['patient_name']} — {appt['status']}"
        ):
            st.markdown(styles.badge(appt["status"]), unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Patient:** {appt['patient_name']}")
                st.write(f"**Phone:** {appt['patient_phone']}")
                st.write(f"**Email:** {appt['patient_email']}")
            with col2:
                st.write(f"**DOB:** {appt['dob']}")
                st.write(f"**Gender:** {appt['gender']}")
                st.write(f"**Blood group:** {appt['blood_group']}")
            st.write(f"**Reason for visit:** {appt['reason']}")

            if appt["status"] in ("Pending", "Confirmed"):
                next_status = "Confirmed" if appt["status"] == "Pending" else "Completed"
                if st.button(f"Mark as {next_status}", key=f"status_{appt['appointment_id']}"):
                    doctor_logic.update_appointment_status(appt["appointment_id"], user["doctor_id"], next_status)
                    st.toast(f"Marked as {next_status}", icon="✅")
                    st.rerun()

            if appt["status"] in ("Confirmed", "Completed"):
                st.markdown("---")
                st.markdown("**Upload prescription**")
                with st.form(f"presc_form_{appt['appointment_id']}"):
                    medicines = st.text_area("Medicines / instructions", key=f"med_{appt['appointment_id']}")
                    presc_file = st.file_uploader("Attach file (optional)", type=["pdf", "png", "jpg", "jpeg"],
                                                   key=f"pf_{appt['appointment_id']}")
                    presc_submit = st.form_submit_button("Upload prescription")

                if presc_submit:
                    if not medicines and presc_file is None:
                        st.error("Enter medicines/instructions or attach a file.")
                    else:
                        doctor_logic.upload_prescription(
                            appt["appointment_id"], user["doctor_id"], appt["patient_id"], presc_file, medicines, ""
                        )
                        st.toast("Prescription uploaded.", icon="💊")
                        st.rerun()

                st.markdown("**Upload report**")
                with st.form(f"report_form_{appt['appointment_id']}"):
                    report_type = st.text_input("Report type (e.g. Blood test, X-Ray)", key=f"rt_{appt['appointment_id']}")
                    report_file = st.file_uploader("Attach file", type=["pdf", "png", "jpg", "jpeg"],
                                                    key=f"rf_{appt['appointment_id']}")
                    report_submit = st.form_submit_button("Upload report")

                if report_submit:
                    if not report_type or report_file is None:
                        st.error("Please provide a report type and a file.")
                    else:
                        doctor_logic.upload_report(
                            appt["appointment_id"], user["doctor_id"], appt["patient_id"], report_file, report_type
                        )
                        st.toast("Report uploaded.", icon="📄")
                        st.rerun()


def doctor_page_patients(user):
    appointments = doctor_logic.get_doctor_appointments(user["doctor_id"])
    unique_patients = {a["patient_id"]: a["patient_name"] for a in appointments}

    if not unique_patients:
        st.info("No patients yet — they'll appear here once they book an appointment with you.")
        return

    chosen_patient_id = st.selectbox(
        "Select a patient", options=list(unique_patients.keys()), format_func=lambda pid: unique_patients[pid]
    )
    history = doctor_logic.get_patient_medical_history(chosen_patient_id)

    st.subheader(f"Medical history — {unique_patients[chosen_patient_id]}")
    if not history:
        st.caption("No medical history recorded for this patient yet.")
    else:
        for h in history:
            source = f"Added by Dr. {h['added_by_doctor']}" if h["added_by_doctor"] else "Self-reported by patient"
            st.write(f"**{h['condition_name']}** — {h['diagnosis_date']} ({source})")
            if h["notes"]:
                st.caption(h["notes"])

    st.subheader("Add to this patient's history")
    with st.form(f"doc_add_history_{chosen_patient_id}"):
        condition_name = st.text_input("Condition")
        diagnosis_date = st.date_input("Diagnosis date")
        notes = st.text_area("Notes")
        add_submit = st.form_submit_button("Add")

    if add_submit:
        if not condition_name:
            st.error("Please enter a condition name.")
        else:
            doctor_logic.add_doctor_history_entry(
                chosen_patient_id, user["doctor_id"], condition_name, diagnosis_date, notes
            )
            st.toast("Added to patient's history.", icon="📝")
            st.rerun()


def doctor_page_availability(user):
    st.subheader("Add availability block")
    with st.form("add_availability_form"):
        col1, col2, col3, col4 = st.columns(4)
        day = col1.selectbox("Day", doctor_logic.DAYS_OF_WEEK)
        start = col2.time_input("Start time")
        end = col3.time_input("End time")
        slot_minutes = col4.selectbox("Slot length (min)", [15, 20, 30, 45, 60], index=2)
        add_submit = st.form_submit_button("Add block")

    if add_submit:
        if start >= end:
            st.error("Start time must be before end time.")
        else:
            doctor_logic.add_availability_block(user["doctor_id"], day, start, end, slot_minutes)
            st.toast("Availability added.", icon="🗓️")
            st.rerun()

    st.subheader("Your current availability")
    blocks = doctor_logic.get_availability_blocks(user["doctor_id"])
    if not blocks:
        st.caption("No availability set yet — patients won't be able to book until you add some.")
    else:
        for b in blocks:
            col_a, col_b = st.columns([5, 1])
            col_a.write(f"**{b['day_of_week']}** — {b['start_time']} to {b['end_time']} ({b['slot_minutes']}-min slots)")
            if col_b.button("Remove", key=f"del_avail_{b['availability_id']}"):
                doctor_logic.delete_availability_block(b["availability_id"], user["doctor_id"])
                st.rerun()


def doctor_page_reviews(user):
    avg_rating, review_count = patient_logic.get_doctor_rating(user["doctor_id"])
    st.markdown(styles.render_stars(avg_rating, review_count), unsafe_allow_html=True)
    st.divider()

    reviews = doctor_logic.get_doctor_reviews(user["doctor_id"])
    if not reviews:
        st.caption("No reviews yet.")
    else:
        for r in reviews:
            stars = "★" * r["rating"] + "☆" * (5 - r["rating"])
            st.markdown(f"**{r['patient_name']}** — <span style='color:#E8A33D'>{stars}</span>", unsafe_allow_html=True)
            if r["comment"]:
                st.caption(r["comment"])
            st.caption(str(r["created_at"]))
            st.markdown("---")


def doctor_page_profile(user):
    profile = doctor_logic.get_doctor_profile(user["doctor_id"])

    with st.form("edit_doctor_profile_form"):
        st.text_input("Name", value=profile["name"], disabled=True)
        st.text_input("Email", value=profile["email"], disabled=True)
        st.text_input("Department", value=profile["department_name"], disabled=True)
        phone = st.text_input("Phone", value=profile["phone"])
        specialization = st.text_input("Specialization", value=profile["specialization"] or "")
        experience_years = st.number_input(
            "Years of experience", min_value=0, max_value=60, step=1,
            value=profile["experience_years"] or 0,
        )
        bio = st.text_area(
            "Bio", value=profile["bio"] or "",
            placeholder="A short introduction patients will see on your profile.",
        )
        save = st.form_submit_button("Save changes")

    if save:
        doctor_logic.update_doctor_profile(user["doctor_id"], phone, specialization, experience_years, bio)
        st.toast("Profile updated.", icon="✅")
        st.session_state.user_data = doctor_logic.get_doctor_profile(user["doctor_id"])
        st.rerun()


def doctor_page_admissions(user):
    st.subheader("Admit a patient")

    appointments = doctor_logic.get_doctor_appointments(user["doctor_id"])
    unique_patients = {a["patient_id"]: a["patient_name"] for a in appointments}

    if not unique_patients:
        st.caption("You'll be able to admit a patient once they've booked an appointment with you.")
    else:
        available_beds = beds_logic.get_available_beds()
        if not available_beds:
            st.warning("No beds are currently available anywhere in the hospital.")
        else:
            bed_options = {
                f"{b['department_name']} — Room {b['room_number']} ({b['room_type']}), Bed {b['bed_number']}": b["bed_id"]
                for b in available_beds
            }
            with st.form("admit_patient_form"):
                chosen_patient_id = st.selectbox(
                    "Patient", options=list(unique_patients.keys()), format_func=lambda pid: unique_patients[pid]
                )
                chosen_bed_label = st.selectbox("Bed", list(bed_options.keys()))
                reason = st.text_area("Reason for admission")
                admit_submit = st.form_submit_button("Admit patient")

            if admit_submit:
                if not reason:
                    st.error("Please enter a reason for admission.")
                else:
                    success, result = beds_logic.admit_patient(
                        chosen_patient_id, bed_options[chosen_bed_label], user["doctor_id"], reason
                    )
                    if success:
                        st.toast("Patient admitted.", icon="🛏️")
                        st.rerun()
                    else:
                        st.error(result)

    st.divider()
    st.subheader("Your current admissions")
    admissions = beds_logic.get_doctor_current_admissions(user["doctor_id"])
    if not admissions:
        st.caption("No patients currently admitted under your care.")
    else:
        for a in admissions:
            col_a, col_b = st.columns([5, 1])
            col_a.write(
                f"**{a['patient_name']}** — Room {a['room_number']} ({a['room_type']}), Bed {a['bed_number']} — "
                f"admitted {a['admission_date']}"
            )
            col_a.caption(a["reason"])
            if col_b.button("Discharge", key=f"discharge_{a['admission_id']}"):
                beds_logic.discharge_patient(a["admission_id"], user["doctor_id"])
                st.toast("Patient discharged.", icon="✅")
                st.rerun()


DOCTOR_PAGES = [
    ("My appointments", "My appointments", "📅"),
    ("Patient records", "Patient records", "📁"),
    ("My availability", "My availability", "🗓️"),
    ("Admissions", "Admissions", "🛏️"),
    ("Reviews", "Reviews", "⭐"),
    ("My profile", "My profile", "👤"),
]


def show_doctor_dashboard(user):
    styles.render_header("MedConnect", "Your patients, organized in one place.", "⚕️")

    st.session_state.doctor_page = styles.render_sidebar_nav(
        DOCTOR_PAGES, st.session_state.doctor_page, key_prefix="dpage"
    )
    page = st.session_state.doctor_page

    if page == "My appointments":
        doctor_page_appointments(user)
    elif page == "Patient records":
        doctor_page_patients(user)
    elif page == "My availability":
        doctor_page_availability(user)
    elif page == "Reviews":
        doctor_page_reviews(user)
    elif page == "Admissions":
        doctor_page_admissions(user)
    elif page == "My profile":
        doctor_page_profile(user)


# ---------------------------------------------------------------------
# LOGGED-IN VIEW
# ---------------------------------------------------------------------

def show_logged_in_view():
    role = st.session_state.user_role
    user = st.session_state.user_data

    with st.sidebar:
        styles.render_sidebar_profile(user["name"], role)
        if st.button("Log out", use_container_width=True):
            log_out()
        st.markdown('<p class="mc-nav-label">Navigate</p>', unsafe_allow_html=True)

    if role == "patient":
        show_patient_dashboard(user)
    elif role == "doctor":
        show_doctor_dashboard(user)


# ---------------------------------------------------------------------
# LOGIN / REGISTER VIEW
# ---------------------------------------------------------------------

def show_login_register_view():
    styles.render_header("MedConnect", "Connecting patients and doctors, seamlessly.", "🏥")

    role_tab_patient, role_tab_doctor = st.tabs(["Patient", "Doctor"])

    with role_tab_patient:
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            st.subheader("Patient login")
            with st.form("patient_login_form"):
                email = st.text_input("Email", key="p_login_email")
                password = st.text_input("Password", type="password", key="p_login_pw")
                submitted = st.form_submit_button("Log in")

            if submitted:
                success, result = auth.login_patient(email, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_role = "patient"
                    st.session_state.user_data = result
                    st.rerun()
                else:
                    st.error(result)

        with register_tab:
            st.subheader("New patient registration")
            with st.form("patient_register_form"):
                name = st.text_input("Full name")
                email = st.text_input("Email")
                phone = st.text_input("Phone number")
                password = st.text_input("Password", type="password")
                confirm_password = st.text_input("Confirm password", type="password")
                dob = st.date_input("Date of birth", min_value=date(1900, 1, 1), max_value=date.today())
                gender = st.selectbox("Gender", ["Male", "Female", "Other"])
                blood_group = st.selectbox("Blood group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
                address = st.text_area("Address")
                submitted = st.form_submit_button("Register")

            if submitted:
                if not all([name, email, phone, password, confirm_password]):
                    st.error("Please fill in all required fields.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    success, result = auth.register_patient(
                        name, email, phone, password, dob, gender, address, blood_group
                    )
                    if success:
                        st.success("Account created! Please log in using the Login tab.")
                    else:
                        st.error(result)

    with role_tab_doctor:
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            st.subheader("Doctor login")
            with st.form("doctor_login_form"):
                email = st.text_input("Email", key="d_login_email")
                password = st.text_input("Password", type="password", key="d_login_pw")
                submitted = st.form_submit_button("Log in")

            if submitted:
                success, result = auth.login_doctor(email, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_role = "doctor"
                    st.session_state.user_data = result
                    st.rerun()
                else:
                    st.error(result)

        with register_tab:
            st.subheader("New doctor registration")
            departments = auth.get_all_departments()
            dept_names = [d["name"] for d in departments]

            with st.form("doctor_register_form"):
                name = st.text_input("Full name")
                email = st.text_input("Email")
                phone = st.text_input("Phone number")
                password = st.text_input("Password", type="password")
                confirm_password = st.text_input("Confirm password", type="password")
                department_name = st.selectbox("Department", dept_names) if dept_names else None
                specialization = st.text_input("Specialization (e.g. Interventional Cardiologist)")
                experience_years = st.number_input("Years of experience", min_value=0, max_value=60, step=1)
                available_days = st.text_input("Available days (display only, e.g. Mon, Wed, Fri)")
                available_time = st.text_input("Available time (display only, e.g. 10:00 AM - 2:00 PM)")
                submitted = st.form_submit_button("Register")

            if submitted:
                if not dept_names:
                    st.error("No departments found. Make sure Day 1's seed_departments.sql was run.")
                elif not all([name, email, phone, password, confirm_password, specialization]):
                    st.error("Please fill in all required fields.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    department_id = next(d["department_id"] for d in departments if d["name"] == department_name)
                    success, result = auth.register_doctor(
                        name, email, phone, password, department_id,
                        specialization, experience_years, available_days, available_time
                    )
                    if success:
                        st.success("Account created! Please log in, then set your availability under "
                                   "'My availability' so patients can book you.")
                    else:
                        st.error(result)

# ---------------------------------------------------------------------
# ROUTER
# ---------------------------------------------------------------------

if st.session_state.logged_in:
    show_logged_in_view()
else:
    show_login_register_view()
