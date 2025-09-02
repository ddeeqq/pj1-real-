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
    page_title="중고차 모델 백과사전",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Data Caching Functions ---
@st.cache_data(ttl=3600)  # 1-hour cache
def get_all_car_models():
    """데이터베이스에서 모든 차량 모델 목록을 가져옵니다."""
    return db_helper.get_car_models()

@st.cache_data(ttl=1800)  # 30-minute cache
def get_model_info(model_id):
    """선택된 모델의 모든 정보(시세, 리콜, FAQ)를 가져옵니다."""
    if not model_id:
        return None, None, None

    # numpy int64를 Python int로 변환
    model_id = int(model_id) if hasattr(model_id, 'item') else int(model_id)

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
    """시세 정보 섹션을 렌더링합니다."""
    st.subheader("📊 중고차 시세 정보")
    if price_df.empty:
        st.info("이 모델의 시세 정보가 아직 수집되지 않았습니다.")
        return

    # Average price by data source
    latest_prices = price_df.sort_values('year', ascending=False).groupby('data_source').first()
    
    st.markdown("##### 📈 데이터 소스별 평균 가격 (최신 연식)")
    cols = st.columns(len(latest_prices))
    for i, (source, data) in enumerate(latest_prices.iterrows()):
        with cols[i]:
            st.metric(label=f"{source} 평균가격", value=f"{int(data['avg_price']):,}원")

    st.markdown("---")
    
    # Price chart by year
    st.markdown("##### 📅 연도별 평균 시세 동향")
    chart_df = price_df.groupby('year')['avg_price'].mean().reset_index()
    chart_df = chart_df.sort_values('year')
    
    fig = px.bar(
        chart_df,
        x='year',
        y='avg_price',
        text=chart_df['avg_price'].apply(lambda x: f"{int(x):,}"),
        labels={'year': "연식", 'avg_price': "평균가격(원)"},
        title="연도별 중고차 평균 시세"
    )
    fig.update_traces(textposition='outside')
    st.plotly_chart(fig, use_container_width=True)

def render_recall_info(recall_df):
    """리콜 정보 섹션을 렌더링합니다."""
    st.subheader("🔧 리콜 이력")
    if recall_df.empty:
        st.success("✅ 이 모델의 최근 리콜 이력이 없습니다.")
        return

    # Emoji by severity
    severity_map = {
        'Very Severe': '🔥🔥',
        'Severe': '🚨', 
        'Moderate': '⚠️',
        'Minor': '💡',
        '매우심각': '🔥🔥',
        '심각': '🚨',
        '보통': '⚠️', 
        '경미': '💡'
    }
    
    for _, row in recall_df.iterrows():
        severity_icon = severity_map.get(row['severity_level'], '💡')
        with st.expander(f"{severity_icon} **[{row['recall_date']}]** {row['recall_title']}"):
            st.markdown(f"**- 심각도:** {row['severity_level']}")
            st.markdown(f"**- 리콜 사유:**")
            st.info(row['recall_reason'])

def render_faq_info(faq_df):
    """FAQ 섹션을 렌더링합니다."""
    st.subheader("❓ 자주 묻는 질문 (FAQ)")
    if faq_df.empty:
        st.info("이 모델에 대한 FAQ가 아직 없습니다.")
        return

    categories = faq_df['category'].unique()
    selected_category = st.selectbox("카테고리 선택", options=['전체'] + list(categories))

    if selected_category != '전체':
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
    st.title("🚗 중고차 모델 백과사전")
    st.markdown("원하는 차량 모델을 검색하여 **시세, 리콜 이력, FAQ** 등 모든 정보를 한번에 확인하세요.")

    # --- Sidebar: Model Selection ---
    st.sidebar.header("모델 검색")
    models_df = get_all_car_models()

    if models_df.empty:
        st.sidebar.warning("데이터베이스에 차량 모델이 없습니다. 먼저 데이터를 수집해주세요.")
        st.warning("차량 데이터가 없습니다. `python run.py crawl`을 실행하여 데이터를 수집하세요.")
        return

    # Select manufacturer
    manufacturer = st.sidebar.selectbox(
        "제조사 선택",
        options=['전체'] + list(models_df['manufacturer'].unique())
    )

    # Search or select model name
    if manufacturer != '전체':
        available_models = models_df[models_df['manufacturer'] == manufacturer]['model_name'].unique()
    else:
        available_models = models_df['model_name'].unique()
    
    selected_model_name = st.sidebar.selectbox(
        "모델명 선택",
        options=available_models,
        help="제조사를 먼저 선택하면 모델 목록이 필터링됩니다."
    )

    # --- Main Screen: Display Selected Model Information ---
    if selected_model_name:
        # Get information for the selected model
        model_data = models_df[models_df['model_name'] == selected_model_name].iloc[0]
        model_id = int(model_data['model_id'])
        
        st.header(f"{model_data['manufacturer']} {model_data['model_name']}")
        
        # Display basic information
        col1, col2, col3 = st.columns(3)
        col1.metric("세그먼트", model_data.get('segment', '-'))
        col2.metric("연료 타입", model_data.get('fuel_type', '-'))
        col3.metric("출시 연도", str(model_data.get('release_year', '-')))
        
        st.markdown("---")

        # Load and display detailed information (market price, recalls, FAQ)
        with st.spinner(f"'{selected_model_name}' 모델의 모든 정보를 불러오는 중..."):
            price_df, recall_df, faq_df = get_model_info(model_id)

        # Separate information with tabs
        tab1, tab2, tab3 = st.tabs(["📊 시세 정보", "🔧 리콜 이력", "❓ FAQ"])

        with tab1:
            render_price_info(price_df)
        with tab2:
            render_recall_info(recall_df)
        with tab3:
            render_faq_info(faq_df)
    else:
        st.info("사이드바에서 조회할 차량 모델을 선택해주세요.")

if __name__ == "__main__":
    main()