import streamlit as st
import requests
import os
from datetime import datetime

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Brydge",
    page_icon="🧠",
    layout="wide",
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []


def check_backend_health():
    """Check if backend is accessible"""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def search_knowledge(query: str):
    """Search the knowledge base"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/api/query/search",
            json={"query": query, "limit": 5},
            timeout=30,
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"Error: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


# Sidebar
with st.sidebar:
    st.title("Brydge")
    st.markdown("---")
    
    # Backend status
    backend_healthy = check_backend_health()
    status_icon = "🟢" if backend_healthy else "🔴"
    status_text = "Connected" if backend_healthy else "Disconnected"
    st.markdown(f"**Backend Status:** {status_icon} {status_text}")
    
    st.markdown("---")
    
    # Navigation
    st.markdown("### Quick Links")
    st.page_link("app.py", label="Home", icon="🏠")
    st.markdown("---")
    
    # Info
    st.markdown("### ℹ️ About")
    st.markdown("""
    This platform helps you search across:
    - GitHub repositories
    - Jira tickets
    - Confluence docs
    - Slack messages
    
    Ask questions in natural language!
    """)

# Main content
st.title("Brydge")
st.markdown("### Ask questions about your engineering knowledge base")

# Display backend status warning if not connected
if not backend_healthy:
    st.error("Cannot connect to backend. Make sure the backend is running on " + BACKEND_URL)
    st.info("Run: `docker-compose up` or check your backend logs")
    st.stop()

# Search interface
st.markdown("---")

# Input area
query = st.text_input(
    "What would you like to know?",
    placeholder="e.g., How do I set up authentication in our app? What's the latest on the API migration?",
    key="search_input",
)

col1, col2, col3 = st.columns([1, 1, 4])
with col1:
    search_button = st.button("Search", type="primary", use_container_width=True)
with col2:
    clear_button = st.button("Clear", use_container_width=True)

if clear_button:
    st.session_state.messages = []
    st.rerun()

# Search logic
if search_button and query:
    with st.spinner("Searching knowledge base..."):
        result = search_knowledge(query)
        
        # Add to message history
        st.session_state.messages.append({
            "query": query,
            "result": result,
            "timestamp": datetime.now(),
        })

# Display results
st.markdown("---")

if st.session_state.messages:
    st.markdown("## Search History")
    
    for i, msg in enumerate(reversed(st.session_state.messages)):
        with st.expander(f"🔍 {msg['query']}", expanded=(i == 0)):
            st.markdown(f"**Asked:** {msg['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
            
            if "error" in msg["result"]:
                st.error(f"Error: {msg['result']['error']}")
            else:
                # Display answer
                if "answer" in msg["result"]:
                    st.markdown("### 🤖 Answer")
                    st.markdown(msg["result"]["answer"])
                
                # Display sources
                if "sources" in msg["result"] and msg["result"]["sources"]:
                    st.markdown("### 📚 Sources")
                    for j, source in enumerate(msg["result"]["sources"], 1):
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.markdown(f"""
                            **{j}. {source.get('title', 'Untitled')}**  
                            *Source: {source.get('source', 'Unknown').upper()}*  
                            {source.get('content', '')[:200]}...
                            """)
                        with col2:
                            if source.get('url'):
                                st.link_button("🔗 View", source['url'])
                
                # Display debug info in development
                if os.getenv("ENVIRONMENT") == "development":
                    with st.expander("🐛 Debug Info"):
                        st.json(msg["result"])
else:
    # Welcome message
    st.info("Welcome! Start by asking a question about your codebase, documentation, or past discussions.")
    
    # Example queries
    st.markdown("### Example Questions")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        - How do I deploy the frontend?
        - What's the status of the API migration project?
        - Show me recent bugs related to authentication
        """)
    
    with col2:
        st.markdown("""
        - Where is the database schema documented?
        - What did we decide about microservices architecture?
        - Find discussions about Redis caching
        """)