import pandas as pd
import streamlit as st


def render_dataset_table(datasets):

    if not datasets:
        st.info("No datasets available.")
        return

    records = []

    for dataset in datasets:

        records.append({
            "Dataset Name": dataset.get("original_filename"),
            "Format": dataset.get("file_type", "").upper(),
            "Rows": dataset.get("rows"),
            "Columns": dataset.get("columns"),
            "Size (KB)": round(
                dataset.get("file_size", 0) / 1024,
                2
            ),
            "Source": dataset.get("source"),
            "Status": dataset.get("status"),
            "Uploaded": dataset.get("uploaded_at", "")[:10]
        })

    dataframe = pd.DataFrame(records)

    st.dataframe(
        dataframe,
        width="stretch",
        hide_index=True
    )