"""
Pipeline ML — Clasificación con SMOTE
=====================================
Clasificación con SMOTE (Synthetic Minority Over-sampling Technique) para comparar con el balanceo de pesos.
Modelos con hiperparámetros óptimos anteriores (sin pesos de clase):
  - Logistic Regression (C=50)
  - LightGBM (num_leaves=255, n_estimators=200, min_child_samples=20, learning_rate=0.05, feature_fraction=0.85)
  - XGBoost (subsample=0.7, n_estimators=600, max_depth=8, learning_rate=0.03, colsample_bytree=0.85)
  - CatBoost (learning_rate=0.05, l2_leaf_reg=3, iterations=700, depth=8)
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

from sklearn.preprocessing import StandardScaler, OrdinalEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from lightgbm import LGBMClassifier
import xgboost as xgb
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTE
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix
)

warnings.filterwarnings('ignore')

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
# Current session artifacts directory
SESSION_ARTIFACTS_DIR = r"C:\Users\xavit\.gemini\antigravity-ide\brain\c68b2324-18b9-44e2-86c5-e1803b62958b"
WORKSPACE_DIR = r"c:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse"

os.makedirs(SESSION_ARTIFACTS_DIR, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams.update({'font.size': 11})

def bar(t): print(f"\n{'='*60}\n  {t}\n{'='*60}")
def elapsed(t0): return f"{time.time()-t0:.1f}s"

def load_classification_data(engine):
    print("Cargando datos de la base de datos...")
    return pd.read_sql("""
        SELECT d.sexo, d.edad, d.rango_edad, d.nivel_instruccion,
               d.estado_civil, d.autoidentificacion_etnica,
               g.area, g.provincia,
               l.grupo_ocupacional, l.sector_empleo, l.categoria_ocupacional,
               t.anio, t.trimestre, l.condicion_actividad
        FROM fact_estadisticas_laborales f
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        WHERE d.edad >= 15
    """, engine)

def build_preprocessor(num_cols, cat_cols):
    return ColumnTransformer([
        ('num', StandardScaler(), num_cols),
        ('cat', OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1), cat_cols)
    ])

def main():
    t_start = time.time()
    bar("CLASIFICACIÓN CON BALANCEO SMOTE")
    engine = create_engine(DB_URL)
    
    df = load_classification_data(engine)
    print(f"Extraídos {len(df):,} registros.")

    df['target'] = (df['condicion_actividad'] == 'Empleo Adecuado').astype(int)
    pos = df['target'].sum()
    neg = len(df) - pos
    print(f"Original - Empleo Adecuado: {pos:,} ({100*pos/len(df):.1f}%) | Otros: {neg:,} ({100*neg/len(df):.1f}%)")

    cat_cols = ['sexo','rango_edad','nivel_instruccion','estado_civil',
                'autoidentificacion_etnica','area','provincia',
                'grupo_ocupacional','sector_empleo','categoria_ocupacional']
    num_cols = ['edad']
    feat_cols = cat_cols + num_cols

    df_train = df[df['anio'].isin([2024,2025])]
    df_test  = df[(df['anio']==2026) & (df['trimestre']=='Trimestre 1')]
    print(f"Train set: {len(df_train):,} | Test set (2026 Q1): {len(df_test):,}")

    X_tr, y_tr = df_train[feat_cols], df_train['target']
    X_te, y_te = df_test[feat_cols],  df_test['target']

    # Preprocesamiento
    pre = build_preprocessor(num_cols, cat_cols)
    X_tr_t = pre.fit_transform(X_tr)
    X_te_t = pre.transform(X_te)

    # Balanceo con SMOTE
    print("\nAplicando SMOTE sobre el conjunto de entrenamiento...")
    t_smote = time.time()
    smote = SMOTE(random_state=42)
    X_tr_res, y_tr_res = smote.fit_resample(X_tr_t, y_tr)
    print(f"SMOTE completado en {elapsed(t_smote)}")
    print(f"Distribución post-SMOTE: Empleo Adecuado: {sum(y_tr_res == 1):,} | Otros: {sum(y_tr_res == 0):,}")

    # Modelos con mejores parámetros (sin class weights)
    models_cfg = {
        'Logistic Regression (SMOTE)': LogisticRegression(
            C=50, max_iter=2000, solver='saga', random_state=42, n_jobs=-1
        ),
        'LightGBM (SMOTE)': LGBMClassifier(
            device='gpu', num_leaves=255, n_estimators=200, min_child_samples=20,
            learning_rate=0.05, feature_fraction=0.85, random_state=42, verbose=-1, n_jobs=-1
        ),
        'XGBoost (SMOTE)': xgb.XGBClassifier(
            device='cuda', subsample=0.7, n_estimators=600, max_depth=8,
            learning_rate=0.03, colsample_bytree=0.85, random_state=42,
            eval_metric='logloss', verbosity=0, n_jobs=-1
        ),
        'CatBoost (SMOTE)': CatBoostClassifier(
            task_type='GPU', learning_rate=0.05, l2_leaf_reg=3, iterations=700,
            depth=8, random_seed=42, verbose=0
        )
    }

    results = {}
    roc_data = {}
    conf_matrices = {}

    plt.figure(figsize=(11, 8))

    for name, model in models_cfg.items():
        print(f"\nEntrenando {name}...")
        t0 = time.time()
        
        # Intentar con GPU, si falla caer en CPU
        try:
            model.fit(X_tr_res, y_tr_res)
        except Exception as e:
            print(f"  [WARN] GPU error en {name}, reintentando en CPU. Detalle: {e}")
            if 'LightGBM' in name:
                model.set_params(device='cpu')
            elif 'XGBoost' in name:
                model.set_params(device='cpu', tree_method='hist')
            elif 'CatBoost' in name:
                model.set_params(task_type='CPU')
            model.fit(X_tr_res, y_tr_res)

        t_train = elapsed(t0)
        print(f"  Entrenado en {t_train}")

        y_pred = model.predict(X_te_t)
        y_prob = model.predict_proba(X_te_t)[:, 1]

        acc = accuracy_score(y_te, y_pred)
        prec = precision_score(y_te, y_pred, zero_division=0)
        rec = recall_score(y_te, y_pred, zero_division=0)
        f1 = f1_score(y_te, y_pred, zero_division=0)
        auc = roc_auc_score(y_te, y_prob)

        results[name] = {
            'Accuracy': round(acc, 4),
            'Precision': round(prec, 4),
            'Recall': round(rec, 4),
            'F1-Score': round(f1, 4),
            'ROC-AUC (Test)': round(auc, 4),
            'Tiempo': t_train
        }
        
        roc_data[name] = roc_curve(y_te, y_prob)
        conf_matrices[name] = confusion_matrix(y_te, y_pred)
        
        print(f"  [OK] Test-AUC={auc:.4f} | Recall={rec:.4f} | F1={f1:.4f} | Accuracy={acc:.4f}")
        
        # Plot ROC
        fpr, tpr, _ = roc_data[name]
        plt.plot(fpr, tpr, lw=2, label=f'{name} (AUC={auc:.3f})')

    # ROC Plot curves
    plt.plot([0,1],[0,1],'k--', lw=1, label='Random (AUC=0.5)')
    plt.xlabel('False Positive Rate (FPR)')
    plt.ylabel('True Positive Rate (TPR)')
    plt.title('Curvas ROC con Balanceo SMOTE — Clasificación Empleo Adecuado\n(Test: 2026 Trimestre 1)')
    plt.legend(loc='lower right', fontsize=9)
    plt.tight_layout()
    
    # Save ROC curves
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        p = os.path.join(d, "smote_classification_roc.png")
        plt.savefig(p, dpi=150)
        print(f"ROC Guardado en: {p}")
    plt.close()

    # Save Results Table
    df_res = pd.DataFrame(results).T
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        csv_p = os.path.join(d, "smote_classification_results.csv")
        df_res.to_csv(csv_p)
        print(f"Resultados CSV guardados en: {csv_p}")

    bar("RESUMEN DE RESULTADOS CON SMOTE")
    print(df_res[['Accuracy','Precision','Recall','F1-Score','ROC-AUC (Test)','Tiempo']].to_string())

    # Get Best Model based on F1-Score / AUC-ROC
    best_model_name = df_res['ROC-AUC (Test)'].astype(float).idxmax()
    print(f"\n[MEJOR MODELO SMOTE] {best_model_name}")
    print(f"Matriz de Confusión del mejor modelo:\n{conf_matrices[best_model_name]}")

    # Plot Confusion Matrix of the best model
    cm = conf_matrices[best_model_name]
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False,
                xticklabels=['Otro (0)', 'Emp. Adecuado (1)'],
                yticklabels=['Otro (0)', 'Emp. Adecuado (1)'])
    plt.ylabel('Real')
    plt.xlabel('Predicho')
    plt.title(f'Matriz de Confusión — {best_model_name}\n(Test Set 2026 Q1)')
    plt.tight_layout()
    
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        p = os.path.join(d, "smote_confusion_matrix.png")
        plt.savefig(p, dpi=150)
        print(f"Matriz de Confusión Guardada en: {p}")
    plt.close()

    print(f"\nEjecución total completada en {elapsed(t_start)}")

if __name__ == '__main__':
    main()
