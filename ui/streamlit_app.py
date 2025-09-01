"""
Used Car Model Encyclopedia - Streamlit Main Application
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os

# Add the project root to the system path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_helper import db_helper
from config.config import CAR_MANUFACTURERS, POPULAR_MODELS

# --- Page Settings ---
st.set_page_config(
    page_title="Used Car Model Encyclopedia",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Data Caching Functions ---
@st.cache_data(ttl=3600)  # 1-hour cache
def get_all_car_models():
    """Fetches a list of all car models from the DB."""
    return db_helper.get_car_models()

@st.cache_data(ttl=1800)  # 30-minute cache
def get_model_info(model_id):
    """Fetches all information for the selected model (market price, recalls, FAQ)."""
    if not model_id:
        return None, None, None

    # 1. Used car market price information (by year)
    price_query = '''
    SELECT year, AVG(avg_price) as avg_price, MIN(min_price) as min_price, MAX(max_price) as max_price, data_source
    FROM UsedCarPrice
    WHERE model_id = %s
    GROUP BY year, data_source
    ORDER BY year DESC
    '''
    price_df = db_helper.fetch_dataframe(price_query, [model_id])

    # 2. Recall information
    recall_df = db_helper.get_recall_info(model_id)

    # 3. FAQ information
    faq_query = "SELECT category, question, answer FROM FAQ WHERE model_id = %s"
    faq_df = db_helper.fetch_dataframe(faq_query, [model_id])

    return price_df, recall_df, faq_df

# --- UI Rendering Functions ---
def render_price_info(price_df):
    """Renders the market price information section."""
    st.subheader("📊 Used Car Market Price Information")
    if price_df.empty:
        st.info("Market price information for this model has not been collected yet.")
        return

    # Average price by data source
    latest_prices = price_df.sort_values('year', ascending=False).groupby('data_source').first()
    
    st.markdown("##### 📈 Average Price by Data Source (Latest Model Year)")
    cols = st.columns(len(latest_prices))
    for i, (source, data) in enumerate(latest_prices.iterrows()):
        with cols[i]:
            st.metric(label=f"{source} Average Price", value=f"{int(data['avg_price']):,} KRW")

    st.markdown("---")
    
    # Price chart by year
    st.markdown("##### 📅 Average Market Price Trend by Year")
    chart_df = price_df.groupby('year')['avg_price'].mean().reset_index()
    chart_df = chart_df.sort_values('year')
    
    fig = px.bar(
        chart_df,
        x='year',
        y='avg_price',
        text=chart_df['avg_price'].apply(lambda x: f"{int(x):,}"),
        labels={'year': "Year", 'avg_price': "Average Price (KRW)"},
        title="Average Used Car Price by Year"
    )
    fig.update_traces(textposition='outside')
    st.plotly_chart(fig, use_container_width=True)

def render_recall_info(recall_df):
    """Renders the recall information section."""
    st.subheader("🔧 Recall History")
    if recall_df.empty:
        st.success("✅ There is no recent recall history for this model.")
        return

    # Emoji by severity
    severity_map = {
        'Very Severe': '🔥🔥',
        'Severe': '🚨',
        'Moderate': '⚠️',
        'Minor': '💡'
    }
    
    for _, row in recall_df.iterrows():
        severity_icon = severity_map.get(row['severity_level'], '💡')
        with st.expander(f"{severity_icon} **[{row['recall_date']}]** {row['recall_title']}"):
            st.markdown(f"**- Severity:** {row['severity_level']}")
            st.markdown(f"**- Recall Reason:**")
            st.info(row['recall_reason'])

def render_faq_info(faq_df):
    """Renders the FAQ section."""
    st.subheader("❓ Frequently Asked Questions (FAQ)")
    if faq_df.empty:
        st.info("There are no FAQs for this model yet.")
        return

    categories = faq_df['category'].unique()
    selected_category = st.selectbox("Select Category", options=['All'] + list(categories))

    if selected_category != 'All':
        display_df = faq_df[faq_df['category'] == selected_category]
    else:
        display_df = faq_df

    for _, row in display_df.iterrows():
        with st.container():
            st.markdown(f"##### Q. {row['question']}")
            st.markdown(row['answer'])
            st.markdown("---")

# --- Main Application Execution ---
def main():
    st.title("🚗 Used Car Model Encyclopedia")
    st.markdown("Search for the car model you want to find and check all information such as **market price, recall history, and FAQ** at once.")

    # --- Sidebar: Model Selection ---
    st.sidebar.header("Model Search")
    models_df = get_all_car_models()

    if models_df.empty:
        st.sidebar.warning("There are no car models in the database. Please collect data first.")
        st.warning("No car data. Please run `python run.py crawl` to collect data.")
        return

    # Select manufacturer
    manufacturer = st.sidebar.selectbox(
        "Select Manufacturer",
        options=['All'] + list(models_df['manufacturer'].unique())
    )

    # Search or select model name
    if manufacturer != 'All':
        available_models = models_df[models_df['manufacturer'] == manufacturer]['model_name'].unique()
    else:
        available_models = models_df['model_name'].unique()
    
    selected_model_name = st.sidebar.selectbox(
        "Select Model Name",
        options=available_models,
        help="If you select a manufacturer first, the model list will be filtered."
    )

    # --- Main Screen: Display Selected Model Information ---
    if selected_model_name:
        # Get information for the selected model
        model_data = models_df[models_df['model_name'] == selected_model_name].iloc[0]
        model_id = model_data['model_id']
        
        st.header(f"{model_data['manufacturer']} {model_data['model_name']}")
        
        # Display basic information
        col1, col2, col3 = st.columns(3)
        col1.metric("Segment", model_data.get('segment', '-'))
        col2.metric("Fuel Type", model_data.get('fuel_type', '-'))
        col3.metric("Release Year", str(model_data.get('release_year', '-')))
        
        st.markdown("---")

        # Load and display detailed information (market price, recalls, FAQ)
        with st.spinner(f"Loading all information for the '{selected_model_name}' model..."):
            price_df, recall_df, faq_df = get_model_info(model_id)

        # Separate information with tabs
        tab1, tab2, tab3 = st.tabs(["📊 Market Price Information", "🔧 Recall History", "❓ FAQ"])

        with tab1:
            render_price_info(price_df)
        with tab2:
            render_recall_info(recall_df)
        with tab3:
            render_faq_info(faq_df)
    else:
        st.info("Please select a car model to view from the sidebar.")

if __name__ == "__main__":
    main()