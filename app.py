import streamlit as st
import requests
import random
import time
import threading  # להוספת טיימר אמיתי יותר

# ------------------ הגדרות גלובליות ------------------
st.set_page_config(page_title="טריוויה עם חברים", layout="wide", initial_sidebar_state="expanded")

# רשימת נושאים מורחבת (כמו בקוד המקורי)
CATEGORIES = {
    9: "ידע כללי",
    10: "בידור: ספרים",
    11: "בידור: סרטים",
    12: "בידור: מוזיקה",
    13: "בידור: מחזות זמר ותיאטרון",
    14: "בידור: טלוויזיה",
    15: "בידור: משחקי וידאו",
    16: "בידור: משחקי לוח",
    17: "מדע וטבע",
    18: "מדע: מחשבים",
    19: "מדע: מתמטיקה",
    20: "מיתולוגיה",
    21: "ספורט",
    22: "גיאוגרפיה",
    23: "היסטוריה",
    24: "פוליטיקה",
    25: "אמנות",
    26: "סלבריטאים",
    27: "בעלי חיים",
    28: "רכבים",
    29: "בידור: קומיקס",
    30: "גאדג'טים",
    31: "בידור: אנימה ומנגה יפנית",
    32: "בידור: קריקטורות ואנימציה"
}

# ------------------ Session State (שמירת מצב המשחק) ------------------
if "game_started" not in st.session_state:
    st.session_state.game_started = False
    st.session_state.players = {}  # {player_name: score}
    st.session_state.current_question = None
    st.session_state.answers = {}  # {player_name: (answer, timestamp)}
    st.session_state.timer_end = None
    st.session_state.question_count = 0
    st.session_state.total_questions = 10
    st.session_state.time_per_question = 20
    st.session_state.max_players = 8
    st.session_state.category_id = 9
    st.session_state.host_name = None
    st.session_state.game_over = False
    st.session_state.answer_submitted = {}  # {player_name: bool}

# ------------------ פונקציות עזר ------------------
def fetch_question(category_id):
    """מביא שאלה חדשה מה-API"""
    url = f"https://opentdb.com/api.php?amount=1&category={category_id}&type=multiple"
    resp = requests.get(url).json()
    if resp["response_code"] == 0:
        q = resp["results"][0]
        answers = [q["correct_answer"]] + q["incorrect_answers"]
        random.shuffle(answers)
        return {
            "question": q["question"],
            "correct": q["correct_answer"],
            "options": answers
        }
    return None

def calculate_scores():
    """מחשב ניקוד לפי סדר תשובות נכונות"""
    correct_answers = sorted(
        [(name, data[1]) for name, data in st.session_state.answers.items() if data[0] == st.session_state.current_question["correct"]],
        key=lambda x: x[1]  # מיון לפי זמן
    )
    points = [1000, 950, 900, 850, 800, 750, 700, 650]  # עד 8 שחקנים
    for idx, (name, _) in enumerate(correct_answers):
        if idx < len(points):
            st.session_state.players[name] += points[idx]
        else:
            st.session_state.players[name] += 500  # בונוס מינימלי

def start_timer():
    """טיימר רקע - מחכה זמן ומעדכן"""
    time.sleep(st.session_state.time_per_question)
    if not st.session_state.game_over:
        process_question_end()

def process_question_end():
    """טיפול בסיום שאלה: חישוב ניקוד, מעבר לשאלה הבאה"""
    calculate_scores()
    st.session_state.question_count += 1
    st.session_state.answers = {}
    st.session_state.answer_submitted = {}
    if st.session_state.question_count >= st.session_state.total_questions:
        st.session_state.game_over = True
    else:
        st.session_state.current_question = fetch_question(st.session_state.category_id)
        st.session_state.timer_end = time.time() + st.session_state.time_per_question
        threading.Thread(target=start_timer).start()  # הפעלת טיימר חדש
    st.rerun()

# ------------------ סיידבר להגדרות ------------------
with st.sidebar:
    st.title("הגדרות")
    if not st.session_state.game_started:
        selected_cat = st.selectbox("בחר נושא", list(CATEGORIES.values()))
        st.session_state.category_id = [k for k, v in CATEGORIES.items() if v == selected_cat][0]

        st.session_state.total_questions = st.slider("כמות שאלות", 3, 50, 10)
        st.session_state.time_per_question = st.slider("זמן לשאלה (שניות)", 10, 120, 20)
        st.session_state.max_players = st.number_input("מקסימום שחקנים", 2, 12, 8)

# ------------------ ממשק ראשי ------------------
st.title("🎉 טריוויה עם חברים 🎉")

player_name = st.text_input("הכנס את שמך כדי להצטרף/לשחק", key="player_name_input")

if player_name:
    if player_name not in st.session_state.players:
        if len(st.session_state.players) < st.session_state.max_players:
            st.session_state.players[player_name] = 0
            if not st.session_state.host_name:
                st.session_state.host_name = player_name  # הראשון הוא המארח
            st.success(f"ברוך הבא, {player_name}!")
        else:
            st.error("המשחק מלא! מקסימום שחקנים הגיע.")
    else:
        st.info(f"אתה כבר בפנים, {player_name}!")

# תצוגת שחקנים וניקוד
st.subheader("שחקנים במשחק")
player_list = list(st.session_state.players.items())
if player_list:
    for name, score in sorted(player_list, key=lambda x: x[1], reverse=True):
        st.write(f"{name}: {score} נקודות")
else:
    st.write("אין שחקנים עדיין...")

if not st.session_state.game_started:
    st.subheader("מחכה להתחלה...")
    if player_name == st.session_state.host_name:
        if st.button("התחל משחק!", type="primary"):
            if len(st.session_state.players) >= 2:
                st.session_state.game_started = True
                st.session_state.current_question = fetch_question(st.session_state.category_id)
                st.session_state.timer_end = time.time() + st.session_state.time_per_question
                threading.Thread(target=start_timer).start()
                st.rerun()
            else:
                st.error("צריך לפחות 2 שחקנים כדי להתחיל!")
else:
    # משחק רץ
    if st.session_state.game_over:
        st.balloons()
        st.subheader("המשחק הסתיים! 🏆")
        winners = sorted(st.session_state.players.items(), key=lambda x: x[1], reverse=True)
        st.write("דירוג סופי:")
        for idx, (name, score) in enumerate(winners, 1):
            st.write(f"{idx}. {name}: {score} נקודות")
        
        if player_name == st.session_state.host_name:
            if st.button("משחק חדש?"):
                st.session_state.game_started = False
                st.session_state.game_over = False
                st.session_state.players = {}
                st.session_state.question_count = 0
                st.rerun()
    else:
        q = st.session_state.current_question
        st.markdown(f"**שאלה {st.session_state.question_count + 1}/{st.session_state.total_questions}:** {q['question']}")

        # טיימר
        remaining = max(0, st.session_state.timer_end - time.time())
        st.progress(remaining / st.session_state.time_per_question)
        st.caption(f"זמן נותר: {int(remaining)} שניות")

        # בחירת תשובה
        if player_name and not st.session_state.answer_submitted.get(player_name, False):
            chosen = st.radio("בחר תשובה:", q["options"], key=f"answer_radio_{st.session_state.question_count}")
            if st.button("שלח תשובה!"):
                timestamp = time.time()
                st.session_state.answers[player_name] = (chosen, timestamp)
                st.session_state.answer_submitted[player_name] = True
                st.success("תשובה נשלחה! מחכה לסיום הזמן...")
                st.rerun()
        else:
            st.info("כבר שלחת תשובה או לא רשום.")

        # למארח: אפשרות לסיים מוקדם
        if player_name == st.session_state.host_name:
            if st.button("סיים שאלה מוקדם (מארח בלבד)"):
                process_question_end()

# הערות: 
# - כדי לשתף: פרסם ב-Streamlit Cloud (כמו שהסברתי קודם)
# - multiplayer: Streamlit משתמש ב-rerun כדי לעדכן, אז כולם צריכים לרפרש ידנית או להשתמש ב-st.rerun אוטומטי (אפשר להוסיף לולאת sleep + rerun אבל זה לא מומלץ)
# - לשיפור real-time: שקול להשתמש ב-Streamlit + Redis או לעבור ל-Anvil/ NiceGUI
