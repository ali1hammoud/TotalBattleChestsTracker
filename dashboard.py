import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime

# Set page config
st.set_page_config(page_title="Chest Tracker Dashboard", layout="wide", page_icon="🏆")

# Database connection
def get_data():
    try:
        conn = sqlite3.connect('chests.db')
        df = pd.read_sql_query("SELECT * FROM chests", conn)
        
        # Load rules
        rules_df = pd.read_sql_query("SELECT * FROM points_rules", conn)
        rules = rules_df.to_dict('records')
        
        conn.close()
        return df, rules
    except Exception as e:
        st.error(f"Error reading database: {e}")
        return pd.DataFrame(), []

def calculate_points(row, rules):
    c_type = str(row.get('chest_type', '')).lower()
    s_source = str(row.get('source_level', '')).lower()
    
    # Extract integer from source_level (e.g. "Level 5" -> 5)
    try:
        # Filter digits
        digits = ''.join(filter(str.isdigit, s_source))
        if digits:
            s_level = int(digits)
        else:
            s_level = 0
    except:
        s_level = 0
        
    bank_keywords = {'wood', 'bronze', 'silver', 'gold', 'precious', 'magic'}
    
    # Determine category from source if possible to prevent cross-matching
    source_category = 'other'
    if 'rare' in s_source:
        source_category = 'rare'
    elif 'epic' in s_source:
        source_category = 'epic'
    elif 'crypt' in s_source:
        source_category = 'common'
    elif 'bank' in s_source:
        source_category = 'bank'

    for rule in rules:
        kw = rule['chest_type_keyword'].lower()
        rule_min = rule['min_level']
        rule_max = rule['max_level']
        
        is_match = False
        
        # Logic based on chest type category
        if kw in ['rare', 'epic']:
            # Rare and Epic: Keywords appear in source_level
            if kw in s_source:
                is_match = True
        
        elif kw in bank_keywords:
            # Bank: source_level must contain 'bank' AND kw in chest_type (or source)
            if source_category == 'bank' and kw in c_type:
                is_match = True
                
        else:  
            # If source is explicitly common (Level X Crypt)
            if source_category == 'common':
                is_match = True
            
            # Fallback for others (Ancient, Heroic, etc where source pattern varies)
            else:
                if kw in c_type:
                    is_match = True
                elif kw in s_source:
                    is_match = True
                
        if is_match:
            if rule_min <= s_level <= rule_max:
                return rule['points']
                
    return 0

# Main App
st.title("🏆 Chest Tracker Analytics")

# Load data
df, rules = get_data()

if df.empty:
    st.warning("No data found in 'chests.db'. Run the Chest Tracker to capture data first.")
else:
    # Sidebar Filters
    st.sidebar.header("Filters")
    
    # Date Filter
    try:
        df['date_obj'] = pd.to_datetime(df['date'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
        mask_nat = df['date_obj'].isna()
        if mask_nat.any():
             df.loc[mask_nat, 'date_obj'] = pd.to_datetime(df.loc[mask_nat, 'date'], errors='coerce')
    except:
        st.sidebar.error("Could not parse dates. Showing all data.")
        df['date_obj'] = datetime.now()

    min_date = df['date_obj'].min()
    max_date = df['date_obj'].max()
    
    if pd.notnull(min_date) and pd.notnull(max_date):
        start_date = st.sidebar.date_input("Start Date", min_date)
        end_date = st.sidebar.date_input("End Date", max_date)
        
        mask = (df['date_obj'].dt.date >= start_date) & (df['date_obj'].dt.date <= end_date)
        df_filtered = df.loc[mask].copy() # Copy to avoid SettingWithCopyWarning
    else:
        df_filtered = df.copy()

    # Player Filter
    players = sorted(df_filtered['player_name'].dropna().unique().tolist())
    selected_players = st.sidebar.multiselect("Select Players", players, default=players)
    if selected_players:
        df_filtered = df_filtered[df_filtered['player_name'].isin(selected_players)]

    # Chest Type Filter
    chest_types = sorted(df_filtered['chest_type'].dropna().unique().tolist())
    selected_types = st.sidebar.multiselect("Select Chest Types", chest_types, default=chest_types)
    if selected_types:
        df_filtered = df_filtered[df_filtered['chest_type'].isin(selected_types)]

    # --- Calculate Points ---
    if not df_filtered.empty:
        # Apply calculation to each row
        df_filtered['points'] = df_filtered.apply(lambda row: calculate_points(row, rules), axis=1)
    else:
        df_filtered['points'] = 0

    # --- Metrics Section ---
    st.markdown("### 📊 Key Metrics")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total_chests = len(df_filtered)
    total_points = df_filtered['points'].sum()
    unique_players = df_filtered['player_name'].nunique()
    
    # Top Player (Points)
    if not df_filtered.empty:
        player_points = df_filtered.groupby('player_name')['points'].sum()
        if not player_points.empty:
            top_player_name = player_points.idxmax()
            top_player_score = player_points.max()
            top_player_str = f"{top_player_name} ({top_player_score} pts)"
        else:
            top_player_str = "N/A"
    else:
        top_player_str = "N/A"

    most_common_chest = df_filtered['chest_type'].mode()[0] if not df_filtered.empty else "N/A"

    col1.metric("Total Chests", total_chests)
    col2.metric("Total Points", f"{total_points:,}")
    col3.metric("Unique Players", unique_players)
    col4.metric("Top Player 👑", top_player_str)
    col5.metric("Most Common Chest", most_common_chest)

    st.markdown("---")

    # --- Charts Section ---
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.subheader("Top Players by Points")
        if not df_filtered.empty:
            player_pts = df_filtered.groupby('player_name')['points'].sum().reset_index()
            player_pts = player_pts.sort_values('points', ascending=False).head(10) # Top 10
            fig_bar = px.bar(player_pts, x='player_name', y='points', color='points', 
                             title="Top 10 Players by Points", labels={'player_name': 'Player', 'points': 'Points'})
            st.plotly_chart(fig_bar, width='stretch')
        else:
            st.info("No data to display")

    with col_chart2:
        st.subheader("Points Distribution by Chest Type")
        if not df_filtered.empty and total_points > 0:
            type_pts = df_filtered.groupby('chest_type')['points'].sum().reset_index()
            # Group small slices into "Other"? Optional.
            fig_pie = px.pie(type_pts, values='points', names='chest_type', 
                             title="Points Share by Chest Type", hole=0.3)
            st.plotly_chart(fig_pie, width='stretch')
        else:
            st.info("No points data to display")

    # Second row of charts
    col_chart3, col_chart4 = st.columns(2)
    
    with col_chart3:
        st.subheader("Chests Collected by Player")
        if not df_filtered.empty:
            player_counts = df_filtered['player_name'].value_counts().reset_index()
            player_counts.columns = ['Player', 'Count']
            player_counts = player_counts.head(10)
            fig_bar2 = px.bar(player_counts, x='Player', y='Count', color='Count', title="Chests Count (Top 10)")
            st.plotly_chart(fig_bar2, width='stretch')
            
    with col_chart4:
        st.subheader("Points Over Time")
        if not df_filtered.empty:
            # Group by date
            daily_pts = df_filtered.groupby(df_filtered['date_obj'].dt.date)['points'].sum().reset_index()
            daily_pts.columns = ['Date', 'Points']
            fig_line = px.line(daily_pts, x='Date', y='Points', markers=True, title="Points Acquired Over Time")
            st.plotly_chart(fig_line, width='stretch')

    # --- Data Table Section ---
    st.markdown("### 📋 Detailed Data")
    st.dataframe(df_filtered[['id', 'chest_type', 'source_level', 'points', 'player_name', 'date', 'image_name']], width='stretch')

