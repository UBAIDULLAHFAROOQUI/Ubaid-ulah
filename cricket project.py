# main.py
"""
Cricket Player Performance Comparison App
- Python + Streamlit + Plotly
- Works with cricket_players_cleaned.csv
- Author: Ubaid
"""

import streamlit as st
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import plotly.express as px
import plotly.graph_objects as go

# ---------------------------
# Streamlit Page Config (MUST be first command)
# ---------------------------
st.set_page_config(page_title="Cricket Player KPI Comparator", layout="wide")

# ---------------------------
# Load Data
# ---------------------------
DATA_PATH = r"C:\Users\Ubaid ullah\Desktop\data visualization\Project\cricket_players_cleaned.csv"

@st.cache_data
def load_data(path):
    df = pd.read_csv(path, low_memory=False)
    return df

df = load_data(DATA_PATH)

# ---------------------------
# Sidebar - User Inputs
# ---------------------------
st.title("Cricket Player Performance Comparison (ODI/T20)")

format_choice = st.sidebar.selectbox("Select Format", ['ODI', 'T20'])

# Player selection
all_players = df['NAME'].dropna().tolist()
selected_players = st.sidebar.multiselect("Select Players (min 2)", all_players, default=all_players[:2])
if len(selected_players) < 2:
    st.warning("Please select at least 2 players")
    st.stop()

# ---------------------------
# KPI Mapping based on format
# ---------------------------
ODI_kpis = {
    'Runs':'BATTING_ODIs_Runs',
    'Average':'BATTING_ODIs_Ave',
    'StrikeRate':'BATTING_ODIs_SR',
    'Wickets':'BOWLING_ODIs_Wkts',
    'Economy':'BOWLING_ODIs_Econ',
    'Catches':'BATTING_ODIs_Ct'
}

T20_kpis = {
    'Runs':'BATTING_T20Is_Runs',
    'Average':'BATTING_T20Is_Ave',
    'StrikeRate':'BATTING_T20Is_SR',
    'Wickets':'BOWLING_T20Is_Wkts',
    'Economy':'BOWLING_T20Is_Econ',
    'Catches':'BATTING_T20Is_Ct'
}

kpi_dict = ODI_kpis if format_choice == 'ODI' else T20_kpis
available_kpis = list(kpi_dict.keys())

# KPI selection and weights
selected_kpis = st.sidebar.multiselect("Select KPIs", available_kpis, default=available_kpis[:5])
weights = {}
st.sidebar.markdown("Adjust KPI weights (sum normalized automatically):")
for k in selected_kpis:
    weights[k] = st.sidebar.slider(k, 0.0, 5.0, 1.0)

# ---------------------------
# Prepare KPI DataFrame
# ---------------------------
kpi_df = pd.DataFrame()
kpi_df['Player'] = df['NAME']

for kpi, col in kpi_dict.items():
    if col in df.columns:
        kpi_df[kpi] = pd.to_numeric(df[col], errors='coerce')
    else:
        kpi_df[kpi] = 0

# Filter players
kpi_df = kpi_df[kpi_df['Player'].isin(selected_players)].reset_index(drop=True)

# Fill missing values
kpi_df[selected_kpis] = kpi_df[selected_kpis].fillna(0)

# Normalize selected KPIs
scaler = MinMaxScaler()
kpi_norm = kpi_df.copy()
kpi_norm[selected_kpis] = scaler.fit_transform(kpi_norm[selected_kpis])

# Compute overall weighted score
w = np.array([weights[k] for k in selected_kpis])
if w.sum()==0:
    w = np.ones_like(w)
w = w / w.sum()
kpi_norm['Overall_Score'] = kpi_norm[selected_kpis].values.dot(w)

# ---------------------------
# Radar (Spider) Chart
# ---------------------------
st.header("Radar (Spider) Chart Comparison")
fig = go.Figure()

for _, row in kpi_norm.iterrows():
    fig.add_trace(go.Scatterpolar(
        r=row[selected_kpis].values,
        theta=selected_kpis,
        fill='toself',
        name=row['Player']
    ))

fig.update_layout(
    polar=dict(radialaxis=dict(visible=True, range=[0,1])),
    showlegend=True,
    title=f"{format_choice} Player KPI Radar Chart"
)
st.plotly_chart(fig, use_container_width=True)

# ---------------------------
# Bar Charts per KPI
# ---------------------------
st.header("Bar Chart Comparison per KPI")
for kpi in selected_kpis:
    fig_bar = px.bar(kpi_df, x='Player', y=kpi, text_auto=True, title=f"{kpi} Comparison")
    st.plotly_chart(fig_bar, use_container_width=True)

# ---------------------------
# Scatter Plot
# ---------------------------
st.header("Scatter Plot Comparison")
if len(selected_kpis) >= 2:
    x_axis = st.selectbox("X-axis KPI", selected_kpis, index=0)
    y_axis = st.selectbox("Y-axis KPI", selected_kpis, index=1)
    fig_scatter = px.scatter(kpi_df, x=x_axis, y=y_axis, color='Player', size=None,
                             hover_data=kpi_df[selected_kpis], title=f"{y_axis} vs {x_axis}")
    st.plotly_chart(fig_scatter, use_container_width=True)

# ---------------------------
# Overall Score & Ranking
# ---------------------------
st.header("Overall Score & Ranking")
ranking_df = kpi_norm[['Player','Overall_Score']].sort_values('Overall_Score', ascending=False).reset_index(drop=True)
st.table(ranking_df)

# ---------------------------
# CSV Export
# ---------------------------
st.markdown("### Download Comparison CSV")
csv_data = kpi_df.copy()
csv_data['Overall_Score'] = kpi_norm['Overall_Score']
st.download_button("Download CSV", data=csv_data.to_csv(index=False).encode('utf-8'),
                   file_name='cricket_player_comparison.csv', mime='text/csv')
