import streamlit as st
import pandas as pd

from frontend.services.dataset_service import (
    get_datasets,
    get_dataset_preview,
)

from frontend.services.ml_service import (
    train_model,
    get_trained_models,
    get_model_details,
    generate_predictions,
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
    "Train, evaluate, manage and generate predictions "
    "using machine learning models."
)

st.divider()


# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def extract_models(response):

    if not isinstance(response, dict):
        return []

    models = response.get("models", [])

    if not models:
        data = response.get("data", {})
        if isinstance(data, dict):
            models = data.get("models", [])

    return models if isinstance(models, list) else []


def extract_model_details(response):

    if not isinstance(response, dict):
        return {}

    return (
        response.get("model")
        or response.get("data", {}).get("model")
        or response.get("data")
        or {}
    )


# --------------------------------------------------
# Load Dataset List
# --------------------------------------------------

@st.cache_data(ttl=30)
def load_datasets():

    response = get_datasets()

    if not response or response.get("success") is False:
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


preview_data = preview_response.get(
    "data",
    preview_response,
)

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

            report_df = pd.DataFrame(
                metrics["classification_report"]
            ).transpose()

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

    st.rerun()


registry_response = get_trained_models()

registered_models = extract_models(
    registry_response
)

if registry_response.get("success"):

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


# --------------------------------------------------
# Prediction Workspace
# --------------------------------------------------

st.divider()

st.subheader("5. Model Prediction Workspace")

st.write(
    "Select a trained model, enter new feature values "
    "and generate predictions."
)

if not registered_models:

    st.info("Train a model first to enable predictions.")

else:

    available_models = [
        model
        for model in registered_models
        if model.get("status") == "trained"
    ]

    if not available_models:

        st.warning(
            "No active trained models are available for prediction."
        )

    else:

        model_options = {}

        for model in available_models:

            model_id = model.get("model_id")

            if model_id:

                label = (
                    f"{model.get('model_name', 'Unnamed Model')} "
                    f"| {model.get('algorithm', 'N/A')} "
                    f"| {model_id[:8]}"
                )

                model_options[label] = model_id

        selected_model_label = st.selectbox(
            "Select trained model",
            list(model_options.keys()),
            key="prediction_model_selection",
        )

        selected_model_id = model_options[selected_model_label]

        # Retrieve model details
        details_response = get_model_details(selected_model_id)

        if not details_response:

            st.error("Unable to retrieve model details.")

        elif details_response.get("error"):

            st.error(details_response["error"])

        else:

            # API may return the model directly or inside a data object.
            model_details = details_response.get(
                "data",
                details_response,
            )

            if "model" in model_details and isinstance(
                model_details["model"], dict
            ):
                model_details = model_details["model"]

            feature_columns = model_details.get(
                "feature_columns",
                [],
            )

            target_name = model_details.get(
                "target_column",
                "Target",
            )

            st.success(
                f"Selected model: "
                f"{model_details.get('model_name', 'Trained Model')}"
            )

            st.caption(
                f"Target column: {target_name} | "
                f"Required features: {len(feature_columns)}"
            )

            # Prediction inputs
            if not feature_columns:

                st.error(
                    "Feature information is unavailable for this model."
                )

            else:

                st.markdown("### Enter Prediction Data")

                st.caption(
                    "Enter values for every required feature. "
                    "You can add multiple records."
                )

                input_data = {}

                for column in feature_columns:

                    sample_value = None

                    if column in preview_df.columns:

                        sample = preview_df[column].dropna()

                        if not sample.empty:
                            sample_value = sample.iloc[0]

                    if isinstance(
                        sample_value,
                        (int, float)
                    ) and not isinstance(sample_value, bool):

                        input_data[column] = float(sample_value)

                    else:

                        input_data[column] = (
                            str(sample_value)
                            if sample_value is not None
                            else ""
                        )

                input_df = pd.DataFrame([input_data])

                edited_df = st.data_editor(
                    input_df,
                    num_rows="dynamic",
                    use_container_width=True,
                    key=f"prediction_editor_{selected_model_id}",
                )

                # Generate predictions
                if st.button(
                    "🔮 Generate Predictions",
                    type="primary",
                    use_container_width=True,
                ):

                    records = edited_df.to_dict(orient="records")

                    if not records:

                        st.warning(
                            "Enter at least one prediction record."
                        )

                    elif edited_df.isnull().any().any():

                        st.error(
                            "Please fill in all required feature values."
                        )

                    else:

                        with st.spinner(
                            "Generating predictions..."
                        ):

                            prediction_response = generate_predictions(
                                model_id=selected_model_id,
                                records=records,
                            )

                        if prediction_response.get("success"):

                            predictions = prediction_response.get(
                                "predictions",
                                [],
                            )

                            if predictions:

                                results_df = edited_df.copy()

                                results_df[
                                    "Predicted " + target_name
                                ] = predictions

                                st.session_state[
                                    "latest_prediction_results"
                                ] = results_df

                                st.session_state[
                                    "latest_prediction_model"
                                ] = selected_model_id

                                st.success(
                                    prediction_response.get(
                                        "message",
                                        "Predictions generated successfully.",
                                    )
                                )

                            else:

                                st.warning(
                                    "The API returned no predictions."
                                )

                        else:

                            st.error(
                                prediction_response.get(
                                    "error",
                                    prediction_response.get(
                                        "detail",
                                        "Prediction generation failed.",
                                    ),
                                )
                            )

                # Display prediction results
                results_df = st.session_state.get(
                    "latest_prediction_results"
                )

                result_model_id = st.session_state.get(
                    "latest_prediction_model"
                )

                if (
                    results_df is not None
                    and result_model_id == selected_model_id
                ):

                    st.markdown("### Prediction Results")

                    st.dataframe(
                        results_df,
                        use_container_width=True,
                    )

                    st.metric(
                        "Total predictions",
                        len(results_df),
                    )

                    csv_data = results_df.to_csv(
                        index=False
                    ).encode("utf-8")

                    st.download_button(
                        label="⬇️ Download Predictions as CSV",
                        data=csv_data,
                        file_name="datasphere_predictions.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )


st.divider()

st.caption(
    "DataSphereAI | Machine Learning Studio"
)