import streamlit as st

from frontend.components.header import render_header
from frontend.components.metrics import render_metric_cards
from frontend.services.health_service import get_backend_health


st.set_page_config(
    page_title="DataSphere AI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)


render_header(
    "DataSphere AI",
    "Unified Data Science, Machine Learning and AI Platform"
)


# Backend connection status

health = get_backend_health()

if health.get("status") == "healthy":

    st.success("Backend connected successfully")

    backend_status = "Online"

else:

    st.error("Backend connection unavailable")

    backend_status = "Offline"


# Overview metrics

metrics = [
    {
        "label": "Datasets",
        "value": "0",
        "delta": "No datasets yet"
    },
    {
        "label": "ML Models",
        "value": "0",
        "delta": "No models trained"
    },
    {
        "label": "Experiments",
        "value": "0",
        "delta": "No experiments yet"
    },
    {
        "label": "Backend",
        "value": backend_status,
        "delta": "Live connection"
    }
]

render_metric_cards(metrics)


st.divider()


# Platform introduction

st.subheader("Welcome to DataSphere AI")

st.write(
    """
    DataSphere AI is an integrated Data Science platform designed
    to support the complete analytical workflow.

    Upload datasets, clean data, explore patterns, perform
    statistical analysis, train Machine Learning models and
    generate intelligent insights.
    """
)


# Main modules

st.subheader("Platform Modules")

col1, col2, col3 = st.columns(3)

with col1:

    st.info("### 📁 Data Management")

    st.write(
        "Import, explore, validate and clean datasets."
    )

with col2:

    st.info("### 📊 Data Analytics")

    st.write(
        "Perform EDA, statistical analysis and visualization."
    )

with col3:

    st.info("### 🤖 Machine Learning")

    st.write(
        "Build, train and evaluate predictive models."
    )


col4, col5, col6 = st.columns(3)

with col4:

    st.info("### 🔮 Prediction Center")

    st.write(
        "Perform forecasting and predictive analytics."
    )

with col5:

    st.info("### 🧠 AI Laboratory")

    st.write(
        "Explore NLP, Deep Learning and recommendation systems."
    )

with col6:

    st.info("### 📄 Reports")

    st.write(
        "Generate and export analytical reports."
    )


st.divider()


# Backend information

with st.expander("Backend Information"):

    if health.get("status") == "healthy":

        st.json(health)

    else:

        st.warning(
            "Start the FastAPI backend to see connection details."
        )


st.caption(
    "DataSphere AI | Development Version 1.0.0"
)