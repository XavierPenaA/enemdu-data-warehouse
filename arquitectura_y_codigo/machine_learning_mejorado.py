"""
Machine Learning Pipeline Mejorado - ENEMDU Data Warehouse
==========================================================
Mejoras respecto a la versión anterior:
 1. Dataset COMPLETO (sin downsample) para clasificación y regresión
 2. Balanceo de clases con class_weight='balanced' (desbalance ~23% vs 77%)
 3. 5+ modelos por técnica comparados
 4. Hyperparameter tuning con RandomizedSearchCV (5-fold cross-validation)
 5. Más features: se incorpora sector, categoría, grupo ocupacional en clasificación
 6. Evaluación completa con cross-validation antes del test final
"""

import os
import time
import warnings
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

# ML Libraries
from sklearn.model_selection import (
    RandomizedSearchCV, cross_val_score, StratifiedKFold, KFold
)
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression, Ridge, ElasticNet
from sklearn.ensemble import (
    RandomForestClassifier, GradientBoostingClassifier,
    RandomForestRegressor, GradientBoostingRegressor
)
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeRegressor
from lightgbm import LGBMClassifier, LGBMRegressor
import xgboost as xgb

# Evaluation Metrics
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, roc_curve,
    mean_squared_error, mean_absolute_error, r2_score, classification_report
)

warnings.filterwarnings('ignore')

# Configuration
DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
# Output folder for metrics and plots
ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "..", "plots")
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

# Set plotting style
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({'font.size': 11, 'figure.titlesize': 14})

def get_db_connection():
    return create_engine(DB_URL)

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

# =============================================================================
# CLASIFICACIÓN MEJORADA
# =============================================================================
def run_improved_classification(engine):
    print_section("CLASIFICACIÓN MEJORADA: Predicción de Empleo Adecuado")

    print("Extrayendo datos de clasificación desde el DW...")
    query = """
    SELECT
        d.sexo,
        d.edad,
        d.rango_edad,
        d.nivel_instruccion,
        d.estado_civil,
        d.autoidentificacion_etnica,
        g.area,
        g.provincia,
        l.grupo_ocupacional,
        l.sector_empleo,
        l.categoria_ocupacional,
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
    print(f"Extraidos {len(df):,} registros totales.")

    # Target binario: 1 = Empleo Adecuado, 0 = Resto
    df['target'] = (df['condicion_actividad'] == 'Empleo Adecuado').astype(int)
    
    # Distribución del target
    pos = df['target'].sum()
    neg = len(df) - pos
    print(f"Distribución del target: Empleo Adecuado={pos:,} ({100*pos/len(df):.1f}%) | Otros={neg:,} ({100*neg/len(df):.1f}%)")
    
    # Features: más columnas que antes
    cat_cols = [
        'sexo', 'rango_edad', 'nivel_instruccion', 'estado_civil',
        'autoidentificacion_etnica', 'area', 'provincia',
        'grupo_ocupacional', 'sector_empleo', 'categoria_ocupacional'
    ]
    num_cols = ['edad']
    feature_cols = cat_cols + num_cols

    # Split temporal: Train=2024-2025, Test=2026 Q1
    train_mask = df['anio'].isin([2024, 2025])
    test_mask  = (df['anio'] == 2026) & (df['trimestre'] == 'Trimestre 1')
    df_train = df[train_mask].copy()
    df_test  = df[test_mask].copy()

    print(f"Train: {len(df_train):,} filas | Test: {len(df_test):,} filas")

    X_train = df_train[feature_cols]
    y_train = df_train['target']
    X_test  = df_test[feature_cols]
    y_test  = df_test['target']

    # Preprocessor
    preprocessor = ColumnTransformer([
        ('num', StandardScaler(), num_cols),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols)
    ])

    # -------------------------------------------------------------------------
    # Definición de modelos y grids de hiperparámetros
    # -------------------------------------------------------------------------
    models_config = {
        'Logistic Regression': {
            'model': LogisticRegression(class_weight='balanced', max_iter=1000, random_state=42),
            'params': {
                'classifier__C': [0.01, 0.1, 1, 10, 100],
                'classifier__solver': ['saga', 'lbfgs']
            }
        },
        'Random Forest': {
            'model': RandomForestClassifier(class_weight='balanced', random_state=42, n_jobs=-1),
            'params': {
                'classifier__n_estimators': [100, 200, 300],
                'classifier__max_depth': [10, 15, 20, None],
                'classifier__min_samples_leaf': [1, 2, 5]
            }
        },
        'Gradient Boosting': {
            'model': GradientBoostingClassifier(random_state=42),
            'params': {
                'classifier__n_estimators': [100, 200],
                'classifier__learning_rate': [0.05, 0.1, 0.2],
                'classifier__max_depth': [3, 5, 7]
            }
        },
        'LightGBM': {
            'model': LGBMClassifier(class_weight='balanced', random_state=42, n_jobs=-1, verbose=-1),
            'params': {
                'classifier__n_estimators': [100, 200, 300],
                'classifier__num_leaves': [31, 63, 127],
                'classifier__learning_rate': [0.05, 0.1, 0.2],
                'classifier__min_child_samples': [20, 50, 100]
            }
        },
        'XGBoost': {
            'model': xgb.XGBClassifier(
                scale_pos_weight=neg/pos,  # handles imbalance
                random_state=42, n_jobs=-1, eval_metric='logloss', verbosity=0
            ),
            'params': {
                'classifier__n_estimators': [100, 200, 300],
                'classifier__max_depth': [3, 5, 7],
                'classifier__learning_rate': [0.05, 0.1, 0.2],
                'classifier__subsample': [0.7, 0.9, 1.0]
            }
        }
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    roc_data = {}
    feature_importances = {}
    best_pipelines = {}

    plt.figure(figsize=(11, 8))

    for name, cfg in models_config.items():
        print(f"\n[{name}] Entrenando con RandomizedSearchCV (5-fold)...")
        t0 = time.time()

        pipe = Pipeline([
            ('preprocessor', preprocessor),
            ('classifier', cfg['model'])
        ])

        search = RandomizedSearchCV(
            pipe, cfg['params'],
            n_iter=10, cv=cv, scoring='roc_auc',
            n_jobs=-1, random_state=42, verbose=0
        )
        search.fit(X_train, y_train)
        best_pipe = search.best_estimator_
        best_pipelines[name] = best_pipe
        elapsed = time.time() - t0

        # Evaluación en Test set
        y_pred = best_pipe.predict(X_test)
        y_prob = best_pipe.predict_proba(X_test)[:, 1]

        acc  = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec  = recall_score(y_test, y_pred, zero_division=0)
        f1   = f1_score(y_test, y_pred, zero_division=0)
        auc  = roc_auc_score(y_test, y_prob)
        cv_auc = search.best_score_

        results[name] = {
            'Accuracy': round(acc, 4),
            'Precision': round(prec, 4),
            'Recall': round(rec, 4),
            'F1-Score': round(f1, 4),
            'ROC-AUC (Test)': round(auc, 4),
            'ROC-AUC (CV-5fold)': round(cv_auc, 4),
            'Mejores Params': str(search.best_params_),
            'Tiempo (s)': round(elapsed, 1)
        }
        roc_data[name] = roc_curve(y_test, y_prob)

        print(f"  CV AUC={cv_auc:.4f} | Test AUC={auc:.4f} | F1={f1:.4f} | Recall={rec:.4f} | Tiempo={elapsed:.1f}s")
        print(f"  Mejores params: {search.best_params_}")

        # ROC en figura
        fpr, tpr, _ = roc_data[name]
        plt.plot(fpr, tpr, lw=2, label=f'{name} (AUC={auc:.3f})')

        # Feature Importances (solo modelos de árbol)
        clf = best_pipe.named_steps['classifier']
        if hasattr(clf, 'feature_importances_'):
            pre = best_pipe.named_steps['preprocessor']
            pre.fit(X_train)
            enc_cats = list(pre.named_transformers_['cat'].get_feature_names_out(cat_cols))
            feat_names = num_cols + enc_cats
            imp = clf.feature_importances_
            imp_norm = 100.0 * imp / imp.sum()
            feature_importances[name] = pd.Series(imp_norm, index=feat_names).sort_values(ascending=False).head(12)

    # ROC Curves plot
    plt.plot([0,1],[0,1],'k--', lw=1.2, label='Random (AUC=0.5)')
    plt.xlim([0,1]); plt.ylim([0,1.02])
    plt.xlabel('False Positive Rate'); plt.ylabel('True Positive Rate')
    plt.title('Curvas ROC — Clasificación de Calidad de Empleo\n(Test: 2026 Trimestre 1)')
    plt.legend(loc='lower right', fontsize=9)
    plt.tight_layout()
    roc_path = os.path.join(ARTIFACTS_DIR, "improved_classification_roc.png")
    plt.savefig(roc_path, dpi=150)
    plt.close()
    print(f"\nGuardado ROC: {roc_path}")

    # Feature Importance plot (top modelos)
    models_with_fi = list(feature_importances.keys())
    n = len(models_with_fi)
    if n > 0:
        cols_plot = min(n, 3)
        rows_plot = (n + cols_plot - 1) // cols_plot
        fig, axes = plt.subplots(rows_plot, cols_plot, figsize=(7*cols_plot, 5*rows_plot))
        axes = np.array(axes).flatten() if n > 1 else [axes]
        for i, mname in enumerate(models_with_fi):
            imp_s = feature_importances[mname]
            axes[i].barh(imp_s.index[::-1], imp_s.values[::-1], color=sns.color_palette("viridis", len(imp_s)))
            axes[i].set_title(f'{mname}', fontsize=10)
            axes[i].set_xlabel('Importancia Relativa (%)')
        for j in range(i+1, len(axes)):
            axes[j].set_visible(False)
        plt.suptitle('Top 12 Features — Clasificación (Empleo Adecuado)', fontsize=13)
        plt.tight_layout()
        fi_path = os.path.join(ARTIFACTS_DIR, "improved_classification_fi.png")
        plt.savefig(fi_path, dpi=150)
        plt.close()
        print(f"Guardado Feature Importance: {fi_path}")

    # Tabla resumen
    results_df = pd.DataFrame(results).T
    csv_path = os.path.join(ARTIFACTS_DIR, "improved_classification_results.csv")
    results_df.to_csv(csv_path)

    print("\n" + "="*60)
    print("RESUMEN DE CLASIFICACIÓN")
    print("="*60)
    print(results_df[['Accuracy','Precision','Recall','F1-Score','ROC-AUC (Test)','ROC-AUC (CV-5fold)']].to_string())

    return results_df, best_pipelines


# =============================================================================
# REGRESIÓN MEJORADA
# =============================================================================
def run_improved_regression(engine):
    print_section("REGRESIÓN MEJORADA: Predicción de Ingreso Mensual")

    print("Extrayendo datos de regresión desde el DW...")
    query = """
    SELECT
        f.cantidad_poblacion,
        f.ingreso_total_expandido,
        f.horas_totales_expandidas,
        d.sexo,
        d.edad,
        d.rango_edad,
        d.nivel_instruccion,
        d.estado_civil,
        d.autoidentificacion_etnica,
        g.area,
        g.provincia,
        l.grupo_ocupacional,
        l.sector_empleo,
        l.categoria_ocupacional,
        l.condicion_actividad,
        t.anio,
        t.trimestre
    FROM fact_estadisticas_laborales f
    JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
    JOIN dim_geografia g ON f.id_geografia = g.id_geografia
    JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
    JOIN dim_laboral l ON f.id_laboral = l.id_laboral
    WHERE f.ingreso_total_expandido > 0
      AND f.cantidad_poblacion > 0
      AND d.edad >= 15
    """
    df = pd.read_sql(query, engine)
    print(f"Extraidos {len(df):,} registros con ingreso > 0.")

    # Calcular ingreso mensual individual (expandido / factor de expansión)
    df['ingreso_mensual'] = df['ingreso_total_expandido'] / df['cantidad_poblacion']
    
    # Feature adicional: horas trabajadas semanales estimadas
    df['horas_semanales'] = (df['horas_totales_expandidas'] / df['cantidad_poblacion']).fillna(0).clip(0, 100)
    
    # Filtrar outliers extremos (top 0.5% de ingresos)
    q995 = df['ingreso_mensual'].quantile(0.995)
    df = df[df['ingreso_mensual'] <= q995].copy()
    print(f"Tras filtrar outliers (top 0.5%): {len(df):,} registros. Ingreso máx: ${q995:,.0f}")
    print(f"Ingreso promedio: ${df['ingreso_mensual'].mean():.2f} | Mediana: ${df['ingreso_mensual'].median():.2f}")

    cat_cols = [
        'sexo', 'rango_edad', 'nivel_instruccion', 'estado_civil',
        'autoidentificacion_etnica', 'area', 'provincia',
        'grupo_ocupacional', 'sector_empleo', 'categoria_ocupacional',
        'condicion_actividad'
    ]
    num_cols = ['edad', 'horas_semanales']
    feature_cols = cat_cols + num_cols

    # Split temporal
    train_mask = df['anio'].isin([2024, 2025])
    test_mask  = (df['anio'] == 2026) & (df['trimestre'] == 'Trimestre 1')
    df_train = df[train_mask].copy()
    df_test  = df[test_mask].copy()

    print(f"Train: {len(df_train):,} filas | Test: {len(df_test):,} filas")

    X_train = df_train[feature_cols]
    y_train = df_train['ingreso_mensual']
    X_test  = df_test[feature_cols]
    y_test  = df_test['ingreso_mensual']

    # Log1p transform del target (ingresos son muy asimétricos)
    y_train_log = np.log1p(y_train)
    y_test_log  = np.log1p(y_test)

    # Preprocessor
    preprocessor = ColumnTransformer([
        ('num', StandardScaler(), num_cols),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols)
    ])

    # -------------------------------------------------------------------------
    # Modelos y grids
    # -------------------------------------------------------------------------
    models_config = {
        'Ridge Regression': {
            'model': Ridge(),
            'params': {
                'regressor__alpha': [0.01, 0.1, 1.0, 10, 100, 1000]
            }
        },
        'ElasticNet': {
            'model': ElasticNet(max_iter=2000),
            'params': {
                'regressor__alpha': [0.01, 0.1, 1.0, 10],
                'regressor__l1_ratio': [0.1, 0.3, 0.5, 0.7, 0.9]
            }
        },
        'Random Forest Reg': {
            'model': RandomForestRegressor(random_state=42, n_jobs=-1),
            'params': {
                'regressor__n_estimators': [100, 200],
                'regressor__max_depth': [10, 20, None],
                'regressor__min_samples_leaf': [1, 5, 10]
            }
        },
        'Gradient Boosting Reg': {
            'model': GradientBoostingRegressor(random_state=42),
            'params': {
                'regressor__n_estimators': [100, 200],
                'regressor__learning_rate': [0.05, 0.1, 0.2],
                'regressor__max_depth': [3, 5]
            }
        },
        'LightGBM Reg': {
            'model': LGBMRegressor(random_state=42, n_jobs=-1, verbose=-1),
            'params': {
                'regressor__n_estimators': [100, 200, 300],
                'regressor__num_leaves': [31, 63, 127],
                'regressor__learning_rate': [0.05, 0.1, 0.2],
                'regressor__min_child_samples': [20, 50]
            }
        },
        'XGBoost Reg': {
            'model': xgb.XGBRegressor(random_state=42, n_jobs=-1, verbosity=0),
            'params': {
                'regressor__n_estimators': [100, 200, 300],
                'regressor__max_depth': [3, 5, 7],
                'regressor__learning_rate': [0.05, 0.1, 0.2],
                'regressor__subsample': [0.7, 0.9, 1.0]
            }
        }
    }

    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    predictions_dict = {}
    feature_importances = {}
    best_pipelines = {}

    for name, cfg in models_config.items():
        print(f"\n[{name}] Entrenando con RandomizedSearchCV (5-fold)...")
        t0 = time.time()

        pipe = Pipeline([
            ('preprocessor', preprocessor),
            ('regressor', cfg['model'])
        ])

        search = RandomizedSearchCV(
            pipe, cfg['params'],
            n_iter=10, cv=cv, scoring='neg_mean_absolute_error',
            n_jobs=-1, random_state=42, verbose=0
        )
        search.fit(X_train, y_train_log)
        best_pipe = search.best_estimator_
        best_pipelines[name] = best_pipe
        elapsed = time.time() - t0

        # Predict
        y_pred_log = best_pipe.predict(X_test)
        y_pred     = np.expm1(y_pred_log).clip(0)
        predictions_dict[name] = y_pred

        # Métricas en escala USD
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae  = mean_absolute_error(y_test, y_pred)
        r2   = r2_score(y_test, y_pred)

        # Métricas en escala log
        rmse_log = np.sqrt(mean_squared_error(y_test_log, y_pred_log))
        r2_log   = r2_score(y_test_log, y_pred_log)
        cv_mae   = -search.best_score_

        results[name] = {
            'RMSE (USD)': round(rmse, 2),
            'MAE (USD)': round(mae, 2),
            'R² (USD)': round(r2, 4),
            'RMSE (Log)': round(rmse_log, 4),
            'R² (Log)': round(r2_log, 4),
            'CV-MAE (Log)': round(cv_mae, 4),
            'Mejores Params': str(search.best_params_),
            'Tiempo (s)': round(elapsed, 1)
        }
        print(f"  R²={r2:.4f} | MAE=${mae:.2f} | RMSE=${rmse:.2f} | CV-MAE={cv_mae:.4f} | Tiempo={elapsed:.1f}s")
        print(f"  Mejores params: {search.best_params_}")

        # Feature importance
        reg = best_pipe.named_steps['regressor']
        if hasattr(reg, 'feature_importances_'):
            pre = best_pipe.named_steps['preprocessor']
            pre.fit(X_train)
            enc_cats = list(pre.named_transformers_['cat'].get_feature_names_out(cat_cols))
            feat_names = num_cols + enc_cats
            imp = reg.feature_importances_
            imp_norm = 100.0 * imp / imp.sum()
            feature_importances[name] = pd.Series(imp_norm, index=feat_names).sort_values(ascending=False).head(12)

    # Grafico comparativo MAE y R²
    results_df = pd.DataFrame(results).T
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    models_list = list(results_df.index)
    mae_vals  = results_df['MAE (USD)'].astype(float)
    r2_vals   = results_df['R² (USD)'].astype(float)

    colors = sns.color_palette("magma", len(models_list))
    axes[0].barh(models_list, mae_vals, color=colors)
    axes[0].set_xlabel('MAE (USD) — Menor es mejor')
    axes[0].set_title('Error Absoluto Medio por Modelo')
    for i, v in enumerate(mae_vals):
        axes[0].text(v + 2, i, f'${v:.0f}', va='center', fontsize=9)

    axes[1].barh(models_list, r2_vals, color=colors)
    axes[1].set_xlabel('R² — Mayor es mejor')
    axes[1].set_title('Coeficiente de Determinación por Modelo')
    for i, v in enumerate(r2_vals):
        axes[1].text(v + 0.002, i, f'{v:.3f}', va='center', fontsize=9)

    plt.suptitle('Comparativa de Modelos — Regresión de Ingreso Mensual\n(Test: 2026 Trimestre 1)', fontsize=12)
    plt.tight_layout()
    comp_path = os.path.join(ARTIFACTS_DIR, "improved_regression_comparison.png")
    plt.savefig(comp_path, dpi=150)
    plt.close()
    print(f"\nGuardado comparativa modelos: {comp_path}")

    # Scatter Actual vs Predicho para el mejor modelo (LightGBM)
    best_model_name = results_df['R² (USD)'].astype(float).idxmax()
    y_pred_best = predictions_dict[best_model_name]

    plt.figure(figsize=(9, 7))
    cap = float(y_test.quantile(0.95))
    mask_plot = (y_test <= cap) & (y_pred_best <= cap)
    plt.scatter(y_test[mask_plot], y_pred_best[mask_plot], alpha=0.2, s=5, color='steelblue')
    plt.plot([0, cap], [0, cap], 'r--', lw=2, label='Predicción perfecta')
    plt.xlabel('Ingreso Real (USD/mes)')
    plt.ylabel('Ingreso Predicho (USD/mes)')
    plt.title(f'Real vs. Predicho — {best_model_name}\n(Test: 2026 Q1 | R²={results[best_model_name]["R² (USD)"]:.3f})')
    plt.legend()
    plt.tight_layout()
    scatter_path = os.path.join(ARTIFACTS_DIR, "improved_regression_scatter.png")
    plt.savefig(scatter_path, dpi=150)
    plt.close()
    print(f"Guardado scatter: {scatter_path}")

    # Feature importance plot
    models_with_fi = list(feature_importances.keys())
    n = len(models_with_fi)
    if n > 0:
        cols_plot = min(n, 3)
        rows_plot = (n + cols_plot - 1) // cols_plot
        fig, axes = plt.subplots(rows_plot, cols_plot, figsize=(7*cols_plot, 5*rows_plot))
        axes = np.array(axes).flatten() if n > 1 else [axes]
        for i, mname in enumerate(models_with_fi):
            imp_s = feature_importances[mname]
            axes[i].barh(imp_s.index[::-1], imp_s.values[::-1], color=sns.color_palette("magma", len(imp_s)))
            axes[i].set_title(f'{mname}', fontsize=10)
            axes[i].set_xlabel('Importancia Relativa (%)')
        for j in range(i+1, len(axes)):
            axes[j].set_visible(False)
        plt.suptitle('Top 12 Features — Regresión de Ingresos', fontsize=13)
        plt.tight_layout()
        fi_path = os.path.join(ARTIFACTS_DIR, "improved_regression_fi.png")
        plt.savefig(fi_path, dpi=150)
        plt.close()
        print(f"Guardado Feature Importance: {fi_path}")

    # Tabla resumen
    csv_path = os.path.join(ARTIFACTS_DIR, "improved_regression_results.csv")
    results_df.to_csv(csv_path)

    print("\n" + "="*60)
    print("RESUMEN DE REGRESIÓN")
    print("="*60)
    print(results_df[['MAE (USD)', 'RMSE (USD)', 'R² (USD)', 'R² (Log)', 'CV-MAE (Log)']].to_string())
    print(f"\n>>> Mejor modelo: {best_model_name} (R²={results[best_model_name]['R² (USD)']:.4f}, MAE=${results[best_model_name]['MAE (USD)']:.2f})")

    return results_df, best_pipelines


# =============================================================================
# MAIN
# =============================================================================
def main():
    t_start = time.time()
    print_section("PIPELINE DE MACHINE LEARNING MEJORADO — ENEMDU DW")
    print("Datos: enemdu_dw (PostgreSQL) | Split: 2024-2025 train / 2026 Q1 test")
    
    engine = get_db_connection()

    class_results, _ = run_improved_classification(engine)
    reg_results,   _ = run_improved_regression(engine)

    elapsed = (time.time() - t_start) / 60
    print_section(f"PIPELINE COMPLETO EN {elapsed:.2f} MINUTOS")
    print("\nModelo ganador Clasificación:", class_results['ROC-AUC (Test)'].astype(float).idxmax(), 
          "| AUC =", class_results['ROC-AUC (Test)'].astype(float).max())
    print("Modelo ganador Regresión:", reg_results['R² (USD)'].astype(float).idxmax(),
          "| R² =", reg_results['R² (USD)'].astype(float).max())

if __name__ == '__main__':
    main()
