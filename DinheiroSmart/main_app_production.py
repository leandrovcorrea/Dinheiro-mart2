import streamlit as st
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize production infrastructure
def init_production_app():
    """Initialize production-ready application"""
    
    # Set page config first
    st.set_page_config(
        page_title="Dinheiro $mart - Professional",
        page_icon="💰",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize database
    try:
        from config.database import init_db
        init_db()
    except Exception as e:
        st.error(f"Database initialization failed: {e}")
        st.stop()
    
    # Initialize monitoring
    if os.getenv('ENABLE_MONITORING', 'true').lower() == 'true':
        try:
            from config.monitoring import monitoring
            monitoring.update_system_metrics()
        except Exception as e:
            st.warning(f"Monitoring initialization failed: {e}")
    
    # Initialize cache
    try:
        from config.cache import cache, warm_cache
        warm_cache()
    except Exception as e:
        st.warning(f"Cache initialization failed: {e}")
    
    # Legal compliance
    from legal.disclaimer import require_disclaimer_acceptance
    require_disclaimer_acceptance()

def main():
    """Main application entry point"""
    
    # Initialize production infrastructure
    init_production_app()
    
    # Import and run main app
    try:
        from app import main as run_app
        run_app()
    except Exception as e:
        st.error(f"Application error: {e}")
        
        # Log error for monitoring
        try:
            from config.monitoring import monitoring
            monitoring.record_error(type(e).__name__)
        except:
            pass

if __name__ == "__main__":
    main()