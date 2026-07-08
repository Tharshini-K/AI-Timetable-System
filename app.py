import streamlit as st
import random
import pandas as pd
import json
import os

# ---------------------- User Input Section ----------------------
PERIODS = ["9:30–10:30", "10:30–11:30", "Break (11:30–11:45)", "11:45–12:45",
           "Lunch (12:45–1:35)", "1:35–2:35", "2:35–3:30"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

st.title("📅 AI Timetable Generator")

# file used for persistent save/load
SAVE_FILE = "saved_details.json"

# ---------------------- Load saved file into session_state (if exists) ----------------------
if "last_entered" not in st.session_state:
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                st.session_state.last_entered = json.load(f)
            # store saved class count so inputs can default to it
            st.session_state.saved_num_classes = len(st.session_state.last_entered)
        except Exception:
            st.session_state.last_entered = {}
            st.session_state.saved_num_classes = 1
    else:
        st.session_state.last_entered = {}
        st.session_state.saved_num_classes = 1

# ---------------------- User Inputs ----------------------
# default number of classes: if we have saved details, default to that count
default_num_classes = st.session_state.get("saved_num_classes", 1)
num_classes = st.number_input("How many classes (e.g., AIML-A, AIML-B)?",
                              min_value=1, max_value=10, step=1,
                              value=default_num_classes)
class_data = {}

# Show Load button if there's a saved file (so user can restore)
if os.path.exists(SAVE_FILE):
    if st.button("📂 Load Last Saved Details"):
        # load file (again) to ensure freshest copy
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            try:
                loaded = json.load(f)
                st.session_state.last_entered = loaded
                st.success("✅ Last saved details loaded into session.")
            except Exception as e:
                st.error(f"Failed to load saved file: {e}")

        # push values into session_state so widgets pick them up on rerun
        for c, (cls_name, subjects) in enumerate(st.session_state.last_entered.items()):
            st.session_state[f"class_name_{c}"] = cls_name
            st.session_state[f"sub_count_{c}"] = len(subjects)
            for i, sub in enumerate(subjects):
                st.session_state[f"subject_{c}_{i}"] = sub.get("subject", "")
                st.session_state[f"teacher_{c}_{i}"] = sub.get("teacher", "")
                st.session_state[f"slots_{c}_{i}"] = sub.get("slots", 3)
                st.session_state[f"lab_{c}_{i}"] = sub.get("lab", False)

# Input for each class (reads from session_state keys if present)
for c in range(num_classes):
    st.subheader(f"📘 Class {c+1}")
    default_name = f"Class-{c+1}"
    class_name = st.text_input(f"Enter name of Class {c+1}",
                               value=st.session_state.get(f"class_name_{c}", default_name),
                               key=f"class_name_{c}")

    num_subjects = st.number_input(f"How many subjects for {class_name}?",
                                   min_value=1, max_value=20, step=1,
                                   value=st.session_state.get(f"sub_count_{c}", 1),
                                   key=f"sub_count_{c}")
    subjects = []

    for i in range(num_subjects):
        subject = st.text_input(f"Subject {i+1} for {class_name}",
                                value=st.session_state.get(f"subject_{c}_{i}", ""),
                                key=f"subject_{c}_{i}")
        teacher = st.text_input(f"Teacher for {subject if subject else f'Subject {i+1}'} ({class_name})",
                                value=st.session_state.get(f"teacher_{c}_{i}", ""),
                                key=f"teacher_{c}_{i}")
        weekly_slots = st.number_input(
            f"Periods per week for {subject if subject else f'Subject {i+1}'} ({class_name})?",
            min_value=1, max_value=10,
            value=st.session_state.get(f"slots_{c}_{i}", 3),
            key=f"slots_{c}_{i}"
        )
        is_lab = st.checkbox(
            f"Is {subject if subject else f'Subject {i+1}'} a Lab (2 consecutive periods)? ({class_name})",
            value=st.session_state.get(f"lab_{c}_{i}", False),
            key=f"lab_{c}_{i}"
        )

        if subject and teacher:
            subjects.append({"subject": subject, "teacher": teacher,
                             "slots": weekly_slots, "lab": is_lab})

    class_data[class_name] = subjects

# ---------------------- Save current inputs (explicit save) ----------------------
col1, col2 = st.columns([1, 3])
with col1:
    if st.button("💾 Save Current Details"):
        # save the current inputs (class_data) to session_state and to file
        st.session_state.last_entered = class_data.copy()
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(st.session_state.last_entered, f, ensure_ascii=False, indent=2)
            st.success("✅ Current details saved to file.")
        except Exception as e:
            st.error(f"Failed to save: {e}")

with col2:
    st.write("")  # spacer so Save button sits left

# ---------------------- Generate Timetable ----------------------
if "timetables" not in st.session_state:
    st.session_state.timetables = {}

if st.button("Generate Timetable"):
    timetables = {cls: pd.DataFrame([[{"text": "Free", "type": "free"} for _ in PERIODS] for _ in DAYS],
                                    index=DAYS, columns=PERIODS) for cls in class_data}

    # Helper: check if teacher is free
    def teacher_free(teacher, day_idx, period_idx):
        for cls in timetables:
            cell = timetables[cls].iat[day_idx, period_idx]
            if cell["type"] != "free" and teacher in cell["text"]:
                return False
        return True

    # Place Labs first (2 consecutive periods)
    for cls, subjects in class_data.items():
        for sub in [s for s in subjects if s["lab"]]:
            slots_needed = sub["slots"] // 2
            for _ in range(slots_needed):
                placed = False
                attempts = 0
                while not placed and attempts < 200:
                    day_idx = random.randint(0, len(DAYS)-1)
                    period_idx = random.randint(0, len(PERIODS)-2)
                    if PERIODS[period_idx] in ["Break (11:30–11:45)", "Lunch (12:45–1:35)"] or \
                       PERIODS[period_idx+1] in ["Break (11:30–11:45)", "Lunch (12:45–1:35)"]:
                        attempts += 1
                        continue
                    if all(timetables[cls].iat[day_idx, period_idx+i]["type"] == "free" and
                           teacher_free(sub["teacher"], day_idx, period_idx+i) for i in range(2)):
                        for i in range(2):
                            timetables[cls].iat[day_idx, period_idx+i] = {
                                "text": f"{sub['subject']}<br><small>({sub['teacher']})</small>",
                                "type": "lab"
                            }
                        placed = True
                    attempts += 1

    # Place Theory subjects
    for cls, subjects in class_data.items():
        for sub in [s for s in subjects if not s["lab"]]:
            count = 0
            attempts = 0
            while count < sub["slots"] and attempts < 300:
                day_idx = random.randint(0, len(DAYS)-1)
                period_idx = random.randint(0, len(PERIODS)-1)
                if PERIODS[period_idx] in ["Break (11:30–11:45)", "Lunch (12:45–1:35)"]:
                    attempts += 1
                    continue
                if timetables[cls].iat[day_idx, period_idx]["type"] == "free" and teacher_free(sub["teacher"], day_idx, period_idx):
                    timetables[cls].iat[day_idx, period_idx] = {
                        "text": f"{sub['subject']}<br><small>({sub['teacher']})</small>",
                        "type": "theory"
                    }
                    count += 1
                attempts += 1

    # Insert Break & Lunch
    for cls in timetables:
        for day_idx in range(len(DAYS)):
            timetables[cls].iat[day_idx, PERIODS.index("Break (11:30–11:45)")] = {"text": "Break", "type": "break"}
            timetables[cls].iat[day_idx, PERIODS.index("Lunch (12:45–1:35)")] = {"text": "Lunch", "type": "lunch"}

    st.session_state.timetables = timetables
    st.session_state.last_entered = class_data.copy()  # save last entered in session

    # Save to file automatically on generation as well
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.last_entered, f, ensure_ascii=False, indent=2)
    except Exception as e:
        st.error(f"Auto-save failed: {e}")

    st.success("✅ Timetable generated and saved!")

# ---------------------- Display Timetables ----------------------
def render_styled_table(table, title="Timetable"):
    st.subheader(title)
    st.markdown("""
        <style>
        table {border-collapse: collapse; width: 100%; margin: 15px 0; font-size: 15px; text-align: center;}
        th, td {border: 1px solid #ccc; padding: 10px;}
        th {background-color: #2c7be5; color: white;}
        tr:nth-child(even) {background-color: black;}
        td {background-color: pink;}
        td.break {background-color: red; font-weight: bold;}
        td.lunch {background-color: green; font-weight: bold;}
        td.lab {background-color: purple;}
        </style>
    """, unsafe_allow_html=True)

    html_table = "<table><tr><th>Day</th>" + "".join([f"<th>{p}</th>" for p in PERIODS]) + "</tr>"
    for day_idx, day in enumerate(DAYS):
        html_table += f"<tr><td><b>{day}</b></td>"
        for period_idx, period in enumerate(PERIODS):
            cell = table.iat[day_idx, period_idx]
            if cell["type"] == "break":
                html_table += f"<td class='break'>{cell['text']}</td>"
            elif cell["type"] == "lunch":
                html_table += f"<td class='lunch'>{cell['text']}</td>"
            elif cell["type"] == "lab":
                html_table += f"<td class='lab'>{cell['text']}</td>"
            elif cell["type"] == "theory":
                html_table += f"<td>{cell['text']}</td>"
            else:
                html_table += "<td>-</td>"
        html_table += "</tr>"
    html_table += "</table>"
    st.markdown(html_table, unsafe_allow_html=True)

    # CSV download
    csv = table.applymap(lambda x: x["text"]).to_csv().encode("utf-8")
    st.download_button(f"⬇ Download CSV", data=csv,
                       file_name=f"{title.replace(' ', '_')}.csv", mime="text/csv")

# Show class timetables
if st.session_state.timetables:
    for cls, table in st.session_state.timetables.items():
        render_styled_table(table, f"📖 Timetable for {cls}")

# ---------------------- Teacher Search ----------------------
st.subheader("🔍 Search Teacher Schedule")
teacher_name = st.text_input("Enter teacher name to search:")

if teacher_name and st.session_state.timetables:
    teacher_table = pd.DataFrame([[{"text": "", "type": "free"} for _ in PERIODS] for _ in DAYS],
                                 index=DAYS, columns=PERIODS)
    for cls, table in st.session_state.timetables.items():
        for day_idx, day in enumerate(DAYS):
            for period_idx, period in enumerate(PERIODS):
                cell = table.iat[day_idx, period_idx]
                if teacher_name.lower() in cell["text"].lower():
                    teacher_table.iat[day_idx, period_idx] = {"text": f"{cell['text']} ({cls})", "type": cell["type"]}
    render_styled_table(teacher_table, f"Schedule for {teacher_name}")