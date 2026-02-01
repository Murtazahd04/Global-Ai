import streamlit as st
import pandas as pd
import plotly.express as px

# Set page configuration
st.set_page_config(page_title="Global Career & Academic Dashboard", layout="wide")

# Load the datasets
@st.cache_data
def load_data():
    # Load the master opportunity dataset
    df_master = pd.read_csv('df_opportunity_master.csv')
    
    # Load original rankings with latin1 encoding to handle special characters
    rankings_path = 'university_ranking.csv'
    df_rankings = pd.read_csv(rankings_path, encoding='latin1')
    
    # Normalize country name for China to ensure alignment with financial datasets
    df_rankings['Country'] = df_rankings['Location'].replace({'China (Mainland)': 'China'})
    
    # Ensure normalized columns exist for real-time scoring if missing
    def min_max_scale(series):
        if series.max() == series.min():
            return series * 0 + 0.5
        return (series - series.min()) / (series.max() - series.min())

    if 'ROI_Norm' not in df_master.columns:
        df_master['ROI_Norm'] = min_max_scale(df_master['ROI_Ratio'])
    if 'QoL_Norm' not in df_master.columns:
        df_master['QoL_Norm'] = min_max_scale(df_master['Quality_of_Life_Index'])
    if 'Safety_Norm' not in df_master.columns:
        df_master['Safety_Norm'] = min_max_scale(df_master['Safety_Index'])
    if 'Rank_Score' not in df_master.columns:
        df_master['Rank_Score'] = (df_master['Average_Rank'].max() - df_master['Average_Rank']) / \
                                 (df_master['Average_Rank'].max() - df_master['Average_Rank'].min())
        
    return df_master, df_rankings

df_master, df_rankings = load_data()

# --- SIDEBAR ---
st.sidebar.header("Dashboard Settings")

# 1. Primary Filters
categories = sorted(df_master['Category'].unique())
selected_category = st.sidebar.selectbox("Select Job Category", categories)

countries = sorted(df_master['Country'].unique())
home_country = st.sidebar.selectbox("Select Home Country", countries)

# 2. User Persona & Scoring Weights
st.sidebar.divider()
st.sidebar.subheader("User Persona & Weights")
persona = st.sidebar.selectbox(
    "Choose a Persona", 
    ["Custom", "The Wealth Accumulator", "The Academic Aspirant", "The Quality-of-Life Seeker", "The Balanced Professional"]
)

# Map Persona to Default Weights
if persona == "The Wealth Accumulator":
    d_roi, d_rank, d_qol, d_safety = 60, 10, 15, 15
elif persona == "The Academic Aspirant":
    d_roi, d_rank, d_qol, d_safety = 10, 60, 15, 15
elif persona == "The Quality-of-Life Seeker":
    d_roi, d_rank, d_qol, d_safety = 15, 10, 45, 30
elif persona == "The Balanced Professional":
    d_roi, d_rank, d_qol, d_safety = 40, 20, 20, 20
else: # Custom
    d_roi, d_rank, d_qol, d_safety = 25, 25, 25, 25

# Interactive Sliders
w_roi = st.sidebar.slider("ROI Weight (%)", 0, 100, d_roi)
w_rank = st.sidebar.slider("Academic Rank Weight (%)", 0, 100, d_rank)
w_qol = st.sidebar.slider("Quality of Life Weight (%)", 0, 100, d_qol)
w_safety = st.sidebar.slider("Safety Weight (%)", 0, 100, d_safety)

# Real-time Weight Normalization (ensure sum = 1)
total_w = w_roi + w_rank + w_qol + w_safety
if total_w > 0:
    roi_w, rank_w, qol_w, safety_w = w_roi/total_w, w_rank/total_w, w_qol/total_w, w_safety/total_w
else:
    roi_w, rank_w, qol_w, safety_w = 0.25, 0.25, 0.25, 0.25

# --- CORE LOGIC ---
# Recalculate Personalized Score in real-time
df_master['Personalized_Score'] = (
    df_master['ROI_Norm'] * roi_w +
    df_master['Rank_Score'] * rank_w +
    df_master['QoL_Norm'] * qol_w +
    df_master['Safety_Norm'] * safety_w
)

# --- MAIN UI CONTENT ---
st.title("🌍 Global Career & Academic Decision-Support Dashboard")
st.markdown(f"### Personalized Insights for **{selected_category}** Professionals")

# Filter and Sort Data
df_filtered = df_master[df_master['Category'] == selected_category].sort_values(by='Personalized_Score', ascending=False)

# 1. Metric Overviews: Top 3 Destinations
st.subheader("🏆 Top 3 Global Destinations (Based on Personalized Scoring)")
col1, col2, col3 = st.columns(3)
top_3 = df_filtered.head(3)

if not top_3.empty:
    with col1:
        st.metric(label=f"#1 {top_3.iloc[0]['Country']}", value=f"{top_3.iloc[0]['Personalized_Score']:.3f}", delta=f"ROI: {top_3.iloc[0]['ROI_Ratio']:.2f}")
    with col2:
        if len(top_3) > 1:
            st.metric(label=f"#2 {top_3.iloc[1]['Country']}", value=f"{top_3.iloc[1]['Personalized_Score']:.3f}", delta=f"ROI: {top_3.iloc[1]['ROI_Ratio']:.2f}")
    with col3:
        if len(top_3) > 2:
            st.metric(label=f"#3 {top_3.iloc[2]['Country']}", value=f"{top_3.iloc[2]['Personalized_Score']:.3f}", delta=f"ROI: {top_3.iloc[2]['ROI_Ratio']:.2f}")

# 2. Comparison Tool
st.divider()
st.subheader(f"🏠 {home_country} vs. Top Alternatives")
home_row = df_filtered[df_filtered['Country'] == home_country]
alternatives = df_filtered[df_filtered['Country'] != home_country].head(3)
comparison_df = pd.concat([home_row, alternatives])
display_cols = ['Country', 'Annual_Savings', 'ROI_Ratio', 'Average_Rank', 'Quality_of_Life_Index', 'Personalized_Score']
st.table(comparison_df[display_cols].reset_index(drop=True))

# 3. Top Universities Section
st.divider()
st.subheader(f"🎓 Leading Academic Institutions in {home_country}")
u_data = df_rankings[df_rankings['Country'] == home_country].copy()
u_data['Rank_Numeric'] = pd.to_numeric(u_data['RANK_2025'].str.replace('=', '').str.split('-').str[0], errors='coerce')
st.dataframe(u_data.sort_values('Rank_Numeric').head(10)[['RANK_2025', 'Institution_Name', 'Location']], use_container_width=True)

# 4. Visualization: Global Trade-offs
st.divider()
st.subheader("📊 Trade-off Analysis: Savings vs. Quality of Life")

# Fixed ranges derived from global dataset limits to prevent auto-scaling jitters
x_range = [-23760, 126000]
y_range = [85, 180]

fig = px.scatter(
    df_filtered,
    x='Annual_Savings',
    y='Quality_of_Life_Index',
    size='Rank_Score',
    color='Country',
    hover_name='Country',
    text='Country',
    title=f'Comparison Landscape for {selected_category} (Bubble Size = Academic Score)',
    labels={'Annual_Savings': 'Annual Savings (USD)', 'Quality_of_Life_Index': 'Quality of Life Index'},
    range_x=x_range,
    range_y=y_range
)
fig.update_traces(textposition='top center')
fig.update_layout(height=600)
st.plotly_chart(fig, use_container_width=True)

print("✅ app.py has been enhanced with student-centric features and dynamic scoring.")
