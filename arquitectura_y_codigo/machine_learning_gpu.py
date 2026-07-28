"""
Pipeline ML — GPU Only (RTX 3050 CUDA)
=======================================
Clasificación:  LightGBM (GPU) | XGBoost (CUDA) | CatBoost (GPU) | LogReg (baseline rápido)
Regresión:      LightGBM (GPU) | XGBoost (CUDA) | CatBoost (GPU) | Ridge (baseline rápido)
Dataset: 506k train / 62k test — split temporal 2024-2025 vs 2026 Q1
"""

import os, time, warnings
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, KFold
from sklearn.preprocessing import StandardScaler, OrdinalEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression, Ridge
from lightgbm import LGBMClassifier, LGBMRegressor
import xgboost as xgb
from catboost import CatBoostClassifier, CatBoostRegressor
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve,
    mean_squared_error, mean_absolute_error, r2_score
)

warnings.filterwarnings('ignore')

DB_URL        = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
ARTIFACTS_DIR = r"C:\Users\xavit\.gemini\antigravity-ide\brain\f22eaff5-18ca-4769-adee-90684a6377b3"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams.update({'font.size': 11})

def bar(t): print(f"\n{'='*60}\n  {t}\n{'='*60}")
def elapsed(t0): return f"{time.time()-t0:.1f}s"

# =============================================================================
# DATA EXTRACTION
# =============================================================================
def load_classification_data(engine):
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

def load_regression_data(engine):
    return pd.read_sql("""
        SELECT f.cantidad_poblacion, f.ingreso_total_expandido, f.horas_totales_expandidas,
               d.sexo, d.edad, d.rango_edad, d.nivel_instruccion,
               d.estado_civil, d.autoidentificacion_etnica,
               g.area, g.provincia,
               l.grupo_ocupacional, l.sector_empleo, l.categoria_ocupacional,
               l.condicion_actividad, t.anio, t.trimestre
        FROM fact_estadisticas_laborales f
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        WHERE f.ingreso_total_expandido > 0 AND f.cantidad_poblacion > 0 AND d.edad >= 15
    """, engine)

# =============================================================================
# PREPROCESSOR — OrdinalEncoder para CatBoost compatibility
# =============================================================================
def build_preprocessor(num_cols, cat_cols):
    return ColumnTransformer([
        ('num', StandardScaler(), num_cols),
        ('cat', OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1), cat_cols)
    ])

# =============================================================================
# CLASIFICACIÓN
# =============================================================================
def run_classification(engine):
    bar("CLASIFICACIÓN GPU: Predecir Empleo Adecuado")

    df = load_classification_data(engine)
    print(f"Extraídos {len(df):,} registros.")

    df['target'] = (df['condicion_actividad'] == 'Empleo Adecuado').astype(int)
    pos = df['target'].sum(); neg = len(df) - pos
    ratio = neg / pos
    print(f"Empleo Adecuado: {pos:,} ({100*pos/len(df):.1f}%) | Otros: {neg:,} ({100*neg/len(df):.1f}%) | ratio={ratio:.1f}x")

    cat_cols = ['sexo','rango_edad','nivel_instruccion','estado_civil',
                'autoidentificacion_etnica','area','provincia',
                'grupo_ocupacional','sector_empleo','categoria_ocupacional']
    num_cols = ['edad']
    feat_cols = cat_cols + num_cols

    df_train = df[df['anio'].isin([2024,2025])]
    df_test  = df[(df['anio']==2026) & (df['trimestre']=='Trimestre 1')]
    print(f"Train: {len(df_train):,} | Test: {len(df_test):,}")

    X_tr, y_tr = df_train[feat_cols], df_train['target']
    X_te, y_te = df_test[feat_cols],  df_test['target']

    pre = build_preprocessor(num_cols, cat_cols)
    cv  = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Pre-fit preprocessor to get feature count for CatBoost cat_features
    X_tr_t = pre.fit_transform(X_tr)
    cat_feature_indices = list(range(len(num_cols), X_tr_t.shape[1]))

    models_cfg = {
        'Logistic Regression\n(CPU baseline)': (
            LogisticRegression(class_weight='balanced', max_iter=2000,
                               solver='saga', random_state=42, n_jobs=-1),
            {'classifier__C': [0.01, 0.1, 1, 10, 50, 100]}
        ),
        'LightGBM\n(GPU)': (
            LGBMClassifier(device='gpu', class_weight='balanced',
                           random_state=42, verbose=-1, n_jobs=1),
            {'classifier__n_estimators': [200, 400, 600],
             'classifier__num_leaves': [63, 127, 255],
             'classifier__learning_rate': [0.03, 0.05, 0.1, 0.15],
             'classifier__min_child_samples': [20, 50, 100],
             'classifier__feature_fraction': [0.7, 0.85, 1.0]}
        ),
        'XGBoost\n(CUDA)': (
            xgb.XGBClassifier(device='cuda', scale_pos_weight=ratio,
                              random_state=42, eval_metric='logloss',
                              verbosity=0, n_jobs=1),
            {'classifier__n_estimators': [200, 400, 600],
             'classifier__max_depth': [4, 6, 8],
             'classifier__learning_rate': [0.03, 0.05, 0.1, 0.15],
             'classifier__subsample': [0.7, 0.85, 1.0],
             'classifier__colsample_bytree': [0.7, 0.85, 1.0]}
        ),
        'CatBoost\n(GPU)': (
            CatBoostClassifier(task_type='GPU', auto_class_weights='Balanced',
                               random_seed=42, verbose=0),
            {'classifier__iterations': [300, 500, 700],
             'classifier__learning_rate': [0.03, 0.05, 0.1],
             'classifier__depth': [4, 6, 8, 10],
             'classifier__l2_leaf_reg': [1, 3, 5, 10]}
        ),
    }

    results, roc_data, fis = {}, {}, {}
    plt.figure(figsize=(11, 8))

    for name, (model, params) in models_cfg.items():
        label = name.replace('\n', ' ')
        print(f"\n[{label}] RandomizedSearchCV 5-fold, n_iter=15...", flush=True)
        t0 = time.time()

        pipe = Pipeline([('preprocessor', pre), ('classifier', model)])

        try:
            search = RandomizedSearchCV(pipe, params, n_iter=15, cv=cv,
                                        scoring='roc_auc', n_jobs=1,
                                        random_state=42, verbose=2)
            search.fit(X_tr, y_tr)
            best = search.best_estimator_
        except Exception as e:
            print(f"  [WARN] GPU error, fallback CPU: {e}", flush=True)
            if 'LightGBM' in name:
                model.set_params(device='cpu')
            elif 'XGBoost' in name:
                model.set_params(device='cpu', tree_method='hist')
            elif 'CatBoost' in name:
                model.set_params(task_type='CPU')
            pipe = Pipeline([('preprocessor', pre), ('classifier', model)])
            search = RandomizedSearchCV(pipe, params, n_iter=15, cv=cv,
                                        scoring='roc_auc', n_jobs=-1,
                                        random_state=42, verbose=2)
            search.fit(X_tr, y_tr)
            best = search.best_estimator_

        y_pred = best.predict(X_te)
        y_prob = best.predict_proba(X_te)[:, 1]

        results[label] = {
            'Accuracy':        round(accuracy_score(y_te, y_pred), 4),
            'Precision':       round(precision_score(y_te, y_pred, zero_division=0), 4),
            'Recall':          round(recall_score(y_te, y_pred, zero_division=0), 4),
            'F1-Score':        round(f1_score(y_te, y_pred, zero_division=0), 4),
            'ROC-AUC (Test)':  round(roc_auc_score(y_te, y_prob), 4),
            'ROC-AUC (CV-5k)': round(search.best_score_, 4),
            'Best Params':     str(search.best_params_),
            'Tiempo':          elapsed(t0)
        }
        roc_data[label] = roc_curve(y_te, y_prob)

        # Feature importance
        clf = best.named_steps['classifier']
        if hasattr(clf, 'feature_importances_'):
            imp = clf.feature_importances_
            imp_norm = 100.0 * imp / imp.sum()
            n_feats = X_tr_t.shape[1]
            feat_names = num_cols + [f'cat_{i}' for i in range(n_feats - len(num_cols))]
            fis[label] = pd.Series(imp_norm, index=feat_names[:len(imp_norm)]).sort_values(ascending=False).head(10)

        m = results[label]
        fpr, tpr, _ = roc_data[label]
        plt.plot(fpr, tpr, lw=2, label=f'{label.split(chr(10))[0]} (AUC={m["ROC-AUC (Test)"]:.3f})')
        print(f"  [OK] CV-AUC={m['ROC-AUC (CV-5k)']:.4f} | Test-AUC={m['ROC-AUC (Test)']:.4f} | F1={m['F1-Score']:.4f} | Recall={m['Recall']:.4f} | {m['Tiempo']}", flush=True)

    # ROC Plot
    plt.plot([0,1],[0,1],'k--', lw=1, label='Random (AUC=0.5)')
    plt.xlabel('FPR'); plt.ylabel('TPR')
    plt.title('Curvas ROC — Clasificación Empleo Adecuado\n(Train: 2024-2025 | Test: 2026 Q1)')
    plt.legend(loc='lower right', fontsize=9); plt.tight_layout()
    p = os.path.join(ARTIFACTS_DIR, "final_classification_roc.png")
    plt.savefig(p, dpi=150); plt.close(); print(f"\n[PLOT] ROC guardado: {p}")

    # Feature Importance Plot
    if fis:
        n = len(fis)
        fig, axes = plt.subplots(1, n, figsize=(7*n, 6))
        axes = [axes] if n == 1 else list(axes)
        for i, (mn, imp_s) in enumerate(fis.items()):
            axes[i].barh(imp_s.index[::-1], imp_s.values[::-1],
                         color=sns.color_palette("viridis", len(imp_s)))
            axes[i].set_title(mn.split('\n')[0], fontsize=10)
            axes[i].set_xlabel('Importancia (%)')
        plt.suptitle('Top 10 Features — Clasificación GPU', fontsize=12)
        plt.tight_layout()
        p = os.path.join(ARTIFACTS_DIR, "final_classification_fi.png")
        plt.savefig(p, dpi=150); plt.close(); print(f"[PLOT] FI guardado: {p}")

    df_res = pd.DataFrame(results).T
    df_res.to_csv(os.path.join(ARTIFACTS_DIR, "final_classification_results.csv"))

    bar("RESULTADOS CLASIFICACIÓN")
    print(df_res[['Accuracy','Precision','Recall','F1-Score','ROC-AUC (Test)','ROC-AUC (CV-5k)','Tiempo']].to_string())
    best_name = df_res['ROC-AUC (Test)'].astype(float).idxmax()
    print(f"[MEJOR] {best_name} | AUC={df_res.loc[best_name,'ROC-AUC (Test)']} | F1={df_res.loc[best_name,'F1-Score']}")
    return df_res

# =============================================================================
# REGRESIÓN
# =============================================================================
def run_regression(engine):
    bar("REGRESIÓN GPU: Predicción de Ingreso Mensual")

    df = load_regression_data(engine)
    print(f"Extraídos {len(df):,} registros con ingreso > 0.")

    df['ingreso_mensual']  = df['ingreso_total_expandido'] / df['cantidad_poblacion']
    df['horas_semanales']  = (df['horas_totales_expandidas'] / df['cantidad_poblacion']).fillna(0).clip(0,100)
    q995 = df['ingreso_mensual'].quantile(0.995)
    df   = df[df['ingreso_mensual'] <= q995].copy()
    print(f"Tras filtrar outliers top 0.5%: {len(df):,} | Promedio=${df['ingreso_mensual'].mean():.2f} | Mediana=${df['ingreso_mensual'].median():.2f}")

    cat_cols = ['sexo','rango_edad','nivel_instruccion','estado_civil',
                'autoidentificacion_etnica','area','provincia',
                'grupo_ocupacional','sector_empleo','categoria_ocupacional']
    num_cols = ['edad','horas_semanales']
    feat_cols = cat_cols + num_cols

    df_train = df[df['anio'].isin([2024,2025])]
    df_test  = df[(df['anio']==2026) & (df['trimestre']=='Trimestre 1')]
    print(f"Train: {len(df_train):,} | Test: {len(df_test):,}")

    X_tr, y_tr = df_train[feat_cols], df_train['ingreso_mensual']
    X_te, y_te = df_test[feat_cols],  df_test['ingreso_mensual']
    y_tr_log = np.log1p(y_tr); y_te_log = np.log1p(y_te)

    pre = build_preprocessor(num_cols, cat_cols)
    cv  = KFold(n_splits=5, shuffle=True, random_state=42)

    X_tr_t = pre.fit_transform(X_tr)
    cat_feature_indices = list(range(len(num_cols), X_tr_t.shape[1]))

    models_cfg = {
        'Ridge\n(CPU baseline)': (
            Ridge(),
            {'regressor__alpha': [0.001, 0.01, 0.1, 1, 10, 100, 1000]}
        ),
        'LightGBM\n(GPU)': (
            LGBMRegressor(device='gpu', random_state=42, verbose=-1, n_jobs=1),
            {'regressor__n_estimators': [200, 400, 600],
             'regressor__num_leaves': [63, 127, 255],
             'regressor__learning_rate': [0.03, 0.05, 0.1, 0.15],
             'regressor__min_child_samples': [20, 50, 100],
             'regressor__feature_fraction': [0.7, 0.85, 1.0]}
        ),
        'XGBoost\n(CUDA)': (
            xgb.XGBRegressor(device='cuda', random_state=42,
                             verbosity=0, n_jobs=1),
            {'regressor__n_estimators': [200, 400, 600],
             'regressor__max_depth': [4, 6, 8],
             'regressor__learning_rate': [0.03, 0.05, 0.1, 0.15],
             'regressor__subsample': [0.7, 0.85, 1.0],
             'regressor__colsample_bytree': [0.7, 0.85, 1.0]}
        ),
        'CatBoost\n(GPU)': (
            CatBoostRegressor(task_type='GPU', random_seed=42, verbose=0),
            {'regressor__iterations': [300, 500, 700],
             'regressor__learning_rate': [0.03, 0.05, 0.1],
             'regressor__depth': [4, 6, 8, 10],
             'regressor__l2_leaf_reg': [1, 3, 5, 10]}
        ),
    }

    results, preds, fis = {}, {}, {}

    for name, (model, params) in models_cfg.items():
        label = name.replace('\n', ' ')
        print(f"\n[{label}] RandomizedSearchCV 5-fold, n_iter=15...", flush=True)
        t0 = time.time()

        pipe = Pipeline([('preprocessor', pre), ('regressor', model)])

        try:
            search = RandomizedSearchCV(pipe, params, n_iter=15, cv=cv,
                                        scoring='neg_mean_absolute_error',
                                        n_jobs=1, random_state=42, verbose=2)
            search.fit(X_tr, y_tr_log)
            best = search.best_estimator_
        except Exception as e:
            print(f"  [WARN] GPU error, fallback CPU: {e}", flush=True)
            if 'LightGBM' in name:
                model.set_params(device='cpu')
            elif 'XGBoost' in name:
                model.set_params(device='cpu', tree_method='hist')
            elif 'CatBoost' in name:
                model.set_params(task_type='CPU')
            pipe = Pipeline([('preprocessor', pre), ('regressor', model)])
            search = RandomizedSearchCV(pipe, params, n_iter=15, cv=cv,
                                        scoring='neg_mean_absolute_error',
                                        n_jobs=-1, random_state=42, verbose=2)
            search.fit(X_tr, y_tr_log)
            best = search.best_estimator_

        y_pred_log = best.predict(X_te)
        y_pred     = np.expm1(y_pred_log).clip(0)
        preds[label] = y_pred

        rmse    = np.sqrt(mean_squared_error(y_te, y_pred))
        mae     = mean_absolute_error(y_te, y_pred)
        r2      = r2_score(y_te, y_pred)
        r2_log  = r2_score(y_te_log, y_pred_log)
        cv_mae  = -search.best_score_

        results[label] = {
            'MAE (USD)':    round(mae, 2),
            'RMSE (USD)':   round(rmse, 2),
            'R2 (USD)':     round(r2, 4),
            'R2 (Log)':     round(r2_log, 4),
            'CV-MAE (Log)': round(cv_mae, 4),
            'Best Params':  str(search.best_params_),
            'Tiempo':       elapsed(t0)
        }

        # Feature importance
        reg = best.named_steps['regressor']
        if hasattr(reg, 'feature_importances_'):
            imp = reg.feature_importances_
            imp_norm = 100.0 * imp / imp.sum()
            n_feats  = X_tr_t.shape[1]
            feat_names = num_cols + [f'cat_{i}' for i in range(n_feats - len(num_cols))]
            fis[label] = pd.Series(imp_norm, index=feat_names[:len(imp_norm)]).sort_values(ascending=False).head(10)

        m = results[label]
        print(f"  [OK] R2={m['R2 (USD)']:.4f} | MAE=${m['MAE (USD)']:.2f} | RMSE=${m['RMSE (USD)']:.2f} | CV-MAE={m['CV-MAE (Log)']:.4f} | {m['Tiempo']}", flush=True)

    df_res = pd.DataFrame(results).T

    # Comparativa bar chart
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    palette   = sns.color_palette("magma", len(df_res))
    mae_vals  = df_res['MAE (USD)'].astype(float)
    r2_vals   = df_res['R2 (USD)'].astype(float)
    mae_vals.plot.barh(ax=axes[0], color=palette)
    axes[0].set_title('MAE (USD) — Menor es mejor'); axes[0].set_xlabel('USD')
    for i, v in enumerate(mae_vals): axes[0].text(v+1, i, f'${v:.0f}', va='center', fontsize=9)
    r2_vals.plot.barh(ax=axes[1], color=palette)
    axes[1].set_title('R2 — Mayor es mejor')
    for i, v in enumerate(r2_vals): axes[1].text(v+0.002, i, f'{v:.3f}', va='center', fontsize=9)
    plt.suptitle('Comparativa Regresión GPU — Ingreso Mensual\n(Train: 2024-2025 | Test: 2026 Q1)', fontsize=12)
    plt.tight_layout()
    p = os.path.join(ARTIFACTS_DIR, "final_regression_comparison.png")
    plt.savefig(p, dpi=150); plt.close(); print(f"\n[PLOT] Comparativa guardada: {p}")

    # Scatter mejor modelo
    best_name  = df_res['R2 (USD)'].astype(float).idxmax()
    y_pred_best = preds[best_name]
    cap = float(y_te.quantile(0.95))
    mask = (y_te <= cap) & (y_pred_best <= cap)
    plt.figure(figsize=(9, 7))
    plt.scatter(y_te[mask], y_pred_best[mask], alpha=0.15, s=4, color='teal')
    plt.plot([0,cap],[0,cap],'r--', lw=2, label='Predicción perfecta')
    plt.xlabel('Ingreso Real (USD/mes)'); plt.ylabel('Ingreso Predicho (USD/mes)')
    plt.title(f'Real vs. Predicho — {best_name}\nR2={results[best_name]["R2 (USD)"]:.3f} | MAE=${results[best_name]["MAE (USD)"]:.2f}')
    plt.legend(); plt.tight_layout()
    p = os.path.join(ARTIFACTS_DIR, "final_regression_scatter.png")
    plt.savefig(p, dpi=150); plt.close(); print(f"[PLOT] Scatter guardado: {p}")

    # Feature Importance
    if fis:
        n = len(fis)
        fig, axes = plt.subplots(1, n, figsize=(7*n, 6))
        axes = [axes] if n == 1 else list(axes)
        for i, (mn, imp_s) in enumerate(fis.items()):
            axes[i].barh(imp_s.index[::-1], imp_s.values[::-1],
                         color=sns.color_palette("magma", len(imp_s)))
            axes[i].set_title(mn.split(' ')[0], fontsize=10)
            axes[i].set_xlabel('Importancia (%)')
        plt.suptitle('Top 10 Features — Regresión GPU', fontsize=12)
        plt.tight_layout()
        p = os.path.join(ARTIFACTS_DIR, "final_regression_fi.png")
        plt.savefig(p, dpi=150); plt.close(); print(f"[PLOT] FI guardado: {p}")

    df_res.to_csv(os.path.join(ARTIFACTS_DIR, "final_regression_results.csv"))

    bar("RESULTADOS REGRESIÓN")
    print(df_res[['MAE (USD)','RMSE (USD)','R2 (USD)','R2 (Log)','CV-MAE (Log)','Tiempo']].to_string())
    print(f"[MEJOR] {best_name} | R2={results[best_name]['R2 (USD)']} | MAE=${results[best_name]['MAE (USD)']}")
    return df_res

# =============================================================================
def main():
    t0 = time.time()
    bar("ML PIPELINE GPU ONLY — RTX 3050 CUDA — ENEMDU DW")
    print("Modelos: LightGBM(GPU) | XGBoost(CUDA) | CatBoost(GPU) + baselines lineales rapidos")
    engine = create_engine(DB_URL)
    c_res  = run_classification(engine)
    r_res  = run_regression(engine)
    mins   = (time.time()-t0)/60
    bar(f"PIPELINE COMPLETO EN {mins:.2f} MINUTOS")
    print(f"Clasificacion -- [MEJOR] {c_res['ROC-AUC (Test)'].astype(float).idxmax()} | AUC={c_res['ROC-AUC (Test)'].astype(float).max():.4f}")
    print(f"Regresion     -- [MEJOR] {r_res['R2 (USD)'].astype(float).idxmax()} | R2={r_res['R2 (USD)'].astype(float).max():.4f}")

if __name__ == '__main__':
    main()
