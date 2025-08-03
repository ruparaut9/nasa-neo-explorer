import streamlit as st
import pandas as pd
import mysql.connector
import warnings
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# MySQL connection 
def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
# Use the connection
conn = get_connection()
cursor = conn.cursor()

# Run SQL query
def run_query(query):
    conn = get_connection()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df

#  Get dynamic filter ranges from the database
def get_slider_limits():
    query = """
    SELECT 
        MIN(astronomical) AS min_au,
        MAX(astronomical) AS max_au,
        MIN(miss_distance_lunar) AS min_ld,
        MAX(miss_distance_lunar) AS max_ld,
        MIN(relative_velocity_kmph) AS min_velocity,
        MAX(relative_velocity_kmph) AS max_velocity,
        MIN(estimated_diameter_min_km) AS min_dia,
        MAX(estimated_diameter_max_km) AS max_dia
    FROM close_approach
    JOIN asteroids ON close_approach.neo_reference_id = asteroids.id;
    """
    return run_query(query).iloc[0]

# Predefined Queries (15)
predefined_queries = {
    "Largest asteroid": "SELECT name, estimated_diameter_max_km FROM asteroids ORDER BY estimated_diameter_max_km DESC LIMIT 1",
    "Fastest asteroid": "SELECT name, relative_velocity_kmph FROM close_approach ORDER BY relative_velocity_kmph DESC LIMIT 1",
    "Hazardous asteroids >3 approaches": "SELECT a.name, COUNT(*) AS approaches FROM asteroids a JOIN close_approach c ON a.id = c.neo_reference_id WHERE a.is_potentially_hazardous_asteroid = TRUE GROUP BY a.name HAVING COUNT(*) > 3",
    "Monthly approach counts": "SELECT MONTH(close_approach_date) AS month, COUNT(*) AS count FROM close_approach GROUP BY month",
    "Brightest asteroid": "SELECT name, absolute_magnitude_h FROM asteroids ORDER BY absolute_magnitude_h ASC LIMIT 1",
    "Closest approach ever": "SELECT a.name, c.close_approach_date, c.miss_distance_km FROM asteroids a JOIN close_approach c ON a.id = c.neo_reference_id ORDER BY c.miss_distance_km ASC LIMIT 1",
    "Asteroids > 50,000 kmph": "SELECT DISTINCT a.name FROM asteroids a JOIN close_approach c ON a.id = c.neo_reference_id WHERE c.relative_velocity_kmph > 50000",
    "Hazardous vs Non-hazardous": "SELECT is_potentially_hazardous_asteroid, COUNT(*) AS count FROM asteroids GROUP BY is_potentially_hazardous_asteroid",
    "Approaches per month": "SELECT MONTH(close_approach_date) AS month, COUNT(*) FROM close_approach GROUP BY month",
    "Asteroids within 0.05 AU": "SELECT a.name, c.close_approach_date, c.astronomical FROM asteroids a JOIN close_approach c ON a.id = c.neo_reference_id WHERE c.astronomical < 0.05",
    "Asteroids < 1 LD": "SELECT a.name, c.close_approach_date, c.miss_distance_lunar FROM asteroids a JOIN close_approach c ON a.id = c.neo_reference_id WHERE c.miss_distance_lunar < 1",
    "Top 10 fastest": "SELECT neo_reference_id, MAX(relative_velocity_kmph) AS max_velocity FROM close_approach GROUP BY neo_reference_id ORDER BY max_velocity DESC LIMIT 10",
    "Most approached asteroid": "SELECT neo_reference_id, COUNT(*) AS approach_count FROM close_approach GROUP BY neo_reference_id ORDER BY approach_count DESC LIMIT 1",
    "Sort by diameter": "SELECT name, estimated_diameter_max_km FROM asteroids ORDER BY estimated_diameter_max_km DESC",
    "Average velocity per asteroid": "SELECT neo_reference_id, AVG(relative_velocity_kmph) AS avg_velocity FROM close_approach GROUP BY neo_reference_id"
}

#  Extra Queries
extra_queries = {
    "Average velocity of hazardous asteroids": """
        SELECT AVG(relative_velocity_kmph) AS avg_velocity
        FROM close_approach
        JOIN asteroids ON close_approach.neo_reference_id = asteroids.id
        WHERE asteroids.is_potentially_hazardous_asteroid = TRUE
    """,
    "Approaches in '2024-01-06'": """
        SELECT COUNT(*) AS total_approaches
        FROM close_approach
        WHERE YEAR(close_approach_date) = '2024-01-06'
    """,
    "Asteroids above 2 km diameter": """
        SELECT name, estimated_diameter_max_km
        FROM asteroids
        WHERE estimated_diameter_max_km > 2
        ORDER BY estimated_diameter_max_km DESC
    """,
    "Hazardous asteroids with closest lunar distance": """
        SELECT a.name, c.miss_distance_lunar
        FROM close_approach c
        JOIN asteroids a ON c.neo_reference_id = a.id
        WHERE a.is_potentially_hazardous_asteroid = TRUE
        ORDER BY c.miss_distance_lunar ASC
        LIMIT 5
    """,
        "Fast but not hazardous": """
        SELECT a.name, ca.relative_velocity_kmph FROM asteroids a 
        JOIN close_approach ca ON a.id = ca.neo_reference_id 
        WHERE ca.relative_velocity_kmph > 40000 AND a.is_potentially_hazardous_asteroid = FALSE
    """,
        "Approach gap per asteroid": """
        SELECT name, DATEDIFF(MAX(close_approach_date), MIN(close_approach_date)) AS gap_days 
        FROM asteroids JOIN close_approach ON id = neo_reference_id 
        GROUP BY name ORDER BY gap_days DESC LIMIT 10
    """,
        "Multiple approaches in one day": """
        SELECT name, close_approach_date, COUNT(*) AS passes 
        FROM asteroids JOIN close_approach ON id = neo_reference_id 
        GROUP BY name, close_approach_date HAVING passes > 1
    """,

    "Group by Date":"""
        SELECT DATE(close_approach_date) AS approach_day, COUNT(*) AS asteroid_count
        FROM close_approach
        WHERE close_approach_date BETWEEN '2024-01-01' AND '2024-01-07'
        GROUP BY approach_day
    """,
    "Group by Orbiting Body":"""
        SELECT orbiting_body, COUNT(*) AS count
        FROM close_approach
        WHERE close_approach_date BETWEEN '2024-01-01' AND '2024-01-07'
        GROUP BY orbiting_body
        ORDER BY count DESC
   """,
    
    "Total hazardous count": """
        SELECT COUNT(*) AS hazardous_count
        FROM asteroids
        WHERE is_potentially_hazardous_asteroid = TRUE
    """
}

#  Streamlit UI
st.set_page_config(page_title="Asteroid Explorer Dashboard", layout="wide")
st.title("🌌 NASA Asteroid Data Explorer")

#  Sidebar Section
st.sidebar.header("Query Selection")
query_mode = st.sidebar.radio("Choose query type", ["Predefined", "Extra", "Custom"])

if query_mode == "Predefined":
    selected_query = st.sidebar.selectbox("Select a predefined query", list(predefined_queries.keys()))
    query = predefined_queries[selected_query]

elif query_mode == "Extra":
    selected_query = st.sidebar.selectbox("Select a query", list(extra_queries.keys()))
    query = extra_queries[selected_query]

else:
    query = st.sidebar.text_area("Write your SQL query manually")

if st.sidebar.button("Display Results"):
    try:
        df = run_query(query)
        st.success(f" {len(df)} records retrieved")
        st.dataframe(df)
    except Exception as e:
        st.error(f"Query error: {e}")

#  Filter Section
st.header("Explore Asteroids Using Filters")

# Load filter range from database
limits = get_slider_limits()

# Filter Inputs
selected_date = st.date_input("Close Approach Date")
au_range = st.slider("Astronomical Units (AU)", float(limits.min_au), float(limits.max_au), (float(limits.min_au), float(limits.max_au)))
ld_range = st.slider("Lunar Distance (LD)", float(limits.min_ld), float(limits.max_ld), (float(limits.min_ld), float(limits.max_ld)))
velocity_range = st.slider("Relative Velocity (km/h)", float(limits.min_velocity), float(limits.max_velocity), (float(limits.min_velocity), float(limits.max_velocity)))
diameter_range = st.slider("Estimated Diameter (km)", float(limits.min_dia), float(limits.max_dia), (float(limits.min_dia), float(limits.max_dia)))
hazardous = st.selectbox("Hazardous?", ["All", "Yes", "No"])

#  Build dynamic query based on filters
filter_query = f"""
SELECT a.name, c.close_approach_date, c.astronomical, c.miss_distance_lunar,
       c.relative_velocity_kmph, a.estimated_diameter_min_km, a.estimated_diameter_max_km,
       a.is_potentially_hazardous_asteroid
FROM asteroids a
JOIN close_approach c ON a.id = c.neo_reference_id
WHERE close_approach_date = '{selected_date}'
AND c.astronomical BETWEEN {au_range[0]} AND {au_range[1]}
AND c.miss_distance_lunar BETWEEN {ld_range[0]} AND {ld_range[1]}
AND c.relative_velocity_kmph BETWEEN {velocity_range[0]} AND {velocity_range[1]}
AND a.estimated_diameter_min_km >= {diameter_range[0]}
AND a.estimated_diameter_max_km <= {diameter_range[1]}
"""

if hazardous == "Yes":
    filter_query += " AND a.is_potentially_hazardous_asteroid = TRUE"
elif hazardous == "No":
    filter_query += " AND a.is_potentially_hazardous_asteroid = FALSE"

#  Run Filter Query
if st.button("Apply Filters"):
    try:
        filtered_df = run_query(filter_query)
        st.success(f"{len(filtered_df)} records after filtering")
        st.dataframe(filtered_df)
    except Exception as e:
        st.error(f"Filter error: {e}")

st.markdown("---")
st.subheader("Usage Notes")
st.markdown("""
- **Use the sidebar** to switch between query modes: *Predefined*, *Extra*, or write your own custom SQL.
- **Filter section** allows precise exploration using real-time database values.
- Results will show up below with number of records fetched.
- All data comes from the `asteroid_db` — ensure your MySQL connection is active!
""")

