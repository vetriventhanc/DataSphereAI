
# DataSphereAI

### AI-Powered Data Analytics and Business Intelligence Platform

DataSphereAI is a full-stack analytics platform designed to simplify dataset exploration, automate exploratory data analysis (EDA), generate business insights, and create AI-powered executive reports.

The platform combines Python-based data processing, a FastAPI backend, PostgreSQL database management, and an interactive Streamlit interface to transform raw datasets into meaningful analytical insights.

Users can upload datasets, explore data quality, analyze statistical patterns, visualize business performance, interact with an AI assistant, and export professional PDF reports.

---

## Project Objectives

- Simplify dataset ingestion and management.
- Automate exploratory data analysis.
- Identify trends, patterns, and statistical anomalies.
- Generate actionable business insights.
- Integrate AI-assisted analytical explanations.
- Provide interactive business intelligence dashboards.
- Export professional executive reports in PDF format.



---

## Key Features

### 1. Dataset Management
- Upload CSV datasets.
- Store dataset metadata.
- Preview uploaded datasets.
- Retrieve dataset information through REST APIs.

### 2. Exploratory Data Analysis (EDA)
- Dataset structure and statistical summaries.
- Missing-value and duplicate detection.
- Numerical and categorical analysis.
- Correlation analysis.
- Outlier detection using the Interquartile Range (IQR) method.
- Automated dataset quality assessment.

### 3. Interactive Data Visualization
- Revenue distribution analysis.
- Product performance analysis.
- Category-level transaction analysis.
- Category revenue contribution.
- Daily revenue trend analysis.
- Interactive Plotly visualizations.

### 4. Business Intelligence
- Executive KPI dashboard.
- Revenue performance analytics.
- Product and category comparisons.
- Automated business findings.
- Statistical anomaly identification.

### 5. AI-Powered Analytics
- Gemini-powered AI assistant.
- Dataset-context-aware questions and answers.
- AI-generated business interpretations.
- Automated executive summary generation.
- Evidence-based business recommendations.

### 6. Executive PDF Reporting
- Branded DataSphereAI report cover.
- Executive summaries and KPI findings.
- Business insights and recommendations.
- Embedded analytical charts.
- Professional PDF export using ReportLab.


---

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.14 |
| Backend Framework | FastAPI |
| Frontend Framework | Streamlit |
| Database | PostgreSQL 18 |
| ORM | SQLAlchemy |
| Data Processing | Pandas, NumPy, Polars |
| Data Visualization | Plotly, Matplotlib, Seaborn |
| Machine Learning | Scikit-learn, SciPy |
| AI Integration | Google Gemini API |
| PDF Reporting | ReportLab |
| Database Migrations | Alembic |
| API Testing | FastAPI Swagger UI |
| Automated Testing | Pytest |
| Development Environment | Visual Studio Code |
| Version Control | Git and GitHub |

---

## Application Architecture

DataSphereAI follows a modular full-stack architecture.

```text
                  DATASPHEREAI
                       |
          +------------+------------+
          |                         |
     STREAMLIT UI               FASTAPI
          |                         |
          |              +----------+----------+
          |              |          |          |
          |          Ingestion   Analytics    AI/NLP
          |              |          |          |
          +--------------+----------+----------+
                                 |
                          SQLAlchemy ORM
                                 |
                           PostgreSQL
                                 |
                       Dataset File Storage
```

### Architecture Components

- **Frontend:** Provides the interactive user interface and dashboards.
- **Backend:** Handles API requests and application business logic.
- **Ingestion Module:** Manages dataset uploads and processing.
- **Analytics Module:** Performs statistical analysis and calculates KPIs.
- **AI/NLP Module:** Integrates Gemini for natural-language analytics.
- **Database:** Stores dataset metadata and application records.
- **Storage:** Maintains uploaded dataset files and generated artifacts.


---

## Installation and Setup

Follow these steps to run DataSphereAI locally.

### Prerequisites

Make sure the following tools are installed:

- Python 3.14
- PostgreSQL
- Git
- Visual Studio Code

You will also need a Google Gemini API key for AI-powered features.

### 1. Clone the Repository

```powershell
git clone https://github.com/vetriventhanc/DataSphereAI.git
cd DataSphereAI
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure:

- PostgreSQL database host, port, name, username, and password.
- A secure application secret key.
- Your Gemini API key using `GEMINI_API_KEY`.

**Important:** Never commit your `.env` file or expose your API keys.

### 5. Create the PostgreSQL Database

Create a database named:

```sql
CREATE DATABASE datasphere_db;
```

Make sure the database credentials in `.env` match your PostgreSQL configuration.

### 6. Run Database Migrations

From the project root, execute:

```powershell
alembic upgrade head
```

### 7. Start the FastAPI Backend

```powershell
uvicorn backend.app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 8. Start the Streamlit Frontend

Open a second PowerShell terminal, activate the virtual environment, and run:

```powershell
python -m streamlit run frontend/app.py
```

Frontend:

`http://localhost:8501`


---

## Project Structure

```text
DataSphereAI/
│
├── backend/
│   └── app/
│       ├── api/
│       ├── core/
│       ├── database/
│       ├── models/
│       ├── modules/
│       │   ├── ingestion/
│       │   └── nlp/
│       ├── shared/
│       └── main.py
│
├── frontend/
│   ├── assets/
│   ├── pages/
│   ├── services/
│   └── app.py
│
├── alembic/
│   └── versions/
│
├── requirements/
├── scripts/
├── storage/
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

## Running Tests

Run the automated test suite from the project root:

```powershell
python -m pytest
```

## Future Improvements

- Add support for additional dataset formats.
- Expand automated data quality checks.
- Introduce advanced statistical and predictive analytics.
- Improve AI-generated analytical explanations.
- Add additional dashboard customization options.
- Explore containerized deployment.

## Author

**DataSphereAI**

GitHub Repository:  
https://github.com/vetriventhanc/DataSphereAI

---

## License

This project is developed for learning, portfolio development, and practical exploration of data analytics, business intelligence, and AI integration.
