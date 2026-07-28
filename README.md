# ENEMDU Data Warehouse & Machine Learning Pipeline

An end-to-end Data Engineering, DataOps, and Data Science pipeline built to ingest, transform, analyze, and model employment data from the **Ecuadorian National Survey of Employment, Underemployment, and Unemployment (ENEMDU)** (covering 2024–2026). 

This project demonstrates professional execution of a complete data lifecycle: raw data ingestion into an S3-compatible data lake, ETL processing through Silver and Gold layers, a relational Data Warehouse star schema design, OLAP multi-dimensional analysis, real-time dashboard reporting, and a machine learning predictive pipeline.

---

## 🏗️ System Architecture

The following diagram illustrates the flow of data from ingestion to consumption:

```mermaid
flowchart TD
    subgraph Ingestion & Storage [Bronze Layer]
        A[ENEMDU SPSS / CSV Raw Data] -->|Python Ingestion| B[(MinIO S3 Data Lake)]
    end

    subgraph Data Transformation [Silver & Gold Layers]
        B -->|Pentaho Data Integration ETL| C[(PostgreSQL Data Warehouse)]
        C -->|SQL Star Schema| CA[Fact & Dimension Tables]
    end

    subgraph Analytical Layer
        CA -->|Mondrian XML Schema| D[OLAP Cube Engine]
        D -->|Saiku Analytics| E[Interactive OLAP Analysis]
        CA -->|SQL & MBQL Queries| F[Metabase Dashboards]
    end

    subgraph Data Science Pipeline
        CA -->|Python Extraction| G[ML Pipeline]
        G -->|SMOTE Class Balancing| H[CatBoost Classification]
        G -->|Feature Engineering| I[Income Regression]
    end

    classDef storage fill:#2A2D34,stroke:#4f46e5,stroke-width:2px,color:#fff;
    classDef process fill:#1F2937,stroke:#10b981,stroke-width:2px,color:#fff;
    class B,C,CA storage;
    class A,D,E,F,G,H,I process;
```

---

## 🛠️ Tech Stack
- **Languages:** Python 3.10+, SQL (PostgreSQL dialect)
- **Data Lake (Object Storage):** MinIO (S3-compatible)
- **ETL Orchestration:** Pentaho Data Integration (PDI / Kettle)
- **Database Engine:** PostgreSQL
- **Semantic Layer / OLAP:** Mondrian Schema Workbench (Mondrian XML Cubes)
- **Business Intelligence (BI):** Metabase, Saiku Analytics
- **Machine Learning:** CatBoost, XGBoost, Scikit-Learn, Imbalanced-learn (SMOTE)
- **Documentation & Figures:** LaTeX, Matplotlib

---

## 📐 Data Warehouse Star Schema

The database was structured using dimensional modeling guidelines (Kimball methodology) to optimize query performance and support multi-dimensional analytical queries:

- **Fact Table:** `fact_empleo` (Contains foreign keys to dimensions and metrics like monthly income, worked hours, and employment categories).
- **Dimension Tables:**
  - `dim_persona`: Demographics (age, gender, education level, occupation).
  - `dim_geografia`: Location data (province, canton, area type - urban/rural).
  - `dim_tiempo`: Temporal mappings (year, month, quarter).

---

## 🔄 Data Ingestion & ETL (Bronze ➡️ Silver ➡️ Gold)

1. **Bronze (Raw Ingestion):** Raw survey files in SPSS (`.sav`) and CSV format are processed using Python scripts (`ingest_minio.py`) and uploaded to a MinIO data lake bucket.
2. **Silver (Cleaning & Standardization):** PDI files (`ETL_Silver_Maestro_Excel.ktr`) ingest raw data from the object storage, uniform column headers, clean data types, address missing values, and handle schema drift across the different survey years.
3. **Gold (Dimensional Modeling):** Dimensional data is loaded into PostgreSQL using the star schema architecture (`ETL_Gold_Maestro.ktr`). Primary/foreign keys, indexes, and constraints are established.

---

## 🤖 Machine Learning Pipeline

The project implements a Python-based predictive modeling pipeline extracted directly from the Data Warehouse gold tables:

### 1. Classification (Employment Status Prediction)
- **Objective:** Classify individuals into their corresponding employment categories (Employed, Underemployed, Unemployed).
- **Imbalance Handling:** The survey data is highly skewed. The pipeline uses **SMOTE** (Synthetic Minority Over-sampling Technique) to balance target classes, raising F1-scores for minority classes significantly.
- **Algorithms:** CatBoost Classifier and XGBoost compared side-by-side.

### 2. Regression (Income Prediction)
- **Objective:** Estimate monthly income based on demographic, geographic, and occupational features.
- **Algorithms:** CatBoost Regressor compared against Random Forest and Linear Baselines. Evaluated using MAE, RMSE, and $R^2$.

*Evaluation plots (ROC Curves, Confusion Matrices, and Feature Importance graphs) are automatically generated and saved during training.*

---

## 🚀 Setup & Execution Guide

### Prerequisites
- Python 3.10+
- PostgreSQL Server
- Java Runtime Environment (JRE 8 or 11, required for Pentaho/Metabase)
- Docker (Optional, to run MinIO/PostgreSQL quickly)

### 1. Environment Setup
Clone the repository and install Python dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run Storage & BI Services
Configure your local environment and spin up your databases:
- **MinIO:** Start MinIO on port `9000` (Console on `9001`) and run:
  ```bash
  python minio_setup.py
  ```
- **PostgreSQL:** Create a database named `enemdu_dw` and restore the schema:
  ```bash
  psql -U username -d enemdu_dw -f enemdu_dw.sql
  ```
- **Metabase:** Run Metabase (`metabase.jar`) and execute the automated setup script to recreate dashboards:
  ```bash
  python setup_metabase.py
  ```

### 3. Execution of ML Pipeline
To train, evaluate, and save plots for the machine learning models:
```bash
python machine_learning_mejorado.py
```

---

## 📁 Repository Structure
```
├── arquitectura_y_codigo/        # ETL definitions and helper scripts
│   ├── ETL_Silver_Maestro.ktr    # Pentaho transform for Silver layer
│   ├── ETL_Gold_Maestro.ktr      # Pentaho transform for Gold loading
│   ├── minio_setup.py            # MinIO configuration script
│   ├── setup_metabase.py         # Automates dashboard setups via Metabase API
│   ├── machine_learning_*.py     # Python ML training and evaluation scripts
│   └── run_all_queries.py        # Analytics queries script
├── enemdu_dw.sql                 # PostgreSQL Schema and initial setup
├── enemdu_mondrian_schema.xml     # XML Multi-dimensional Cube definition
├── diagramas/                    # Concept diagrams and architecture plots
├── requirements.txt              # Project dependencies
└── README.md                     # This file
```

---

## 👥 Authors
- **Xavier Peña** (Lead Data Engineer & Data Scientist)
- **Joseph Salamea** (Collaborator)
