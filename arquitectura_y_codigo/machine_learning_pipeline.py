import os
import time
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
import matplotlib.pyplot as plt
import seaborn as sns

# ML Libraries
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeRegressor
from lightgbm import LGBMClassifier, LGBMRegressor

# Evaluation Metrics
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, roc_curve,
    mean_squared_error, mean_absolute_error, r2_score
)

# Configuration
DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
ARTIFACTS_DIR = r"C:\Users\xavit\.gemini\antigravity-ide\brain\f22eaff5-18ca-4769-adee-90684a6377b3"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

# Set plotting style
sns.set_theme(style="whitegrid")
plt.rcParams.update({'font.size': 11, 'figure.titlesize': 14})

def get_db_connection():
    return create_engine(DB_URL)

def run_classification_pipeline(engine):
    print("\n" + "="*50)
    print("RUNNING CLASSIFICATION PIPELINE")
    print("="*50)
    
    # Query data
    print("Extracting classification data from Data Warehouse...")
    query = """
    SELECT 
        d.sexo, 
        d.edad, 
        d.nivel_instruccion, 
        d.estado_civil, 
        d.autoidentificacion_etnica,
        g.area, 
        g.provincia,
        t.anio, 
        t.trimestre,
        l.condicion_actividad
    FROM fact_estadisticas_laborales f
    JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
    JOIN dim_geografia g ON f.id_geografia = g.id_geografia
    JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
    JOIN dim_laboral l ON f.id_laboral = l.id_laboral
    WHERE d.edad >= 15
    """
    
    df = pd.read_sql(query, engine)
    print(f"Extracted {len(df)} rows.")
    
    # Create target
    # 1: Empleo Adecuado, 0: Others
    df['target'] = (df['condicion_actividad'] == 'Empleo Adecuado').astype(int)
    
    # Feature columns
    cat_cols = ['sexo', 'nivel_instruccion', 'estado_civil', 'autoidentificacion_etnica', 'area', 'provincia']
    num_cols = ['edad']
    
    # Train/Test Split (Temporal)
    # Train: 2024 and 2025
    # Test: 2026 Q1
    train_mask = df['anio'].isin([2024, 2025])
    test_mask = (df['anio'] == 2026) & (df['trimestre'] == 'Trimestre 1')
    
    df_train = df[train_mask].copy()
    df_test = df[test_mask].copy()
    
    print(f"Training set size: {len(df_train)} rows (Years 2024-2025)")
    print(f"Testing set size: {len(df_test)} rows (Year 2026 Q1)")
    
    X_train, y_train = df_train[cat_cols + num_cols], df_train['target']
    X_test, y_test = df_test[cat_cols + num_cols], df_test['target']
    
    # Stratified downsample for training to speed up Random Forest
    # 100k rows is plenty for high accuracy and runs quickly
    if len(X_train) > 100000:
        print("Downsampling train set to 100,000 rows for efficient model training...")
        X_train_sub, _, y_train_sub, _ = train_test_split(
            X_train, y_train, train_size=100000, stratify=y_train, random_state=42
        )
    else:
        X_train_sub, y_train_sub = X_train, y_train
        
    # Preprocessor
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), num_cols),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols)
        ]
    )
    
    # Define models
    models = {
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1),
        'LightGBM': LGBMClassifier(n_estimators=100, random_state=42, n_jobs=-1, verbose=-1)
    }
    
    results = {}
    roc_curves = {}
    feature_importances = {}
    
    # Transform data first to get feature names for feature importance
    preprocessor.fit(X_train_sub)
    cat_encoder = preprocessor.named_transformers_['cat']
    encoded_cat_features = list(cat_encoder.get_feature_names_out(cat_cols))
    all_features = num_cols + encoded_cat_features
    
    plt.figure(figsize=(10, 8))
    
    for name, model in models.items():
        print(f"Training model: {name}...")
        pipeline = Pipeline(steps=[
            ('preprocessor', preprocessor),
            ('classifier', model)
        ])
        
        start_time = time.time()
        pipeline.fit(X_train_sub, y_train_sub)
        train_time = time.time() - start_time
        
        # Predict
        y_pred = pipeline.predict(X_test)
        y_prob = pipeline.predict_proba(X_test)[:, 1]
        
        # Metrics
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred)
        rec = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        auc = roc_auc_score(y_test, y_prob)
        
        results[name] = {
            'Accuracy': acc,
            'Precision': prec,
            'Recall': rec,
            'F1-Score': f1,
            'ROC-AUC': auc,
            'Train Time (s)': train_time
        }
        
        print(f"  {name} Evaluated. AUC: {auc:.4f}, F1: {f1:.4f}")
        
        # ROC Curve
        fpr, tpr, _ = roc_curve(y_test, y_prob)
        roc_curves[name] = (fpr, tpr, auc)
        plt.plot(fpr, tpr, label=f'{name} (AUC = {auc:.3f})', lw=2)
        
        # Feature Importance (LightGBM and Random Forest)
        if name in ['Random Forest', 'LightGBM']:
            trained_model = pipeline.named_steps['classifier']
            importances = trained_model.feature_importances_
            # Normalize to 0-100%
            importances = 100.0 * (importances / importances.sum())
            feature_importances[name] = pd.Series(importances, index=all_features).sort_values(ascending=False).head(10)
            
    # Finalize ROC plot
    plt.plot([0, 1], [0, 1], 'k--', lw=1.5)
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate (FPR)')
    plt.ylabel('True Positive Rate (TPR)')
    plt.title('ROC Curves - Employment Quality Classification (Test: 2026 Q1)')
    plt.legend(loc="lower right")
    plt.tight_layout()
    roc_plot_path = os.path.join(ARTIFACTS_DIR, "classification_roc_curve.png")
    plt.savefig(roc_plot_path, dpi=150)
    plt.close()
    print(f"Saved ROC curve plot to {roc_plot_path}")
    
    # Feature Importance Plot
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    for i, (name, importances) in enumerate(feature_importances.items()):
        sns.barplot(x=importances.values, y=importances.index, ax=axes[i], palette="viridis", hue=importances.index, legend=False)
        axes[i].set_title(f'Top 10 Feature Importances - {name}')
        axes[i].set_xlabel('Relative Importance (%)')
    plt.tight_layout()
    feat_plot_path = os.path.join(ARTIFACTS_DIR, "classification_feature_importance.png")
    plt.savefig(feat_plot_path, dpi=150)
    plt.close()
    print(f"Saved Feature Importance plot to {feat_plot_path}")
    
    # Save results table
    results_df = pd.DataFrame(results).T
    results_csv_path = os.path.join(ARTIFACTS_DIR, "classification_results.csv")
    results_df.to_csv(results_csv_path)
    print("Classification Results Summary:")
    print(results_df.to_string())
    
    return results_df

def run_regression_pipeline(engine):
    print("\n" + "="*50)
    print("RUNNING REGRESSION PIPELINE")
    print("="*50)
    
    # Query data
    print("Extracting regression data from Data Warehouse...")
    query = """
    SELECT 
        f.cantidad_poblacion,
        f.ingreso_total_expandido,
        d.sexo, 
        d.edad, 
        d.nivel_instruccion, 
        d.estado_civil, 
        d.autoidentificacion_etnica,
        g.area, 
        g.provincia,
        t.anio, 
        t.trimestre,
        l.grupo_ocupacional,
        l.sector_empleo,
        l.categoria_ocupacional
    FROM fact_estadisticas_laborales f
    JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
    JOIN dim_geografia g ON f.id_geografia = g.id_geografia
    JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
    JOIN dim_laboral l ON f.id_laboral = l.id_laboral
    WHERE f.ingreso_total_expandido > 0 AND f.cantidad_poblacion > 0
    """
    
    df = pd.read_sql(query, engine)
    print(f"Extracted {len(df)} rows.")
    
    # Calculate individual monthly income
    df['ingreso_mensual'] = df['ingreso_total_expandido'] / df['cantidad_poblacion']
    
    # Remove outliers (income > 10,000 USD is highly atypical in Ecuador context)
    df = df[df['ingreso_mensual'] <= 10000].copy()
    
    # Feature columns
    cat_cols = [
        'sexo', 'nivel_instruccion', 'estado_civil', 'autoidentificacion_etnica', 'area', 'provincia',
        'grupo_ocupacional', 'sector_empleo', 'categoria_ocupacional'
    ]
    num_cols = ['edad']
    
    # Train/Test Split (Temporal)
    train_mask = df['anio'].isin([2024, 2025])
    test_mask = (df['anio'] == 2026) & (df['trimestre'] == 'Trimestre 1')
    
    df_train = df[train_mask].copy()
    df_test = df[test_mask].copy()
    
    print(f"Training set size: {len(df_train)} rows (Years 2024-2025)")
    print(f"Testing set size: {len(df_test)} rows (Year 2026 Q1)")
    
    X_train, y_train = df_train[cat_cols + num_cols], df_train['ingreso_mensual']
    X_test, y_test = df_test[cat_cols + num_cols], df_test['ingreso_mensual']
    
    # Downsample training set if it is very large (e.g. limit to 100k for performance)
    if len(X_train) > 100000:
        print("Downsampling train set to 100,000 rows for efficient model training...")
        X_train_sub, _, y_train_sub, _ = train_test_split(
            X_train, y_train, train_size=100000, random_state=42
        )
    else:
        X_train_sub, y_train_sub = X_train, y_train
        
    # Log transform target because wages are highly skewed
    y_train_sub_log = np.log1p(y_train_sub)
    y_test_log = np.log1p(y_test)
    
    # Preprocessor
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), num_cols),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols)
        ]
    )
    
    # Define models
    models = {
        'Ridge Regression': Ridge(alpha=1.0),
        'Decision Tree': DecisionTreeRegressor(max_depth=10, random_state=42),
        'LightGBM Regressor': LGBMRegressor(n_estimators=100, random_state=42, n_jobs=-1, verbose=-1)
    }
    
    results = {}
    predictions = {}
    feature_importances = {}
    
    # Fit preprocessor to get feature names
    preprocessor.fit(X_train_sub)
    cat_encoder = preprocessor.named_transformers_['cat']
    encoded_cat_features = list(cat_encoder.get_feature_names_out(cat_cols))
    all_features = num_cols + encoded_cat_features
    
    for name, model in models.items():
        print(f"Training model: {name} (predicting log-income)...")
        pipeline = Pipeline(steps=[
            ('preprocessor', preprocessor),
            ('regressor', model)
        ])
        
        start_time = time.time()
        pipeline.fit(X_train_sub, y_train_sub_log)
        train_time = time.time() - start_time
        
        # Predict on test (log scale)
        y_pred_log = pipeline.predict(X_test)
        
        # Convert predictions back to original USD scale
        y_pred = np.expm1(y_pred_log)
        # Prevent negative predictions
        y_pred = np.clip(y_pred, 0, None)
        predictions[name] = y_pred
        
        # Evaluate on USD scale
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # Evaluate on log scale
        rmse_log = np.sqrt(mean_squared_error(y_test_log, y_pred_log))
        mae_log = mean_absolute_error(y_test_log, y_pred_log)
        r2_log = r2_score(y_test_log, y_pred_log)
        
        results[name] = {
            'RMSE (USD)': rmse,
            'MAE (USD)': mae,
            'R2 (USD)': r2,
            'RMSE (Log)': rmse_log,
            'MAE (Log)': mae_log,
            'R2 (Log)': r2_log,
            'Train Time (s)': train_time
        }
        
        print(f"  {name} Evaluated. R2 (USD): {r2:.4f}, MAE: {mae:.2f} USD")
        
        # Feature Importance (Decision Tree and LightGBM)
        if name in ['Decision Tree', 'LightGBM Regressor']:
            trained_model = pipeline.named_steps['regressor']
            importances = trained_model.feature_importances_
            importances = 100.0 * (importances / importances.sum())
            feature_importances[name] = pd.Series(importances, index=all_features).sort_values(ascending=False).head(10)
            
    # Visualize Predictions (Actual vs Predicted)
    # Plotting LightGBM predictions vs actual as it's the best regressor
    plt.figure(figsize=(9, 7))
    best_model_name = 'LightGBM Regressor'
    sns.scatterplot(x=y_test, y=predictions[best_model_name], alpha=0.3, color='teal')
    # Perfect prediction line
    max_val = min(max(y_test), 2000) # zoom in on main wage range for clarity
    plt.plot([0, max_val], [0, max_val], 'r--', lw=2, label='Perfect Prediction')
    plt.xlim([0, max_val])
    plt.ylim([0, max_val])
    plt.xlabel('Actual Income (USD)')
    plt.ylabel('Predicted Income (USD)')
    plt.title(f'Actual vs Predicted Monthly Income - {best_model_name} (Test: 2026 Q1)')
    plt.legend()
    plt.tight_layout()
    pred_plot_path = os.path.join(ARTIFACTS_DIR, "regression_predictions_vs_actual.png")
    plt.savefig(pred_plot_path, dpi=150)
    plt.close()
    print(f"Saved Actual vs Predicted plot to {pred_plot_path}")
    
    # Feature Importance Plot
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    for i, (name, importances) in enumerate(feature_importances.items()):
        sns.barplot(x=importances.values, y=importances.index, ax=axes[i], palette="magma", hue=importances.index, legend=False)
        axes[i].set_title(f'Top 10 Feature Importances - {name}')
        axes[i].set_xlabel('Relative Importance (%)')
    plt.tight_layout()
    feat_plot_path = os.path.join(ARTIFACTS_DIR, "regression_feature_importance.png")
    plt.savefig(feat_plot_path, dpi=150)
    plt.close()
    print(f"Saved Feature Importance plot to {feat_plot_path}")
    
    # Save results table
    results_df = pd.DataFrame(results).T
    results_csv_path = os.path.join(ARTIFACTS_DIR, "regression_results.csv")
    results_df.to_csv(results_csv_path)
    print("Regression Results Summary:")
    print(results_df.to_string())
    
    return results_df

def main():
    start_time = time.time()
    print("Initializing Machine Learning Pipeline...")
    engine = get_db_connection()
    
    # Run pipelines
    class_results = run_classification_pipeline(engine)
    reg_results = run_regression_pipeline(engine)
    
    total_time = time.time() - start_time
    print("\n" + "="*50)
    print(f"ML PIPELINE COMPLETED SUCCESSFULLY IN {total_time/60:.2f} MINUTES!")
    print("="*50)

if __name__ == "__main__":
    main()
