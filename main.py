"""
हमारी आवाज़, हमारे अधिकार — MGNREGA डैशबोर्ड (Ultimate Hindi Visual Version)
--------------------------------------------------------------------------
- लोकल JSON डेटा (data.json) से जानकारी दिखाता है
- Heatmap + Pie Chart + Bar Chart + Auto District Map
- समय आधारित तुलना, शीर्ष 5 ज़िले, राज्य औसत तुलना
"""

import json
import pandas as pd
import streamlit as st
import plotly.express as px
import folium
from folium.plugins import HeatMap
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
from io import BytesIO

# -------------------------------
# प्रारंभिक सेटिंग
# -------------------------------
JSON_FILE = "data.json"
st.set_page_config(page_title="हमारी आवाज़, हमारे अधिकार — MGNREGA", layout="wide")

# -------------------------------
# शीर्षक और परिचय
# -------------------------------
st.markdown("""
<div style='text-align:center; font-size:40px; font-weight:700; color:#2E7D32'>
🌾 हमारी आवाज़, हमारे अधिकार — मनरेगा डैशबोर्ड
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div style='text-align:center; font-size:20px; color:#444'>
सरल हिंदी में अपने ज़िले का मनरेगा प्रदर्शन जानें।  
भारत सरकार के data.gov.in डेटा पर आधारित।
</div>
""", unsafe_allow_html=True)

# -------------------------------
# JSON लोड करना
# -------------------------------
try:
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        records = data.get("records", [])
        if not records:
            st.error("❌ JSON फ़ाइल में 'records' नहीं मिले।")
            st.stop()
except Exception as e:
    st.error(f"⚠️ JSON पढ़ने में समस्या: {e}")
    st.stop()

df = pd.DataFrame(records)
st.sidebar.success(f"✅ {len(df)} रिकॉर्ड लोड हुए।")

# -------------------------------
# राज्य और ज़िला चयन
# -------------------------------
if "state_name" not in df.columns or "district_name" not in df.columns:
    st.error("❌ डेटा में 'state_name' या 'district_name' नहीं मिला।")
    st.stop()

state_list = sorted(df["state_name"].dropna().unique())
selected_state = st.sidebar.selectbox("राज्य चुनें 🏛️", state_list)
district_list = sorted(df[df["state_name"] == selected_state]["district_name"].dropna().unique())
selected_district = st.sidebar.selectbox("ज़िला चुनें 🗺️", district_list)

df_state = df[df["state_name"] == selected_state].copy()
df_district = df_state[df_state["district_name"] == selected_district]

# -------------------------------
# ज़िला हेडर
# -------------------------------
st.markdown(f"""
<div style='font-size:30px; color:#1565C0; font-weight:600; text-align:center;'>
📍 {selected_district}, {selected_state}
</div>
""", unsafe_allow_html=True)
st.caption("📊 स्रोत: भारत सरकार - data.gov.in (लोकल कॉपी)")

# -------------------------------
# मुख्य आँकड़े
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>🌾 प्रमुख आंकड़े</h3>", unsafe_allow_html=True)
cols = st.columns(3)
metrics = [
    ("Total_Exp", "💰 कुल व्यय (₹ करोड़)"),
    ("Total_Households_Worked", "🏠 परिवार (संख्या)"),
    ("Total_No_of_Works_Takenup", "🧱 कुल कार्य")
]

for (col, label), c in zip(metrics, cols):
    if col in df_district.columns:
        val = df_district[col].iloc[0]
        try:
            val = float(val)
            val_display = f"{val:,.0f}"
        except:
            val_display = str(val)
        c.metric(label, val_display)
    else:
        c.metric(label, "—")

# -------------------------------
# 📆 इस साल बनाम पिछले साल तुलना
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>📆 इस साल बनाम पिछले साल तुलना</h3>", unsafe_allow_html=True)

if "Financial Year" in df_district.columns:
    df_year = df_district.groupby("Financial Year")[["Total_Exp", "Total_Households_Worked"]].mean().reset_index()
    fig = px.bar(
        df_year,
        x="Financial Year", y=["Total_Exp", "Total_Households_Worked"],
        barmode="group",
        color_discrete_sequence=px.colors.qualitative.Bold,
        title=f"{selected_district} में साल दर साल प्रदर्शन"
    )
    st.plotly_chart(fig, use_container_width=True)

# -------------------------------
# ⚖️ राज्य औसत तुलना
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>⚖️ राज्य औसत तुलना</h3>", unsafe_allow_html=True)
if "Total_Exp" in df_state.columns:
    df_state["Total_Exp"] = pd.to_numeric(df_state["Total_Exp"], errors="coerce")
    avg_exp = df_state["Total_Exp"].mean()
    dist_exp = float(df_district["Total_Exp"].iloc[0])
    diff = ((dist_exp - avg_exp) / avg_exp) * 100 if avg_exp else 0
    emoji = "🟢" if diff > 0 else "🔴"
    st.write(f"{emoji} **{selected_district}** का व्यय राज्य औसत से {abs(diff):.1f}% {'ज्यादा' if diff>0 else 'कम'} है।")

# -------------------------------
# 🏆 शीर्ष 5 ज़िले
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>🏆 शीर्ष 5 ज़िले (कुल व्यय के अनुसार)</h3>", unsafe_allow_html=True)
top5 = df_state.groupby("district_name")["Total_Exp"].mean().sort_values(ascending=False).head(5).reset_index()
fig_top = px.bar(top5, x="district_name", y="Total_Exp", color="district_name",
                 title=f"{selected_state} के शीर्ष 5 ज़िले", text_auto=True)
st.plotly_chart(fig_top, use_container_width=True)

# -------------------------------
# 📊 Pie Chart: कार्य विभाजन
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>🥧 कार्य वितरण चार्ट</h3>", unsafe_allow_html=True)
if "Total_Households_Worked" in df_district.columns and "Women_Persondays" in df_district.columns:
    labels = ["महिलाओं के कार्य-दिवस", "कुल परिवार"]
    values = [
        float(df_district["Women_Persondays"].iloc[0]),
        float(df_district["Total_Households_Worked"].iloc[0])
    ]
    fig_pie = px.pie(values=values, names=labels, title="महिलाओं और परिवारों का अनुपात", hole=0.4)
    fig_pie.update_traces(textinfo='percent+label')
    st.plotly_chart(fig_pie, use_container_width=True)

# -------------------------------
# 🌍 District Map + State Heatmap (Enhanced)
# -------------------------------
# -------------------------------
# 🌍 District Map + State Heatmap (Optimized & Cached)
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>🌍 ज़िले का नक्शा और राज्य का Heatmap</h3>", unsafe_allow_html=True)

from time import sleep

@st.cache_data(show_spinner=False)
def get_cached_geocodes(state_name, df_state):
    """Fetch & cache district coordinates (fast reload next time)."""
    geo = Nominatim(user_agent="mgnrega_fast_map")
    coords = []
    for d in df_state["district_name"].dropna().unique():
        try:
            loc = geo.geocode(f"{d}, {state_name}, India", timeout=4)
            if loc:
                exp = float(df_state[df_state["district_name"] == d]["Total_Exp"].mean())
                coords.append({
                    "district": d,
                    "lat": loc.latitude,
                    "lon": loc.longitude,
                    "exp": exp
                })
            sleep(0.15)  # gentle delay for API
        except Exception:
            continue
    return coords

# ✅ Use cached geocoded data
cached_data = get_cached_geocodes(selected_state, df_state)

heat_points = []
selected_coords = None

for item in cached_data:
    heat_points.append([item["lat"], item["lon"], item["exp"]])
    if item["district"] == selected_district:
        selected_coords = (item["lat"], item["lon"])

if heat_points:
    map_center = selected_coords if selected_coords else [heat_points[0][0], heat_points[0][1]]
    m = folium.Map(location=map_center, zoom_start=6.5, tiles="CartoDB positron")

    # 🌡️ HeatMap — smaller radius for smoother performance
    HeatMap(heat_points, radius=15, blur=10, min_opacity=0.4).add_to(m)

    # 📍 Marker for selected district
    if selected_coords:
        popup_html = f"""
        <b>{selected_district}</b><br>
        राज्य: {selected_state}<br>
        💰 व्यय: {df_district['Total_Exp'].iloc[0]} करोड़<br>
        🏠 परिवार: {df_district['Total_Households_Worked'].iloc[0]}<br>
        🧱 कार्य: {df_district['Total_No_of_Works_Takenup'].iloc[0]}
        """
        folium.Marker(
            location=selected_coords,
            popup=folium.Popup(popup_html, max_width=250),
            icon=folium.Icon(color="green", icon="info-sign")
        ).add_to(m)

    st_folium(m, width=780, height=450)
else:
    st.warning("📍 नक्शा डेटा लोड नहीं हो सका।")

# -------------------------------
# 📋 District Info Card (Fixed KeyError)
# -------------------------------
try:
    women_persondays = (
        df_district["Women_Persondays"].iloc[0]
        if "Women_Persondays" in df_district.columns and not df_district["Women_Persondays"].empty
        else "N/A"
    )
except Exception:
    women_persondays = "N/A"

try:
    avg_days = (
        df_district["Average_days_of_employment_provided_per_Household"].iloc[0]
        if "Average_days_of_employment_provided_per_Household" in df_district.columns
        and not df_district["Average_days_of_employment_provided_per_Household"].empty
        else "N/A"
    )
except Exception:
    avg_days = "N/A"

st.markdown(f"""
<div style='background-color:#E8F5E9; border-radius:10px; padding:15px; margin-top:10px;'>
<h4 style='color:#1B5E20'>📜 {selected_district} ज़िले की जानकारी</h4>
<ul style='font-size:18px; color:#333;'>
<li>राज्य: <b>{selected_state}</b></li>
<li>💰 कुल व्यय: <b>{df_district['Total_Exp'].iloc[0]} करोड़</b></li>
<li>🏠 काम करने वाले परिवार: <b>{df_district['Total_Households_Worked'].iloc[0]}</b></li>
<li>👩 महिलाओं के कार्य-दिवस: <b>{women_persondays}</b></li>
<li>📅 औसत काम के दिन: <b>{avg_days}</b></li>
</ul>
</div>
""", unsafe_allow_html=True)

# -------------------------------
# 📥 डाउनलोड विकल्प
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>📥 डाउनलोड रिपोर्ट</h3>", unsafe_allow_html=True)
excel_buffer = BytesIO()
df_district.to_excel(excel_buffer, index=False)
st.download_button("⬇️ एक्सेल डाउनलोड करें", excel_buffer.getvalue(),
                   file_name=f"{selected_district}_MGNREGA.xlsx",
                   mime="application/vnd.ms-excel")

csv_buffer = BytesIO()
df_district.to_csv(csv_buffer, index=False)
st.download_button("📄 CSV डाउनलोड करें", csv_buffer.getvalue(),
                   file_name=f"{selected_district}_MGNREGA.csv",
                   mime="text/csv")

# -------------------------------
# 🗣️ सरल रिपोर्ट
# -------------------------------
st.markdown("<h3 style='color:#2E7D32'>🗣️ सरल रिपोर्ट (गांव वालों के लिए)</h3>", unsafe_allow_html=True)
fields = [
    ("Average_Wage_rate_per_day_per_person", "💵 औसत मजदूरी (₹/दिन)"),
    ("Average_days_of_employment_provided_per_Household", "📅 औसत काम के दिन"),
    ("Women_Persondays", "👩 महिलाओं के कार्य-दिवस")
]
for f, lbl in fields:
    if f in df_district.columns:
        val = df_district[f].iloc[0]
        st.markdown(f"""
        <div style='font-size:22px; background:#E8F5E9; padding:10px; border-radius:8px; margin-bottom:6px;'>
        {lbl}: <b style='color:#1B5E20'>{val}</b>
        </div>
        """, unsafe_allow_html=True)

st.markdown("""
<hr>
<div style='text-align:center; color:#888'>
🇮🇳 यह पोर्टल जनहित में — ग्रामवासियों को अपने ज़िले के विकास की जानकारी देने के लिए।<br>
डिज़ाइन और निर्माण: ❤️ Streamlit + Plotly + Folium + data.gov.in
</div>
""", unsafe_allow_html=True)
