import streamlit as st

from frontend.services.api_client import api_client
from frontend.services.dataset_service import get_datasets
from frontend.services.dataset_context_service import build_dataset_context


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="AI Laboratory | DataSphereAI",
    page_icon="🧠",
    layout="wide",
)

st.title("🧠 AI Laboratory")
st.caption(
    "Your AI-powered data analytics assistant, "
    "powered by Google Gemini."
)

st.divider()


# --------------------------------------------------
# Session State
# --------------------------------------------------

if "ai_messages" not in st.session_state:
    st.session_state["ai_messages"] = []


# --------------------------------------------------
# Dataset Loading
# --------------------------------------------------

@st.cache_data(ttl=30)
def load_datasets():
    response = get_datasets()

    if not response or response.get("success") is False:
        return []

    return response.get("datasets", [])


datasets = load_datasets()


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:
    st.header("⚙️ Assistant Settings")

    st.subheader("Dataset Context")

    include_context = st.checkbox(
        "Include dataset context",
        value=False,
        help=(
            "Allow Gemini to use dataset metadata, "
            "data quality information, statistics, "
            "and sample records."
        ),
    )

    selected_dataset_id = None

    if datasets:
        dataset_options = {
            dataset.get(
                "original_filename",
                dataset.get("filename", "Unnamed dataset"),
            ): dataset.get("dataset_id")
            for dataset in datasets
            if dataset.get("dataset_id")
        }

        if dataset_options:
            selected_filename = st.selectbox(
                "Select a dataset",
                options=list(dataset_options.keys()),
                disabled=not include_context,
            )

            selected_dataset_id = dataset_options[
                selected_filename
            ]

    else:
        st.info("No datasets are currently available.")

    st.divider()

    st.subheader("Conversation")

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True,
    ):
        st.session_state["ai_messages"] = []
        st.rerun()

    st.caption(
        "DataSphereAI Assistant"
    )


# --------------------------------------------------
# Chat History Rendering
# --------------------------------------------------

for message in st.session_state["ai_messages"]:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# --------------------------------------------------
# Chat Input
# --------------------------------------------------

user_question = st.chat_input(
    "Ask me anything about data analytics..."
)


# --------------------------------------------------
# Process User Question
# --------------------------------------------------

if user_question:

    # Display user message immediately.
    st.session_state["ai_messages"].append(
        {
            "role": "user",
            "content": user_question,
        }
    )

    with st.chat_message("user"):
        st.markdown(user_question)

    # Prepare dataset context if enabled.
    dataset_context = None

    if include_context:

        if not selected_dataset_id:
            st.warning(
                "Please select a dataset before asking "
                "a dataset-related question."
            )
            st.stop()

        try:
            with st.spinner(
                "Preparing dataset context..."
            ):
                dataset_context = build_dataset_context(
                    selected_dataset_id
                )

            # The NLP API accepts context up to 15,000 characters.
            if len(dataset_context) > 14500:
                dataset_context = dataset_context[:14500]

        except Exception as error:
            st.error(
                f"Unable to prepare dataset context: {error}"
            )
            st.stop()

    # Send request to FastAPI.
    with st.chat_message("assistant"):

        with st.spinner(
            "DataSphereAI is thinking..."
        ):

            try:
                response = api_client.post(
                    "/api/v1/nlp/ask",
                    {
                        "question": user_question,
                        "context": dataset_context,
                    },
                )

                if (
                    response
                    and response.get("success") is True
                ):
                    answer = response.get(
                        "answer",
                        "I couldn't generate a response.",
                    )

                    st.markdown(answer)

                    st.session_state["ai_messages"].append(
                        {
                            "role": "assistant",
                            "content": answer,
                        }
                    )

                else:
                    error_message = (
                        response.get("error")
                        if response
                        else "No response received from the API."
                    )

                    st.error(
                        f"Assistant error: {error_message}"
                    )

            except Exception as error:
                st.error(
                    f"Something went wrong: {error}"
                )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "DataSphereAI | AI-powered analytics and "
    "intelligent dataset assistance"
)