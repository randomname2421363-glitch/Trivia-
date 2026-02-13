# -*- coding: utf-8 -*-
import streamlit as st
import requests
import random
import time

st.set_page_config(page_title="טריוויה אחד נגד השני", layout="wide")

CATEGORIES = {9: "ידע כללי", 11: "סרטים", 12: "מוזיקה", 15: "משחקי וידאו", 17: "מדע", 23: "היסטוריה"}

if "players" not in st.session_state:
    st.session_state.players = {}
if "current_question" not in st.session_state:
    st.session_state.current_question = None
if "question_count" not in st.session_state:
    st.session_state.question_count = 0

st.title("טריוויה – אחד נגד השני! ⚔️")

# הוספת שחקנים (המארח מוסיף)
new_player = st.text_input("הוסף שחקן (המארח עושה את זה)")
if st.button("הוסף שחקן") and new_player and new_player not in st.session_state.players:
    st.session_state.players[new_player] = 0
    st.rerun()

st.subheader("שחקנים וניקוד נוכחי")
for name, score in st.session_state.players.items():
    st.write(f"**{name}**: {score} נקודות")

# הגדרות
cat_name = st.selectbox("נושא", list(CATEGORIES.values()))
cat_id = [k for k,v in CATEGORIES.items() if v == cat_name][0]
num_q = st.slider("כמות שאלות", 5, 20, 10)
time_limit = st.slider("זמן max לשאלה (שניות)", 10, 60, 20)

def fetch_q():
    url = f"https://opentdb.com/api.php?amount=1&category={cat_id}&type=multiple"
    r = requests.get(url).json()
    if r["response_code"] == 0:
        q = r["results"][0]
        opts = [q["correct_answer"]] + q["incorrect_answers"]
        random.shuffle(opts)
        return {"q": q["question"], "correct": q["correct_answer"], "opts": opts}
    return None

if st.button("התחל / שאלה הבאה"):
    st.session_state.current_question = fetch_q()
    st.session_state.question_count += 1
    st.session_state.start_time = time.time()
    st.rerun()

if st.session_state.current_question:
    q = st.session_state.current_question
    st.markdown(f"**שאלה {st.session_state.question_count}/{num_q}:** {q['q']}")

    remaining = max(0, time_limit - (time.time() - st.session_state.start_time))
    st.progress(remaining / time_limit)
    st.caption(f"זמן נותר: {int(remaining)} שניות")

    if remaining <= 0:
        st.error("זמן נגמר!")
        st.session_state.current_question = None
        st.rerun()

    # המארח בוחר מי ענה נכון
    winner = st.selectbox("מי ענה נכון ראשון? (או אף אחד)", ["אף אחד"] + list(st.session_state.players.keys()))
    if st.button("אשר ניקוד"):
        if winner != "אף אחד":
            st.session_state.players[winner] += 1000 - (len(st.session_state.players) * 50)  # דוגמה: 1000 - קנס קטן
        st.session_state.current_question = None
        st.rerun()

if st.session_state.question_count >= num_q or st.button("סיים משחק"):
    st.balloons()
    st.subheader("🏆 מנצחים!")
    sorted_p = sorted(st.session_state.players.items(), key=lambda x: x[1], reverse=True)
    for i, (name, sc) in enumerate(sorted_p, 1):
        st.write(f"{i}. {name} – {sc} נקודות")

    if st.button("אפס הכל ומשחק חדש"):
        st.session_state.clear()
        st.rerun()
