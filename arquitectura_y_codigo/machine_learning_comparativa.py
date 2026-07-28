"""
Pipeline ML — Comparativa SMOTE vs Undersampling con Búsqueda
==============================================================
Clasificación con SMOTE (sobremuestreo) y RandomUnderSampler (submuestreo)
optimizados mediante RandomizedSearchCV (5 iterations, 3-fold CV).
Evalúa y compara el rendimiento predictivo en la ENEMDU para detectar empleo adecuado.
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
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from lightgbm import LGBMClassifier
import xgboost as xgb
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import RandomUnderSampler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix
)

warnings.filterwarnings('ignore')

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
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

def run_pipeline(X_train_t, y_train, X_test_t, y_test, technique_name, n_iter=5):
    bar(f"EJECUTANDO BUSQUEDA CON: {technique_name}")
    
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    
    models_cfg = {
        'Logistic Regression': (
            LogisticRegression(max_iter=2000, solver='saga', random_state=42, n_jobs=-1),
            {'classifier__C': [0.1, 1, 10, 50]}
        ),
        'LightGBM': (
            LGBMClassifier(device='gpu', random_state=42, verbose=-1, n_jobs=-1),
            {
                'classifier__n_estimators': [100, 200],
                'classifier__num_leaves': [63, 127, 255],
                'classifier__learning_rate': [0.05, 0.1],
                'classifier__min_child_samples': [20, 50]
            }
        ),
        'XGBoost': (
            xgb.XGBClassifier(device='cuda', random_state=42, eval_metric='logloss', verbosity=0, n_jobs=-1),
            {
                'classifier__n_estimators': [200, 400],
                'classifier__max_depth': [6, 8],
                'classifier__learning_rate': [0.03, 0.05],
                'classifier__subsample': [0.7, 0.85]
            }
        ),
        'CatBoost': (
            CatBoostClassifier(task_type='GPU', random_seed=42, verbose=0),
            {
                'classifier__iterations': [300, 500],
                'classifier__learning_rate': [0.05, 0.1],
                'classifier__depth': [6, 8]
            }
        )
    }

    results = {}
    roc_data = {}
    conf_matrices = {}

    plt.figure(figsize=(11, 8))

    for name, (model, params) in models_cfg.items():
        print(f"\n[{technique_name} - {name}] Iniciando RandomizedSearchCV (n_iter={n_iter})...")
        t0 = time.time()
        
        pipe = Pipeline([('classifier', model)])
        
        # Búsqueda de hiperparámetros
        search = RandomizedSearchCV(
            pipe, params, n_iter=n_iter, cv=cv, scoring='roc_auc',
            n_jobs=1, random_state=42, verbose=0
        )

        try:
            search.fit(X_train_t, y_train)
            best_pipe = search.best_estimator_
        except Exception as e:
            print(f"  [WARN] GPU error en {name}, reintentando en CPU. Detalle: {e}")
            if 'LightGBM' in name:
                model.set_params(device='cpu')
            elif 'XGBoost' in name:
                model.set_params(device='cpu', tree_method='hist')
            elif 'CatBoost' in name:
                model.set_params(task_type='CPU')
            pipe = Pipeline([('classifier', model)])
            search = RandomizedSearchCV(
                pipe, params, n_iter=n_iter, cv=cv, scoring='roc_auc',
                n_jobs=-1, random_state=42, verbose=0
            )
            search.fit(X_train_t, y_train)
            best_pipe = search.best_estimator_

        t_search = elapsed(t0)
        print(f"  Búsqueda completada en {t_search}")
        print(f"  Mejores Parámetros: {search.best_params_}")

        y_pred = best_pipe.predict(X_test_t)
        y_prob = best_pipe.predict_proba(X_test_t)[:, 1]

        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, y_prob)

        results[name] = {
            'Accuracy': round(acc, 4),
            'Precision': round(prec, 4),
            'Recall': round(rec, 4),
            'F1-Score': round(f1, 4),
            'ROC-AUC (Test)': round(auc, 4),
            'Best Params': str(search.best_params_),
            'Tiempo': t_search
        }
        
        roc_data[name] = roc_curve(y_test, y_prob)
        conf_matrices[name] = confusion_matrix(y_test, y_pred)
        
        print(f"  [OK] Test-AUC={auc:.4f} | Recall={rec:.4f} | F1={f1:.4f} | Accuracy={acc:.4f}")
        
        # Plot ROC
        fpr, tpr, _ = roc_data[name]
        plt.plot(fpr, tpr, lw=2, label=f'{name} (AUC={auc:.3f})')

    # ROC Plot curves
    plt.plot([0,1],[0,1],'k--', lw=1, label='Random (AUC=0.5)')
    plt.xlabel('False Positive Rate (FPR)')
    plt.ylabel('True Positive Rate (TPR)')
    plt.title(f'Curvas ROC con {technique_name} — Clasificación Empleo Adecuado\n(Test: 2026 Trimestre 1)')
    plt.legend(loc='lower right', fontsize=9)
    plt.tight_layout()
    
    # Save ROC curves
    tech_lbl = technique_name.lower().replace(" ", "_")
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        p = os.path.join(d, f"{tech_lbl}_classification_roc.png")
        plt.savefig(p, dpi=150)
    plt.close()

    # Save Results Table
    df_res = pd.DataFrame(results).T
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        csv_p = os.path.join(d, f"{tech_lbl}_classification_results.csv")
        df_res.to_csv(csv_p)
    
    best_model_name = df_res['ROC-AUC (Test)'].astype(float).idxmax()
    print(f"\n[{technique_name} - MEJOR MODELO] {best_model_name}")
    print(f"Matriz de Confusión:\n{conf_matrices[best_model_name]}")

    # Plot Confusion Matrix of the best model
    cm = conf_matrices[best_model_name]
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False,
                xticklabels=['Otro (0)', 'Emp. Adecuado (1)'],
                yticklabels=['Otro (0)', 'Emp. Adecuado (1)'])
    plt.ylabel('Real')
    plt.xlabel('Predicho')
    plt.title(f'Matriz de Confusión — {best_model_name} ({technique_name})\n(Test Set 2026 Q1)')
    plt.tight_layout()
    
    for d in [SESSION_ARTIFACTS_DIR, WORKSPACE_DIR]:
        p = os.path.join(d, f"{tech_lbl}_confusion_matrix.png")
        plt.savefig(p, dpi=150)
    plt.close()

    return df_res, conf_matrices[best_model_name], best_model_name

def main():
    t_start = time.time()
    engine = create_engine(DB_URL)
    
    df = load_classification_data(engine)
    print(f"Extraídos {len(df):,} registros.")

    df['target'] = (df['condicion_actividad'] == 'Empleo Adecuado').astype(int)
    
    cat_cols = ['sexo','rango_edad','nivel_instruccion','estado_civil',
                'autoidentificacion_etnica','area','provincia',
                'grupo_ocupacional','sector_empleo','categoria_ocupacional']
    num_cols = ['edad']
    feat_cols = cat_cols + num_cols

    df_train = df[df['anio'].isin([2024,2025])]
    df_test  = df[(df['anio']==2026) & (df['trimestre']=='Trimestre 1')]
    print(f"Train set original: {len(df_train):,} | Test set (2026 Q1): {len(df_test):,}")

    X_tr, y_tr = df_train[feat_cols], df_train['target']
    X_te, y_te = df_test[feat_cols],  df_test['target']

    # Preprocesamiento
    pre = build_preprocessor(num_cols, cat_cols)
    X_tr_t = pre.fit_transform(X_tr)
    X_te_t = pre.transform(X_te)

    # 1. EJECUTAR PIPELINE CON SMOTE (OVERSAMPLING)
    print("\nAplicando SMOTE sobre el conjunto de entrenamiento...")
    t_smote_balance = time.time()
    smote = SMOTE(random_state=42)
    X_tr_smote, y_tr_smote = smote.fit_resample(X_tr_t, y_tr)
    print(f"SMOTE completado en {elapsed(t_smote_balance)}")
    print(f"Distribución post-SMOTE: Empleo Adecuado: {sum(y_tr_smote == 1):,} | Otros: {sum(y_tr_smote == 0):,}")
    
    # Ejecutamos búsqueda para SMOTE (usamos n_iter=4 para asegurar velocidad por tamaño)
    smote_results, smote_cm, smote_best = run_pipeline(X_tr_smote, y_tr_smote, X_te_t, y_te, "SMOTE", n_iter=4)

    # 2. EJECUTAR PIPELINE CON UNDERSAMPLING (SUBMUESTREO)
    print("\nAplicando RandomUnderSampler sobre el conjunto de entrenamiento...")
    t_under_balance = time.time()
    rus = RandomUnderSampler(random_state=42)
    X_tr_under, y_tr_under = rus.fit_resample(X_tr_t, y_tr)
    print(f"Submuestreo completado en {elapsed(t_under_balance)}")
    print(f"Distribución post-Submuestreo: Empleo Adecuado: {sum(y_tr_under == 1):,} | Otros: {sum(y_tr_under == 0):,}")
    
    # Ejecutamos búsqueda para Submuestreo (n_iter=5 ya que es más rápido)
    under_results, under_cm, under_best = run_pipeline(X_tr_under, y_tr_under, X_te_t, y_te, "Undersampling", n_iter=5)

    # RESUMEN COMPARATIVO FINAL EN PANTALLA
    bar("RESUMEN COMPARATIVO DE BUSQUEDA")
    print("\n>>> RESULTADOS CON SMOTE:")
    print(smote_results[['Accuracy','Precision','Recall','F1-Score','ROC-AUC (Test)','Tiempo']])
    print(f"Mejor Modelo SMOTE: {smote_best}")
    print(f"Confusión SMOTE:\n{smote_cm}")

    print("\n>>> RESULTADOS CON UNDERSAMPLING:")
    print(under_results[['Accuracy','Precision','Recall','F1-Score','ROC-AUC (Test)','Tiempo']])
    print(f"Mejor Modelo Undersampling: {under_best}")
    print(f"Confusión Undersampling:\n{under_cm}")

    print(f"\nComparación completada con éxito en {elapsed(t_start)}")

if __name__ == '__main__':
    main()
