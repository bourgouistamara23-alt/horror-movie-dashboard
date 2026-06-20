import streamlit as plt
import streamlit as st
import pandas as pd
import requests

# Set page configuration
st.set_page_config(
    page_title="SpookyData: Horror Movie Insights",
    page_icon="🎬",
    layout="wide"
)

# Title and Description
st.title("🎃 SpookyData: Horror Movie Explorer")
st.markdown("""
This application fetches live horror movie data from **The Movie Database (TMDB) API**, 
processes the JSON payload into a structured dataframe, and presents an interactive dashboard.
""")

# Securely get API key from Streamlit secrets or user input
# For local testing, you can use st.text_input, but Secrets is best for deployment
TMDB_API_KEY = st.secrets.get("TMDB_API_KEY") if "TMDB_API_KEY" in st.secrets else None

if not TMDB_API_KEY:
    st.sidebar.warning("⚠️ TMDB API Key not found in Streamlit Secrets.")
    TMDB_API_KEY = st.sidebar.text_input("Enter your TMDB API Key:", type="password")


# Cache data fetching so it doesn't call the API on every click/filter change
@st.cache_data(ttl=3600)  # Cache for 1 hour
def fetch_horror_movies(api_key):
    if not api_key:
        return pd.DataFrame()

    url = "https://api.themoviedb.org/3/discover/movie"
    movies = []

    # Fetch top 5 pages of horror movies (approx 100 movies)
    for page in range(1, 6):
        params = {
            "api_key": api_key,
            "with_genres": 27,  # 27 is the genre ID for Horror
            "sort_by": "popularity.desc",
            "page": page,
            "language": "en-US"
        }
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            if "results" in data:
                movies.extend(data["results"])
        except Exception as e:
            st.error(f"Error fetching page {page}: {e}")
            break

    if not movies:
        return pd.DataFrame()

    # Flatten JSON data into a clean Pandas DataFrame
    df = pd.DataFrame(movies)

    # Select and rename relevant columns
    rename_cols = {
        "title": "Title",
        "release_date": "Release Date",
        "vote_average": "Rating",
        "vote_count": "Votes",
        "popularity": "Popularity Score",
        "overview": "Overview"
    }

    df = df[list(rename_cols.keys())].rename(columns=rename_cols)
    df["Release Date"] = pd.to_datetime(df["Release Date"])
    df["Year"] = df["Release Date"].dt.year

    return df


# Main Logic
if TMDB_API_KEY:
    with st.spinner("Summoning horror movies from the database..."):
        df_movies = fetch_horror_movies(TMDB_API_KEY)

    if not df_movies.empty:
        # Sidebar Filters
        st.sidebar.header("🎯 Filter Options")

        # Year filter slider
        min_year = int(df_movies["Year"].min()) if not df_movies["Year"].isna().all() else 1970
        max_year = int(df_movies["Year"].max()) if not df_movies["Year"].isna().all() else 2026
        year_range = st.sidebar.slider("Select Release Year Range", min_year, max_year, (min_year, max_year))

        # Rating filter slider
        min_rating = st.sidebar.slider("Minimum TMDB Rating", 0.0, 10.0, 5.0, step=0.1)

        # Search Box
        search_query = st.text_input("🔍 Search movies by title:", "")

        # Apply filters
        filtered_df = df_movies[
            (df_movies["Year"] >= year_range[0]) &
            (df_movies["Year"] <= year_range[1]) &
            (df_movies["Rating"] >= min_rating)
            ]

        if search_query:
            filtered_df = filtered_df[filtered_df["Title"].str.contains(search_query, case=False, na=False)]

        # Layout metrics
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Horror Movies Found", len(filtered_df))
        col2.metric("Highest Rating in Selection", f"{filtered_df['Rating'].max() if not filtered_df.empty else 0.0} ⭐")
        col3.metric("Avg Popularity Score",
                    f"{round(filtered_df['Popularity Score'].mean(), 1) if not filtered_df.empty else 0.0}")

        st.markdown("---")

        # Display DataFrame
        st.subheader("📊 Interactive Data Catalog")
        st.dataframe(
            filtered_df[["Title", "Year", "Rating", "Popularity Score", "Overview"]].reset_index(drop=True),
            use_container_width=True
        )

    else:
        st.error("Failed to load movie data. Please check your TMDB API Key.")
else:
    st.info("💡 Please provide your TMDB API Key in the sidebar to load the interactive dashboard.")