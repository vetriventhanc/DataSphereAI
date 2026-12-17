import streamlit as st


def render_metric_cards(metrics):

    columns = st.columns(len(metrics))

    for column, metric in zip(columns, metrics):

        with column:

            st.metric(
                label=metric["label"],
                value=metric["value"],
                delta=metric.get("delta")
            )