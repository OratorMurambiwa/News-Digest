import streamlit as st
from datetime import datetime, timedelta
from news_fetcher import NewsFetcher
from processor import NewsProcessor
import time

# Page config
st.set_page_config(
    page_title="News Digest Agent",
    layout="wide"
)

# Initialize session state
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = None
if 'news_data' not in st.session_state:
    st.session_state.news_data = None

def fetch_and_process_news():
    """Fetch and process all news"""
    with st.spinner("Fetching and processing news..."):
        # Fetch news
        fetcher = NewsFetcher()
        raw_news = fetcher.fetch_all_news()
        
        # Process news
        processor = NewsProcessor(similarity_threshold=0.7)
        processed_news = {}
        
        for category, articles in raw_news.items():
            processed_news[category] = processor.process_category(articles, top_n=10)
        
        st.session_state.news_data = processed_news
        st.session_state.last_refresh = datetime.now()
        
        return processed_news

def should_auto_refresh():
    """Check if 3 hours have passed since last refresh"""
    if st.session_state.last_refresh is None:
        return True
    
    time_diff = datetime.now() - st.session_state.last_refresh
    return time_diff > timedelta(hours=3)

def display_article(article, index):
    """Display a single article"""
    st.markdown(f"### {index}. {article['title']}")
    st.markdown(f"**{article['source']}** • {article['published'].strftime('%B %d, %Y at %I:%M %p')}")
    st.markdown(f"{article['summary']}")
    st.markdown(f"[Read full article →]({article['link']})")
    st.divider()

# Main app
st.title("News Digest Agent")
st.markdown("*Autonomous news aggregator with deduplication, ranking, and extractive summarization*")

# Header with refresh button
col1, col2 = st.columns([3, 1])

with col1:
    if st.session_state.last_refresh:
        last_update = st.session_state.last_refresh.strftime('%B %d, %Y at %I:%M %p')
        st.caption(f"Last updated: {last_update}")
        
        # Show time until next auto-refresh
        if st.session_state.last_refresh:
            time_since = datetime.now() - st.session_state.last_refresh
            hours_remaining = 3 - (time_since.total_seconds() / 3600)
            if hours_remaining > 0:
                st.caption(f"Next auto-refresh in: {hours_remaining:.1f} hours")
    else:
        st.caption("Not yet loaded")

with col2:
    if st.button("Refresh Now", use_container_width=True):
        fetch_and_process_news()
        st.rerun()

# Auto-refresh check
if should_auto_refresh():
    fetch_and_process_news()

# Display news
if st.session_state.news_data:
    # Category tabs
    tabs = st.tabs(["World", "Business", "Tech", "Science"])
    
    categories = ["World", "Business", "Tech", "Science"]
    
    for tab, category in zip(tabs, categories):
        with tab:
            articles = st.session_state.news_data.get(category, [])
            
            if articles:
                st.markdown(f"### Top {len(articles)} {category} Headlines")
                st.markdown("---")
                
                for idx, article in enumerate(articles, 1):
                    display_article(article, idx)
            else:
                st.info(f"No {category.lower()} news available at the moment.")
else:
    st.info("Click 'Refresh Now' to load the latest news!")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; font-size: 0.85em;'>
    <p>News aggregated from BBC, CNN, Reuters, TechCrunch, Bloomberg, and more</p>
    <p>Powered by extractive summarization (TextRank) • Auto-refreshes every 3 hours</p>
</div>
""", unsafe_allow_html=True)