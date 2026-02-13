# -*- coding: utf-8 -*-
import streamlit as st
import requests
import random
import time
import threading
from streamlit_server_state import server_state, server_state_lock, server_state_synchronizer

# הגדרות
st.set_page_config(page_title="טריוויה עם חברים - חדרים", layout="wide")

CATEGORIES = {
    9: "ידע כללי",
    10: "ספרים", 11: "סרטים", 12: "מוזיקה", 15: "משחקי וידאו",
    17: "מדע וטבע", 23: "היסטוריה", 22: "גיאוגרפיה", 21: "ספורט",
    # אפשר להוסיף עוד
}

def get_room_state(room_code):
    key = f"trivia_room_{room_code}"
    if key not in server_state:
        with server_state_lock[key]:
            if key not in server_state:  # double-checked locking
                server_state[key] = {
                    "players": {},                  # {name: score}
                    "current_question": None,
                    "answers": {},                  # {name: (answer, timestamp)}
                    "timer_end": None,
                    "question_count": 0,
                    "game_started": False,
                    "game_over": False,
                    "host": None,
                    "category_id": 9,
                    "total_questions": 10,
                    "time_per_question": 20,
                    "max_players": 8,
                }
    return server_state[key]

# ------------------ ממשק ------------------
st.title("🎉 טריוויה עם חברים - גרסת חדרים 🎉")

room_code = st.text_input("הכנס קוד חדר (או המצא חדש)", value="חדר123", max_chars=20).strip()

if not room_code:
    st.warning("חייב להכניס קוד חדר!")
    st.stop()

room = get_room_state(room_code)

player_name = st.text_input("שם השחקן שלך", key=f"player_{room_code}").strip()

if player_name:
    if player_name not in room["players"]:
        if len(room["players"]) >= room["max_players"]:
            st.error("החדר מלא!")
        else:
            with server_state_lock[f"trivia_room_{room_code}"]:
                room["players"][player_name] = 0
                if not room["host"]:
                    room["host"] = player_name
            st.success(f"הצטרפת כ-{player_name}!")
            server_state_synchronizer.request_rerun()   # מעדכן את כולם
    else:
        st.info(f"כבר מחובר כ-{player_name}")

# תצוגת שחקנים
st.subheader("שחקנים בחדר")
with st.container(border=True):
    for name, score in sorted(room["players"].items(), key=lambda x: x[1], reverse=True):
        emoji = "👑 " if name == room["host"] else ""
        st.write(f"{emoji}{name}: {score} נקודות")

# הגדרות (רק למארח)
if player_name == room["host"] and not room["game_started"]:
    st.subheader("הגדרות (מארח בלבד)")
    cat_name = st.selectbox("נושא", list(CATEGORIES.values()), key="cat_select")
    room["category_id"] = [k for k,v in CATEGORIES.items() if v == cat_name][0]
    
    room["total_questions"] = st.slider("כמות שאלות", 3, 30, room["total_questions"])
    room["time_per_question"] = st.slider("זמן לשאלה (שניות)", 10, 60, room["time_per_question"])
    room["max_players"] = st.number_input("מקס שחקנים", 2, 12, room["max_players"])

    if st.button("התחל משחק!", type="primary"):
        with server_state_lock[f"trivia_room_{room_code}"]:
            room["game_started"] = True
            room["current_question"] = fetch_question(room["category_id"])
            room["timer_end"] = time.time() + room["time_per_question"]
            room["question_count"] = 0
            room["answers"] = {}
            room["game_over"] = False
        threading.Thread(target=room_timer, args=(room_code,)).start()
        server_state_synchronizer.request_rerun()

# פונקציה להבאת שאלה (כמו קודם)
def fetch_question(cat_id):
    url = f"https://opentdb.com/api.php?amount=1&category={cat_id}&type=multiple"
    try:
        r = requests.get(url, timeout=5).json()
        if r["response_code"] == 0:
            q = r["results"][0]
            opts = [q["correct_answer"]] + q["incorrect_answers"]
            random.shuffle(opts)
            return {"question": q["question"], "correct": q["correct_answer"], "options": opts}
    except:
        pass
    return {"question": "שגיאה בהבאת שאלה", "correct": "טעות", "options": ["א", "ב", "ג"]}

# טיימר רקע
def room_timer(room_code):
    room_key = f"trivia_room_{room_code}"
    time.sleep(room["time_per_question"] + 1)  # +1 לביטחון
    with server_state_lock[room_key]:
        room = server_state[room_key]
        if not room["game_over"] and room["game_started"]:
            calculate_scores(room)
            room["question_count"] += 1
            room["answers"] = {}
            if room["question_count"] >= room["total_questions"]:
                room["game_over"] = True
            else:
                room["current_question"] = fetch_question(room["category_id"])
                room["timer_end"] = time.time() + room["time_per_question"]
                threading.Thread(target=room_timer, args=(room_code,)).start()
    server_state_synchronizer.request_rerun()

def calculate_scores(room):
    correct = room["current_question"]["correct"]
    correct_list = sorted(
        [(p, t) for p, (a, t) in room["answers"].items() if a == correct],
        key=lambda x: x[1]
    )
    points = [1000, 950, 900, 850, 800, 750, 700, 650][:len(correct_list)]
    for (name, _), pt in zip(correct_list, points):
        room["players"][name] = room["players"].get(name, 0) + pt

# המשחק עצמו
if room["game_started"] and not room["game_over"]:
    q = room["current_question"]
    st.markdown(f"**שאלה {room['question_count']+1} / {room['total_questions']}:** {q['question']}")

    remaining = max(0, room["timer_end"] - time.time())
    st.progress(remaining / room["time_per_question"])
    st.caption(f"זמן נותר: {int(remaining)} שניות")

    if player_name and player_name not in room["answers"]:
        choice = st.radio("בחר:", q["options"], key=f"q_{room['question_count']}_{player_name}")
        if st.button("שלח תשובה"):
            with server_state_lock[f"trivia_room_{room_code}"]:
                room["answers"][player_name] = (choice, time.time())
            st.success("נשלח! מחכה לסיום הזמן...")
            server_state_synchronizer.request_rerun()

    st.info("רפרש את הדף אם לא רואים עדכונים (או המתן 2-3 שניות)")

    if player_name == room["host"]:
        if st.button("סיים שאלה עכשיו (מארח)"):
            with server_state_lock[f"trivia_room_{room_code}"]:
                calculate_scores(room)
                room["question_count"] += 1
                room["answers"] = {}
                if room["question_count"] >= room["total_questions"]:
                    room["game_over"] = True
                else:
                    room["current_question"] = fetch_question(room["category_id"])
                    room["timer_end"] = time.time() + room["time_per_question"]
                    threading.Thread(target=room_timer, args=(room_code,)).start()
            server_state_synchronizer.request_rerun()

elif room["game_over"]:
    st.balloons()
    st.subheader("🏆 המשחק נגמר!")
    sorted_players = sorted(room["players"].items(), key=lambda x: x[1], reverse=True)
    for i, (name, score) in enumerate(sorted_players, 1):
        st.write(f"{i}. {name} – {score} נקודות")

    if player_name == room["host"]:
        if st.button("אפס חדר ומשחק חדש"):
            with server_state_lock[f"trivia_room_{room_code}"]:
                server_state.pop(f"trivia_room_{room_code}", None)
            st.rerun()

st.caption("טיפ: שלחו את הקישור + אותו קוד חדר לחברים. כולם צריכים להיות באותו חדר.")
st.caption("הערה: העדכונים לא תמיד מיידיים – רפרשו ידנית אם צריך.")
