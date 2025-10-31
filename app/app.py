import streamlit as st
import requests

# Custom CSS for modern look
st.markdown("""
    <style>
        .main { background-color: #f8f9fa; color: #333; }
        .header {
            background: linear-gradient(135deg, #4B8BBE, #6c757d);
            padding: 20px;
            border-radius: 10px;
            color: white;
            text-align: center;
            margin-bottom: 20px;
        }
        .stContainer {
            background-color: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .stButton button {
            background-color: #4B8BBE;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 10px 20px;
            font-size: 16px;
            transition: background-color 0.3s;
        }
        .stButton button:hover { background-color: #3a7ca5; }
        .stSuccess { background-color: #d4edda; color: #155724;
          border: 1px solid #c3e6cb; border-radius: 5px; padding: 10px; }
        .stError { background-color: #f8d7da; color: #721c24;
          border: 1px solid #f5c6cb; border-radius: 5px; padding: 10px; }
        .stInfo { background-color: #d1ecf1; color: #0c5460;
          border: 1px solid #bee5eb; border-radius: 5px; padding: 10px; }
        .stWarning { background-color: #fff3cd; color: #856404;
          border: 1px solid #ffeaa7; border-radius: 5px; padding: 10px; }
        .stTextArea textarea { border: 2px solid #4B8BBE; border-radius: 5px; padding: 10px; }
        .stExpander { border: 1px solid #dee2e6; border-radius: 5px; }
        .footer {
            background-color: #4B8BBE;
            color: white;
            padding: 10px;
            text-align: center;
            border-radius: 10px;
            margin-top: 20px;
        }
        h3 { color: #4B8BBE; }
        .markdown-text { color: #6c757d; }
        .stSpinner { color: #4B8BBE; }
    </style>
""", unsafe_allow_html=True)

st.set_page_config(
    page_title="Contract Intelligence Frontend",
    page_icon="🤖",
    layout="wide"
)

# Header section
st.markdown("""
    <div class='header'>
        <h1>🤖 Contract Intelligence Assistant</h1>
        <p>Upload your contracts, extract fields, ask questions, and audit clauses with AI assistance.</p>
    </div>
""", unsafe_allow_html=True)

# Sidebar: Admin/Diagnostics tools
st.sidebar.header("Admin/Diagnostics")
if st.sidebar.button("Check API Health"):
    try:
        res = requests.get("http://localhost:8000/healthz")
        st.sidebar.success(res.json())
    except:
        st.sidebar.error("API Health check failed.")

if st.sidebar.button("Show API Metrics"):
    try:
        res = requests.get("http://localhost:8000/metrics")
        st.sidebar.info(res.json())
    except:
        st.sidebar.error("API Metrics fetch failed.")

if st.sidebar.button("Open Swagger Docs"):
    st.sidebar.markdown('[Docs](http://localhost:8000/docs)')

# Session state for latest document
if 'last_doc_id' not in st.session_state:
    st.session_state['last_doc_id'] = None

# Upload PDF
st.subheader("📄 Upload Contract PDF")
uploaded_file = st.file_uploader("Upload PDF", type=["pdf"], label_visibility="collapsed")

if uploaded_file:
    with st.spinner("Uploading and processing your contract..."):
        files = {"files": uploaded_file}
        resp = requests.post("http://localhost:8000/ingest", files=files)
        if resp.ok:
            doc_id = resp.json()["document_ids"][0]
            st.session_state['last_doc_id'] = doc_id
            st.success(f"✅ Uploaded successfully! Document ID: `{doc_id}`")
        else:
            st.error("❌ Upload failed. Please check the file format and try again.")

if st.session_state['last_doc_id']:
    st.markdown(f"<div class='markdown-text'>**Current Document ID:** `{st.session_state['last_doc_id']}`</div>", unsafe_allow_html=True)
    st.markdown("---")

    col_left, col_right = st.columns([1, 1])
    # Extract Fields
    with col_left:
        st.markdown("### 🔍 Extract Fields")
        if st.button("Extract Fields", key="extract"):
            payload = {"document_id": st.session_state['last_doc_id']}
            with st.spinner("Extracting fields..."):
                try:
                    resp = requests.post("http://localhost:8000/extract", json=payload)
                    resp.raise_for_status()
                    fields = resp.json()
                    st.success("✅ Extracted Fields:")
                    for key, val in fields.items():
                        display_val = val if val else "N/A"
                        st.markdown(f"<div class='markdown-text'>**{key.replace('_', ' ').capitalize()}:** {display_val}</div>", unsafe_allow_html=True)
                except Exception as e:
                    st.error("❌ Failed to extract fields.")
                    st.write(str(e))
    # Audit Clauses
    with col_right:
        st.markdown("### ⚖️ Audit Clauses")
        if st.button("Audit Clauses", key="audit"):
            payload = {"document_id": st.session_state['last_doc_id']}
            with st.spinner("Auditing contract..."):
                try:
                    resp = requests.post("http://localhost:8000/audit", json=payload)
                    resp.raise_for_status()
                    audit_resp = resp.json()
                    findings = audit_resp.get("findings", [])
                    if findings:
                        st.success("🔍 Audit Findings:")
                        for f in findings:
                            with st.expander(f"⚠️ {f.get('finding', 'Finding')}"):
                                st.markdown(f"<div class='markdown-text'>**Severity:** {f.get('severity','N/A')}</div>", unsafe_allow_html=True)
                                st.markdown(f"<div class='markdown-text'>**Evidence:** {f.get('evidence_span','N/A')}</div>", unsafe_allow_html=True)
                    else:
                        st.info("ℹ️ No risky clauses detected.")
                except Exception as e:
                    st.error("❌ Failed to audit contract.")
                    st.write(str(e))

    st.markdown("---")
    # Q&A Section
    st.markdown("### 💬 Q&A")
    st.markdown("<div style='text-align: center;'>", unsafe_allow_html=True)
    query = st.text_area("Ask a question about your contract", key="query", max_chars=500, height=100)

    if st.button("Ask", key="ask"):
        doc_id = st.session_state['last_doc_id']
        if not query.strip():
            st.warning("⚠️ Please enter your question.")
        else:
            payload = {"document_id": doc_id, "question": query}
            with st.spinner("Getting answer..."):
                try:
                    resp = requests.post("http://localhost:8000/ask", json=payload)
                    resp.raise_for_status()
                    result = resp.json()
                    answer = result.get("answer", "No answer found.")
                    citations = result.get("citations", [])
                    st.success(f"🤖 {answer}")
                    # --- Assignment compliance: show retrieved chunk citations ---
                    if citations:
                        st.markdown("**Citations (retrieved context):**")
                        for c in citations:
                            chunk_id = c.get("chunk_id", "")
                            char_range = c.get("char_range", ["", ""])
                            st.markdown(f"- Chunk ID: `{chunk_id}`, Range: `{char_range[0]}–{char_range[1]}`")
                except Exception as e:
                    st.error("❌ Failed to retrieve answer.")
                    st.write(str(e))
    st.markdown("</div>", unsafe_allow_html=True)

# Footer
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("""
    <div class='footer'>
        <p>📧 Contact: nikkhildehal@gmail.com</p>
    </div>
""", unsafe_allow_html=True)
