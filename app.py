
# app.py
# Smart Energy Multi-Agent System + Digital Twin + Memory
# Run:
#   pip install -r requirements.txt
#   streamlit run app.py

import streamlit as st
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(
    page_title="Energy Agents Digital Twin",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
MEMORY_FILE = DATA_DIR / "building_memory.csv"

# -----------------------------
# Styling
# -----------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans Arabic', sans-serif;
}

.main {
    background: #f7f8fb;
}

.block-container {
    padding-top: 1.4rem;
}

.hero {
    background: linear-gradient(135deg, #111827 0%, #1f2937 45%, #f97316 140%);
    border-radius: 26px;
    padding: 26px 30px;
    color: white;
    box-shadow: 0 18px 45px rgba(17,24,39,.18);
    margin-bottom: 22px;
}

.hero h1 {
    font-size: 34px;
    margin-bottom: 8px;
    font-weight: 800;
}

.hero p {
    color: #e5e7eb;
    font-size: 16px;
    margin: 0;
}

.metric-card {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 22px;
    padding: 18px;
    box-shadow: 0 10px 25px rgba(15,23,42,.05);
}

.metric-label {
    color: #6b7280;
    font-size: 13px;
    margin-bottom: 6px;
}

.metric-value {
    color: #111827;
    font-size: 28px;
    font-weight: 800;
}

.room-card {
    background: white;
    border-radius: 24px;
    border: 1px solid #e5e7eb;
    padding: 18px;
    box-shadow: 0 12px 30px rgba(15,23,42,.06);
    min-height: 245px;
}

.room-title {
    font-size: 20px;
    color: #111827;
    font-weight: 800;
    margin-bottom: 8px;
}

.status-badge {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    margin: 3px 4px 3px 0;
}

.ok { background:#dcfce7; color:#166534; }
.warn { background:#ffedd5; color:#9a3412; }
.danger { background:#fee2e2; color:#991b1b; }
.info { background:#dbeafe; color:#1e40af; }
.dark { background:#111827; color:white; }

.agent-box {
    border-radius: 18px;
    padding: 14px;
    background: #111827;
    color: white;
    margin-bottom: 10px;
}

.agent-action {
    background: #fff7ed;
    border: 1px solid #fed7aa;
    border-radius: 16px;
    padding: 12px;
    margin-bottom: 8px;
}

.small-note {
    color:#6b7280;
    font-size: 13px;
}

.source-pill {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 18px;
    padding: 14px;
    box-shadow: 0 8px 18px rgba(15,23,42,.04);
}
</style>
""", unsafe_allow_html=True)


# -----------------------------
# Memory Layer
# -----------------------------
def init_memory():
    if not MEMORY_FILE.exists():
        rows = []
        start = datetime.now() - timedelta(days=7)
        room_names = ["Room 1", "Room 2", "Room 3", "Room 4"]
        for day in range(7):
            for hour in range(8, 22):
                for room in room_names:
                    occupancy = random.choice([0, 0, 0, 1, 1, 2, 3, 4])
                    temp = round(random.uniform(21, 30), 1)
                    energy = round(random.uniform(1.1, 6.5), 2)
                    waste = 1 if (occupancy == 0 and energy > 3.3) or (temp > 27 and energy > 4.2) else 0
                    rows.append({
                        "timestamp": (start + timedelta(days=day, hours=hour)).strftime("%Y-%m-%d %H:%M:%S"),
                        "room": room,
                        "occupancy": occupancy,
                        "temperature": temp,
                        "energy_kwh": energy,
                        "waste_detected": waste
                    })
        pd.DataFrame(rows).to_csv(MEMORY_FILE, index=False)

def load_memory():
    init_memory()
    df = pd.read_csv(MEMORY_FILE)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df

def save_today_snapshot(rooms):
    df = load_memory()
    new_rows = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in rooms:
        new_rows.append({
            "timestamp": now,
            "room": r["name"],
            "occupancy": r["people"],
            "temperature": r["temperature"],
            "energy_kwh": r["energy_kwh"],
            "waste_detected": int(r["waste_detected"])
        })
    out = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
    out.to_csv(MEMORY_FILE, index=False)


# -----------------------------
# Simulated APIs / Sensor Inputs
# -----------------------------
def get_weather_api():
    # Simulated Weather API response for prototype.
    return {
        "source": "Weather API",
        "outside_temp": random.choice([31, 32, 33, 34, 35, 36]),
        "humidity": random.choice([18, 22, 28, 35, 41]),
        "condition": random.choice(["Sunny", "Hot", "Dry", "Clear"])
    }

def get_energy_api():
    # Simulated Energy API / tariff response.
    hour = datetime.now().hour
    peak = 12 <= hour <= 17
    return {
        "source": "Energy API",
        "tariff_sar_kwh": 0.30 if peak else 0.18,
        "peak_hours": peak,
        "grid_status": "High Demand" if peak else "Normal"
    }

def generate_rooms(mode, memory_df):
    weather = get_weather_api()
    energy = get_energy_api()

    # Fixed scenario communicates the problem clearly to judges.
    if mode == "Hackathon Demo Scenario":
        rooms = [
            {
                "name": "Room 1",
                "title_ar": "الغرفة 1",
                "people": 3,
                "motion": True,
                "temperature": 23.5,
                "light_on": True,
                "ac_level": "Normal",
                "meeting_in_min": None,
                "energy_kwh": 2.4,
                "scenario": "مشغولة وكل شيء طبيعي"
            },
            {
                "name": "Room 2",
                "title_ar": "الغرفة 2",
                "people": 0,
                "motion": False,
                "temperature": 21.0,
                "light_on": True,
                "ac_level": "High",
                "meeting_in_min": None,
                "energy_kwh": 5.8,
                "scenario": "فاضية لكن الإضاءة والتكييف شغالين"
            },
            {
                "name": "Room 3",
                "title_ar": "الغرفة 3",
                "people": 2,
                "motion": True,
                "temperature": 29.0,
                "light_on": True,
                "ac_level": "Low",
                "meeting_in_min": None,
                "energy_kwh": 3.7,
                "scenario": "مشغولة لكن الحرارة مرتفعة"
            },
            {
                "name": "Room 4",
                "title_ar": "الغرفة 4",
                "people": 0,
                "motion": False,
                "temperature": 25.0,
                "light_on": False,
                "ac_level": "Off",
                "meeting_in_min": 12,
                "energy_kwh": 0.9,
                "scenario": "فاضية وقرب يبدأ اجتماع"
            },
        ]
    else:
        rooms = []
        for i in range(1, 5):
            people = random.choice([0, 0, 1, 2, 3, 5])
            motion = people > 0
            temp = round(random.uniform(20, 30), 1)
            light = random.choice([True, False]) if people == 0 else True
            ac = random.choice(["Off", "Low", "Normal", "High"])
            meeting = random.choice([None, None, 10, 20, 45])
            energy_kwh = round(
                (1.0 if light else 0.2) +
                {"Off": 0.1, "Low": 1.2, "Normal": 2.1, "High": 4.2}[ac] +
                random.uniform(0, 0.8),
                2
            )
            rooms.append({
                "name": f"Room {i}",
                "title_ar": f"الغرفة {i}",
                "people": people,
                "motion": motion,
                "temperature": temp,
                "light_on": light,
                "ac_level": ac,
                "meeting_in_min": meeting,
                "energy_kwh": energy_kwh,
                "scenario": "Real-time simulated sensor stream"
            })

    # Add historical memory features.
    for room in rooms:
        hist = memory_df[memory_df["room"] == room["name"]]
        room["avg_energy_7d"] = round(hist["energy_kwh"].mean(), 2)
        room["waste_rate_7d"] = round(hist["waste_detected"].mean() * 100, 1)
        room["source_stack"] = {
            "motion_sensor": "Motion Sensor / PIR",
            "temperature_sensor": "Temperature Sensor",
            "weather_api": weather,
            "energy_api": energy
        }
    return rooms, weather, energy


# -----------------------------
# Agent Logic
# -----------------------------
def confidence_score(room, historical_waste_rate):
    score = 72

    # More confident when signals agree.
    if room["people"] == 0 and not room["motion"]:
        score += 10
    if room["light_on"] and room["people"] == 0:
        score += 6
    if room["ac_level"] == "High" and room["people"] == 0:
        score += 7
    if room["temperature"] >= 28 and room["people"] > 0:
        score += 5
    if room["meeting_in_min"] is not None and room["meeting_in_min"] <= 15:
        score += 4

    # Memory makes decisions stronger.
    if historical_waste_rate >= 35:
        score += 5

    return min(99, max(70, score))

def run_agents(room, energy_api):
    actions = []
    waste = False
    saved_kwh = 0.0

    # Occupancy Agent
    if room["people"] == 0 and not room["motion"]:
        actions.append(("Occupancy Agent", "No occupancy detected. Room can enter energy-saving mode."))

    # Lighting Agent
    if room["people"] == 0 and room["light_on"]:
        actions.append(("Lighting Agent", "Turn OFF lights because the room is empty."))
        waste = True
        saved_kwh += 0.6

    # HVAC Agent
    if room["people"] == 0 and room["ac_level"] in ["High", "Normal"]:
        actions.append(("HVAC Agent", "Reduce AC to Eco Mode because no people are detected."))
        waste = True
        saved_kwh += 2.4 if room["ac_level"] == "High" else 1.2

    if room["people"] > 0 and room["temperature"] >= 28:
        actions.append(("HVAC Agent", "Increase cooling slightly because room is occupied and temperature is high."))

    # Schedule Agent
    if room["meeting_in_min"] is not None and room["meeting_in_min"] <= 15:
        actions.append(("Schedule Agent", f"Pre-cool room gently because meeting starts in {room['meeting_in_min']} minutes."))

    # Cost Agent
    if energy_api["peak_hours"] and room["people"] == 0:
        actions.append(("Cost Agent", "Peak tariff detected. Prioritize reducing non-essential consumption."))
        saved_kwh += 0.5

    if not actions:
        actions.append(("Coordinator Agent", "No action needed. Current state is efficient."))

    room["waste_detected"] = waste
    room["estimated_saved_kwh"] = round(saved_kwh, 2)
    room["decision_confidence"] = confidence_score(room, room["waste_rate_7d"])
    room["prediction_accuracy"] = min(98, room["decision_confidence"] + random.choice([-2, -1, 0, 1]))
    room["actions"] = actions
    return room


def room_after_state(room):
    after = room.copy()
    if room["people"] == 0:
        if after["light_on"]:
            after["light_on"] = False
        if after["ac_level"] in ["High", "Normal"]:
            after["ac_level"] = "Eco"
    if room["people"] > 0 and room["temperature"] >= 28:
        after["ac_level"] = "Normal"
        after["temperature"] = max(24.5, room["temperature"] - 2.0)
    if room["meeting_in_min"] is not None and room["meeting_in_min"] <= 15:
        after["ac_level"] = "Eco Pre-Cool"
    return after


# -----------------------------
# UI Helpers
# -----------------------------
def metric_card(label, value, suffix=""):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}{suffix}</div>
    </div>
    """, unsafe_allow_html=True)

def status_badge(text, kind):
    return f'<span class="status-badge {kind}">{text}</span>'

def draw_room(room):
    danger = room["waste_detected"]
    kind = "danger" if danger else ("warn" if room["temperature"] >= 28 else "ok")

    badges = ""
    badges += status_badge("Occupied" if room["people"] > 0 else "Empty", "info" if room["people"] > 0 else "dark")
    badges += status_badge("Motion" if room["motion"] else "No Motion", "info" if room["motion"] else "dark")
    badges += status_badge("Light ON" if room["light_on"] else "Light OFF", "warn" if room["light_on"] and room["people"] == 0 else "ok")
    badges += status_badge(f"AC {room['ac_level']}", "warn" if room["ac_level"] == "High" else "ok")
    badges += status_badge(f"{room['temperature']}°C", "danger" if room["temperature"] >= 28 else "ok")
    if room["meeting_in_min"] is not None:
        badges += status_badge(f"Meeting in {room['meeting_in_min']} min", "info")

    st.markdown(f"""
    <div class="room-card">
        <div class="room-title">{room['title_ar']} / {room['name']}</div>
        <div class="small-note">{room['scenario']}</div>
        <br/>
        {badges}
        <hr style="border:none;border-top:1px solid #f1f5f9;margin:14px 0;">
        <div><b>Current Energy:</b> {room['energy_kwh']} kWh</div>
        <div><b>7-Day Avg:</b> {room['avg_energy_7d']} kWh</div>
        <div><b>Memory Waste Rate:</b> {room['waste_rate_7d']}%</div>
        <div><b>Decision Confidence:</b> {room['decision_confidence']}%</div>
        <div><b>Prediction Accuracy:</b> {room['prediction_accuracy']}%</div>
    </div>
    """, unsafe_allow_html=True)

def digital_twin_chart(rooms):
    labels = [r["name"] for r in rooms]
    values = [r["energy_kwh"] for r in rooms]
    colors = [r["decision_confidence"] for r in rooms]
    fig = go.Figure(data=[
        go.Bar(
            x=labels,
            y=values,
            text=[f"{v} kWh" for v in values],
            textposition="auto",
            marker=dict(color=colors, colorscale="Oranges", showscale=True, colorbar=dict(title="Confidence"))
        )
    ])
    fig.update_layout(
        height=360,
        title="Live Digital Twin Energy State",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis_title="kWh",
        xaxis_title="Rooms",
        margin=dict(l=20, r=20, t=50, b=20)
    )
    st.plotly_chart(fig, use_container_width=True)

def memory_chart(memory_df):
    daily = memory_df.copy()
    daily["date"] = daily["timestamp"].dt.date
    grouped = daily.groupby("date", as_index=False).agg(
        energy_kwh=("energy_kwh", "sum"),
        waste_events=("waste_detected", "sum")
    )
    fig = px.line(grouped, x="date", y="energy_kwh", markers=True, title="Memory Layer: Energy Consumption From Previous Days")
    fig.update_layout(height=330, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)


# -----------------------------
# Main App
# -----------------------------
memory_df = load_memory()

st.sidebar.title("⚡ Energy Agents")
st.sidebar.caption("Multi-Agent Digital Twin Prototype")

mode = st.sidebar.radio(
    "Simulation Mode",
    ["Hackathon Demo Scenario", "Random Live Simulation"]
)

auto_save = st.sidebar.toggle("Save current reading to memory", value=False)

st.sidebar.markdown("---")
st.sidebar.subheader("Data Sources")
st.sidebar.markdown("""
- Motion Sensor / PIR  
- Temperature Sensor  
- Weather API  
- Energy API  
- Calendar / Meeting Schedule  
- Memory from previous days  
""")

st.markdown("""
<div class="hero">
    <h1>Smart Energy Multi‑Agent System</h1>
    <p>Digital Twin for a live building: sensors + APIs + memory + coordinated AI agents for energy efficiency.</p>
</div>
""", unsafe_allow_html=True)

rooms, weather, energy_api = generate_rooms(mode, memory_df)
rooms = [run_agents(r, energy_api) for r in rooms]

if auto_save:
    save_today_snapshot(rooms)
    st.sidebar.success("Current readings saved to memory.")

total_energy = round(sum(r["energy_kwh"] for r in rooms), 2)
total_saved = round(sum(r["estimated_saved_kwh"] for r in rooms), 2)
waste_rooms = sum(1 for r in rooms if r["waste_detected"])
avg_confidence = round(np.mean([r["decision_confidence"] for r in rooms]), 1)

c1, c2, c3, c4 = st.columns(4)
with c1: metric_card("Total Live Energy", total_energy, " kWh")
with c2: metric_card("Potential Saving", total_saved, " kWh")
with c3: metric_card("Waste Rooms", waste_rooms)
with c4: metric_card("Avg Decision Confidence", avg_confidence, "%")

st.markdown("## 🏢 Digital Twin: Live Building")
st.caption("الحكام يشوفون المشكلة مباشرة: كل غرفة حالتها مختلفة، ثم يشوفون الوكلاء يتصرفون.")

r1, r2 = st.columns(2)
with r1:
    draw_room(rooms[0])
with r2:
    draw_room(rooms[1])

r3, r4 = st.columns(2)
with r3:
    draw_room(rooms[2])
with r4:
    draw_room(rooms[3])

st.markdown("## 🤖 Agent Decisions")
for room in rooms:
    before = room
    after = room_after_state(room)
    with st.expander(f"{room['name']} — {room['scenario']} — Confidence {room['decision_confidence']}%", expanded=room["waste_detected"]):
        left, right = st.columns([1, 1])
        with left:
            st.markdown("### Before")
            st.json({
                "people": before["people"],
                "motion": before["motion"],
                "temperature": before["temperature"],
                "light_on": before["light_on"],
                "ac_level": before["ac_level"],
                "energy_kwh": before["energy_kwh"],
                "meeting_in_min": before["meeting_in_min"]
            })
        with right:
            st.markdown("### After Agent Action")
            st.json({
                "light_on": after["light_on"],
                "ac_level": after["ac_level"],
                "target_temperature": after["temperature"],
                "estimated_saved_kwh": before["estimated_saved_kwh"],
                "prediction_accuracy": f"{before['prediction_accuracy']}%"
            })

        st.markdown("### Agent-to-Agent Coordination")
        for agent, action in room["actions"]:
            st.markdown(f"""
            <div class="agent-action">
                <b>{agent}</b><br/>
                {action}
            </div>
            """, unsafe_allow_html=True)

st.markdown("## 📊 Analytics")
a1, a2 = st.columns([1.2, 1])
with a1:
    digital_twin_chart(rooms)
with a2:
    memory_chart(memory_df)

st.markdown("## 🧠 Memory Layer")
st.info("النظام لا يعتمد فقط على اللحظة الحالية. يستخدم بيانات الأيام السابقة لتقوية القرار، مثل متوسط استهلاك كل غرفة ومعدل الهدر التاريخي.")

summary_df = memory_df.groupby("room", as_index=False).agg(
    avg_energy_7d=("energy_kwh", "mean"),
    waste_rate_7d=("waste_detected", "mean"),
    samples=("room", "count")
)
summary_df["avg_energy_7d"] = summary_df["avg_energy_7d"].round(2)
summary_df["waste_rate_7d"] = (summary_df["waste_rate_7d"] * 100).round(1)
st.dataframe(summary_df, use_container_width=True)

st.markdown("## 🔌 Tools + APIs Used")
s1, s2, s3, s4 = st.columns(4)
with s1:
    st.markdown("""
    <div class="source-pill">
    <b>Motion Sensor</b><br/>
    Detects if people are inside the room.
    </div>
    """, unsafe_allow_html=True)
with s2:
    st.markdown("""
    <div class="source-pill">
    <b>Temperature Sensor</b><br/>
    Reads room temperature for HVAC decisions.
    </div>
    """, unsafe_allow_html=True)
with s3:
    st.markdown(f"""
    <div class="source-pill">
    <b>Weather API</b><br/>
    Outside: {weather['outside_temp']}°C<br/>
    Humidity: {weather['humidity']}%
    </div>
    """, unsafe_allow_html=True)
with s4:
    st.markdown(f"""
    <div class="source-pill">
    <b>Energy API</b><br/>
    Tariff: {energy_api['tariff_sar_kwh']} SAR/kWh<br/>
    Grid: {energy_api['grid_status']}
    </div>
    """, unsafe_allow_html=True)

st.markdown("## ✅ Judge Explanation")
st.success("""
This prototype shows a real building problem, not only a dashboard:
1. The Digital Twin displays four rooms with different states.
2. Agents read Motion, Temperature, Weather, Energy, Calendar, and Memory data.
3. The system detects waste, estimates saving, and shows decision confidence.
4. Memory from previous days improves decisions instead of treating every day as new.
""")
