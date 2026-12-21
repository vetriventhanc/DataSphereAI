import streamlit as st
import pandas as pd

from frontend.services.dataset_service import (
    get_datasets,
    get_dataset_preview,
)

from frontend.services.ml_service import (
    train_model,
    get_trained_models,
)


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Machine Learning Studio | DataSphereAI",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 Machine Learning Studio")

st.caption(
    "Train, evaluate, manage and deploy machine learning models."
)

st.divider()


# --------------------------------------------------
# Load Dataset List
# --------------------------------------------------

@st.cache_data(ttl=30)
def load_datasets():

    response = get_datasets()

    if not response or not response.get("success", True):
        return []

    if isinstance(response, list):
        return response

    return response.get(
        "datasets",
        response.get("data", []),
    )


datasets = load_datasets()


if not datasets:

    st.warning(
        "No datasets found. Upload a dataset using Data Ingestion first."
    )

    st.stop()


# --------------------------------------------------
# Dataset Selection
# --------------------------------------------------

st.subheader("1. Select Dataset")

dataset_options = {}

for dataset in datasets:

    dataset_id = dataset.get("dataset_id")

    if dataset_id:

        filename = dataset.get(
            "original_filename",
            dataset.get("filename", dataset_id),
        )

        dataset_options[
            f"{filename} | {dataset_id[:8]}"
        ] = dataset_id


if not dataset_options:

    st.error("Unable to identify available datasets.")

    st.stop()


selected_label = st.selectbox(
    "Choose dataset",
    list(dataset_options.keys()),
)

dataset_id = dataset_options[selected_label]


# --------------------------------------------------
# Dataset Preview
# --------------------------------------------------

preview_response = get_dataset_preview(
    dataset_id,
    limit=10,
)

if (
    not preview_response
    or preview_response.get("success") is False
    or "data" not in preview_response
):
    st.error(
        preview_response.get(
            "error",
            "Unable to load dataset preview.",
        )
    )

    st.stop()


preview_data = preview_response.get("data", preview_response)

preview_records = preview_data.get(
    "preview",
    [],
)

if not preview_records:

    st.warning("Dataset preview is unavailable.")

    st.stop()


preview_df = pd.DataFrame(preview_records)

st.subheader("Dataset Preview")

st.dataframe(
    preview_df,
    use_container_width=True,
)

metric1, metric2, metric3 = st.columns(3)

metric1.metric(
    "Preview rows",
    len(preview_df),
)

metric2.metric(
    "Total columns",
    len(preview_df.columns),
)

metric3.metric(
    "Dataset",
    "Loaded",
)


st.divider()


# --------------------------------------------------
# Training Configuration
# --------------------------------------------------

st.subheader("2. Model Training Configuration")

with st.form("ml_training_form"):

    target_column = st.selectbox(
        "Select target column",
        preview_df.columns.tolist(),
    )

    model_type = st.selectbox(
        "Select algorithm",
        [
            "random_forest",
            "logistic_regression",
            "linear_regression",
        ],
        format_func=lambda value: value.replace(
            "_", " "
        ).title(),
    )

    test_size = st.slider(
        "Testing data percentage",
        min_value=10,
        max_value=40,
        value=20,
        step=5,
    )

    random_state = st.number_input(
        "Random state",
        min_value=0,
        max_value=9999,
        value=42,
    )

    model_name = st.text_input(
        "Model name",
        placeholder="Example: Retail Category Classifier",
    )

    train_button = st.form_submit_button(
        "🚀 Train Machine Learning Model",
        use_container_width=True,
    )


# --------------------------------------------------
# Model Training
# --------------------------------------------------

if train_button:

    with st.spinner(
        "Training your machine learning model..."
    ):

        response = train_model(
            dataset_id=dataset_id,
            target_column=target_column,
            model_type=model_type,
            test_size=test_size / 100,
            random_state=int(random_state),
            model_name=model_name.strip() or None,
        )

    if response.get("success"):

        st.success(
            response.get(
                "message",
                "Model trained successfully.",
            )
        )

        summary = response.get(
            "training_summary",
            {},
        )

        st.session_state["latest_ml_training"] = summary

    else:

        st.error(
            response.get(
                "error",
                response.get(
                    "detail",
                    "Model training failed.",
                ),
            )
        )


# --------------------------------------------------
# Training Results
# --------------------------------------------------

summary = st.session_state.get(
    "latest_ml_training"
)

if summary:

    st.divider()

    st.subheader("3. Training Results")

    result1, result2, result3 = st.columns(3)

    result1.metric(
        "Training rows",
        summary.get("training_rows", 0),
    )

    result2.metric(
        "Testing rows",
        summary.get("testing_rows", 0),
    )

    result3.metric(
        "Features",
        summary.get("feature_count", 0),
    )

    st.write(
        f"**Model:** {summary.get('model_name', 'N/A')}"
    )

    st.write(
        f"**Algorithm:** {summary.get('algorithm', 'N/A')}"
    )

    st.write(
        f"**Task:** {summary.get('task_type', 'N/A').title()}"
    )

    st.write(
        f"**Target:** {summary.get('target_column', 'N/A')}"
    )

    metrics = summary.get("metrics", {})

    st.subheader("Evaluation Metrics")

    if "accuracy" in metrics:

        st.metric(
            "Accuracy",
            f"{metrics['accuracy']:.2%}",
        )

        if "classification_report" in metrics:

            report = metrics["classification_report"]

            report_df = pd.DataFrame(report).transpose()

            st.write("Classification Report")

            st.dataframe(
                report_df,
                use_container_width=True,
            )

        if "confusion_matrix" in metrics:

            st.write("Confusion Matrix")

            matrix = pd.DataFrame(
                metrics["confusion_matrix"]
            )

            st.dataframe(
                matrix,
                use_container_width=True,
            )

    else:

        for metric_name, metric_value in metrics.items():

            if isinstance(metric_value, (int, float)):

                st.metric(
                    metric_name.replace(
                        "_", " "
                    ).title(),
                    round(metric_value, 4),
                )

    st.info(
        f"Model ID: {summary.get('model_id', 'N/A')}"
    )


st.divider()


# --------------------------------------------------
# Model Registry
# --------------------------------------------------

st.subheader("4. Trained Model Registry")

if st.button("🔄 Refresh Model Registry"):

    st.cache_data.clear()

    st.rerun()


registry_response = get_trained_models()

if registry_response.get("success"):

    registered_models = registry_response.get(
        "models",
        [],
    )

    if registered_models:

        registry_df = pd.DataFrame(
            registered_models
        )

        display_columns = [
            "model_id",
            "model_name",
            "algorithm",
            "task_type",
            "target_column",
            "accuracy",
            "status",
            "created_at",
        ]

        available_columns = [
            column
            for column in display_columns
            if column in registry_df.columns
        ]

        st.dataframe(
            registry_df[available_columns],
            use_container_width=True,
        )

    else:

        st.info("No trained models found.")

else:

    st.error(
        registry_response.get(
            "error",
            "Unable to retrieve model registry.",
        )
    )