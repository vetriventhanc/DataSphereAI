import streamlit as st

from frontend.services.dataset_service import upload_dataset


def render_upload_component():

    st.subheader("Upload New Dataset")

    uploaded_file = st.file_uploader(
        "Choose your dataset",
        type=["csv", "xlsx", "json"],
        help="Maximum file size: 100 MB"
    )

    if uploaded_file is None:
        return False

    st.write("Selected file:", uploaded_file.name)

    st.write(
        f"File size: {uploaded_file.size / 1024:.2f} KB"
    )

    if st.button(
        "Upload Dataset",
        type="primary"
    ):

        with st.spinner("Processing dataset..."):

            result = upload_dataset(uploaded_file)

        if result.get("success"):

            st.success(
                result.get(
                    "message",
                    "Dataset uploaded successfully."
                )
            )

            st.json(result.get("data", {}))

            return True

        else:

            st.error(
                result.get(
                    "detail",
                    result.get("error", "Dataset upload failed.")
                )
            )

    return False