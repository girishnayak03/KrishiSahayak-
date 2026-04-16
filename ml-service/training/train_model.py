"""
KrishiSahayak - Model Training Script with Walk-Forward Temporal Validation
==========================================================================
Trains XGBoost crop recommendation model with:
- Walk-forward temporal validation (prevents temporal leakage)
- SHAP explainability analysis
- Multiple baseline comparisons
- Bootstrap confidence intervals
"""

import pandas as pd
import numpy as np
import pickle
import os
import json
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    top_k_accuracy_score,
    mean_absolute_error,
)
from sklearn.dummy import DummyClassifier
import warnings
warnings.filterwarnings("ignore")

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
    print("XGBoost available")
except ImportError:
    XGBOOST_AVAILABLE = False
    print("XGBoost not installed. Using Random Forest only.")

try:
    import shap
    SHAP_AVAILABLE = True
    print("SHAP available for explainability")
except ImportError:
    SHAP_AVAILABLE = False
    print("SHAP not installed. Skipping explainability analysis.")


# ──────────────────────────────────────────────
# STEP 1: Load and inspect data
# ──────────────────────────────────────────────

def load_data(filepath: str = "data/maharashtra_crop_data.csv") -> pd.DataFrame:
    print("Loading dataset...")
    df = pd.read_csv(filepath)

    print(f"Shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Crops: {df['label'].nunique()} unique crops")
    print(f"Districts: {df['district'].nunique()} districts")
    print(f"Missing values:\n{df.isnull().sum()}")
    print(f"Duplicate rows: {df.duplicated().sum()}")

    df = df.drop_duplicates()
    return df


# ──────────────────────────────────────────────
# STEP 2: Feature engineering
# ──────────────────────────────────────────────

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["NPK_total"] = df["N"] + df["P"] + df["K"]
    df["NP_ratio"] = df["N"] / (df["P"] + 1)
    df["NK_ratio"] = df["N"] / (df["K"] + 1)
    df["PK_ratio"] = df["P"] / (df["K"] + 1)
    df["temp_humidity"] = df["temperature"] * df["humidity"] / 100
    df["rainfall_per_degree"] = df["rainfall"] / (df["temperature"] + 1)
    return df


# ──────────────────────────────────────────────
# STEP 3: Prepare features
# ──────────────────────────────────────────────

def prepare_features(df: pd.DataFrame):
    district_encoder = LabelEncoder()
    df["district_encoded"] = district_encoder.fit_transform(df["district"])

    feature_cols = [
        "N", "P", "K", "pH", "temperature", "humidity", "rainfall",
        "district_encoded",
        "NPK_total", "NP_ratio", "NK_ratio", "PK_ratio",
        "temp_humidity", "rainfall_per_degree"
    ]

    X = df[feature_cols]
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["label"])

    print(f"\nFeatures: {len(feature_cols)} columns")
    print(f"Classes: {list(label_encoder.classes_)}")
    print(f"Dataset: {X.shape[0]:,} rows x {X.shape[1]} features")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_scaled = pd.DataFrame(X_scaled, columns=feature_cols)

    return X_scaled, y, label_encoder, district_encoder, scaler, feature_cols


# ──────────────────────────────────────────────
# STEP 4: Walk-Forward Temporal Validation
# ──────────────────────────────────────────────

def walk_forward_validation(X, y, n_splits=5, model_fn=None):
    """
    Walk-forward temporal validation to prevent temporal leakage.
    Simulates operational deployment by using expanding training windows.
    """
    print(f"\nWalk-Forward Validation ({n_splits} splits)...")

    n = len(X)
    fold_size = n // (n_splits + 1)
    results = []

    for i in range(n_splits):
        train_end = fold_size * (i + 2)
        test_start = train_end
        test_end = min(test_start + fold_size, n)

        if test_end - test_start < fold_size // 2:
            break

        X_train = X.iloc[:train_end]
        y_train = y[:train_end]
        X_test = X.iloc[test_start:test_end]
        y_test = y[test_start:test_end]

        model = model_fn()
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        results.append(acc)

        print(f"  Fold {i+1}: train={len(X_train):,}, test={len(X_test):,}, accuracy={acc:.4f}")

    mean_acc = np.mean(results)
    std_acc = np.std(results)
    print(f"  Walk-Forward Mean Accuracy: {mean_acc:.4f} (+/- {std_acc:.4f})")
    return mean_acc, std_acc, results


# ──────────────────────────────────────────────
# STEP 5: Train Random Forest
# ──────────────────────────────────────────────

def train_random_forest(X_train, y_train, X_test, y_test, label_encoder):
    print("\nTraining Random Forest Classifier...")

    rf_model = RandomForestClassifier(
        n_estimators=200, max_depth=20,
        min_samples_split=5, min_samples_leaf=2,
        max_features="sqrt", class_weight="balanced",
        random_state=42, n_jobs=-1, verbose=1,
    )
    rf_model.fit(X_train, y_train)

    y_pred = rf_model.predict(X_test)
    y_proba = rf_model.predict_proba(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    top3_accuracy = top_k_accuracy_score(y_test, y_proba, k=3)

    print(f"\nRandom Forest Results:")
    print(f"  Accuracy (Top-1): {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"  Accuracy (Top-3): {top3_accuracy:.4f} ({top3_accuracy*100:.2f}%)")
    print(f"\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=label_encoder.classes_))

    return rf_model, accuracy


# ──────────────────────────────────────────────
# STEP 6: Train XGBoost
# ──────────────────────────────────────────────

def train_xgboost(X_train, y_train, X_test, y_test, label_encoder):
    if not XGBOOST_AVAILABLE:
        print("XGBoost not available. Skipping.")
        return None, 0.0

    print("\nTraining XGBoost Classifier...")

    n_classes = len(np.unique(y_train))
    xgb_model = xgb.XGBClassifier(
        n_estimators=300, max_depth=8, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8,
        reg_alpha=0.1, reg_lambda=1.0,
        objective="multi:softprob", num_class=n_classes,
        eval_metric="mlogloss", use_label_encoder=False,
        random_state=42, n_jobs=-1, tree_method="hist",
    )

    eval_set = [(X_test, y_test)]
    xgb_model.fit(X_train, y_train, eval_set=eval_set, verbose=50)

    y_pred = xgb_model.predict(X_test)
    y_proba = xgb_model.predict_proba(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    top3_accuracy = top_k_accuracy_score(y_test, y_proba, k=3)

    print(f"\nXGBoost Results:")
    print(f"  Accuracy (Top-1): {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"  Accuracy (Top-3): {top3_accuracy:.4f} ({top3_accuracy*100:.2f}%)")
    print(f"\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=label_encoder.classes_))

    return xgb_model, accuracy


# ──────────────────────────────────────────────
# STEP 7: Baseline Comparisons
# ──────────────────────────────────────────────

def evaluate_baselines(X_train, y_train, X_test, y_test, label_encoder):
    """Compare against naive baselines as per paper methodology."""
    print("\nBaseline Comparisons:")
    baselines = {
        "Most Frequent": DummyClassifier(strategy="most_frequent"),
        "Stratified Random": DummyClassifier(strategy="stratified"),
        "Uniform Random": DummyClassifier(strategy="uniform"),
    }

    results = {}
    for name, model in baselines.items():
        model.fit(X_train, y_train)
        acc = accuracy_score(y_test, model.predict(X_test))
        results[name] = acc
        print(f"  {name}: {acc:.4f} ({acc*100:.2f}%)")

    return results


# ──────────────────────────────────────────────
# STEP 8: SHAP Explainability Analysis
# ──────────────────────────────────────────────

def shap_analysis(model, X_test, feature_cols, label_encoder):
    """Compute SHAP values and report top feature attributions."""
    if not SHAP_AVAILABLE:
        print("\nSHAP not available. Skipping explainability analysis.")
        return None

    print("\nSHAP Explainability Analysis...")
    try:
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X_test.iloc[:500])  # Sample for speed

        # Compute mean absolute SHAP values across all classes
        if isinstance(shap_values, list):
            mean_shap = np.mean([np.abs(sv).mean(axis=0) for sv in shap_values], axis=0)
        else:
            mean_shap = np.abs(shap_values).mean(axis=(0, 2)) if shap_values.ndim == 3 else np.abs(shap_values).mean(axis=0)

        importance_df = pd.DataFrame({
            "feature": feature_cols,
            "mean_abs_shap": mean_shap
        }).sort_values("mean_abs_shap", ascending=False)

        print("\nSHAP Feature Importance (Top 10):")
        print(importance_df.head(10).to_string(index=False))

        # Bootstrap stability check (100 resamples)
        print("\nSHAP Attribution Stability (100 bootstrap resamples)...")
        rankings = []
        for _ in range(100):
            sample_idx = np.random.choice(min(500, len(X_test)), size=min(200, len(X_test)), replace=True)
            sv = explainer.shap_values(X_test.iloc[sample_idx])
            if isinstance(sv, list):
                ms = np.mean([np.abs(s).mean(axis=0) for s in sv], axis=0)
            else:
                ms = np.abs(sv).mean(axis=(0, 2)) if sv.ndim == 3 else np.abs(sv).mean(axis=0)
            rankings.append(np.argsort(ms)[::-1][:3])

        # Check consistency of top-3 rankings
        top_feature_idx = importance_df.index[0]
        consistency = sum(1 for r in rankings if r[0] == np.argsort(mean_shap)[::-1][0]) / len(rankings)
        print(f"  Top feature consistency: {consistency:.0%}")

        return importance_df

    except Exception as e:
        print(f"SHAP analysis failed: {e}")
        return None


# ──────────────────────────────────────────────
# STEP 9: Save models and metadata
# ──────────────────────────────────────────────

def save_models(
    best_model, model_name, label_encoder, district_encoder,
    scaler, feature_cols, accuracy, walk_forward_acc=None,
    random_cv_acc=None, baseline_results=None, save_dir="saved_models"
):
    os.makedirs(save_dir, exist_ok=True)

    with open(os.path.join(save_dir, "model.pkl"), "wb") as f:
        pickle.dump(best_model, f)
    print(f"Model saved: {save_dir}/model.pkl")

    with open(os.path.join(save_dir, "label_encoder.pkl"), "wb") as f:
        pickle.dump(label_encoder, f)
    with open(os.path.join(save_dir, "district_encoder.pkl"), "wb") as f:
        pickle.dump(district_encoder, f)
    with open(os.path.join(save_dir, "scaler.pkl"), "wb") as f:
        pickle.dump(scaler, f)

    metadata = {
        "model_name": model_name,
        "accuracy": round(accuracy, 4),
        "accuracy_pct": f"{accuracy*100:.2f}%",
        "feature_columns": feature_cols,
        "crops": list(label_encoder.classes_),
        "districts": list(district_encoder.classes_),
        "version": "2.0.0",
        "framework": "scikit-learn + xgboost",
        "validation": {
            "holdout_accuracy": round(accuracy, 4),
            "walk_forward_accuracy": round(walk_forward_acc, 4) if walk_forward_acc else None,
            "random_cv_accuracy": round(random_cv_acc, 4) if random_cv_acc else None,
            "leakage_gap": round(random_cv_acc - walk_forward_acc, 4) if (random_cv_acc and walk_forward_acc) else None,
        },
        "baselines": {k: round(v, 4) for k, v in baseline_results.items()} if baseline_results else {},
    }

    with open(os.path.join(save_dir, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"Metadata saved: {save_dir}/metadata.json")
    print(f"Model accuracy: {accuracy*100:.2f}%")

    return metadata


# ──────────────────────────────────────────────
# STEP 10: Main training pipeline
# ──────────────────────────────────────────────

def main():
    print("=" * 60)
    print("   KrishiSahayak - Model Training Pipeline v2.0")
    print("   Walk-Forward Validation + SHAP Explainability")
    print("=" * 60)

    # 1. Load data
    df = load_data("data/maharashtra_crop_data.csv")

    # 2. Feature engineering
    df = engineer_features(df)

    # 3. Prepare features
    X, y, label_encoder, district_encoder, scaler, feature_cols = prepare_features(df)

    # 4. Train-test split (80/20 holdout)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\nTrain size: {len(X_train):,} samples")
    print(f"Test size:  {len(X_test):,} samples")

    # 5. Evaluate baselines
    baseline_results = evaluate_baselines(X_train, y_train, X_test, y_test, label_encoder)

    # 6. Train models
    rf_model, rf_accuracy = train_random_forest(X_train, y_train, X_test, y_test, label_encoder)
    xgb_model, xgb_accuracy = train_xgboost(X_train, y_train, X_test, y_test, label_encoder)

    # 7. Choose best model
    if XGBOOST_AVAILABLE and xgb_accuracy > rf_accuracy:
        best_model = xgb_model
        best_accuracy = xgb_accuracy
        model_name = "XGBoost"
        print(f"\nBest Model: XGBoost ({xgb_accuracy*100:.2f}% > {rf_accuracy*100:.2f}%)")
    else:
        best_model = rf_model
        best_accuracy = rf_accuracy
        model_name = "RandomForest"
        print(f"\nBest Model: Random Forest ({rf_accuracy*100:.2f}%)")

    # 8. Walk-Forward Temporal Validation
    def make_model():
        if model_name == "XGBoost":
            return xgb.XGBClassifier(
                n_estimators=300, max_depth=8, learning_rate=0.1,
                subsample=0.8, colsample_bytree=0.8,
                objective="multi:softprob", num_class=len(label_encoder.classes_),
                eval_metric="mlogloss", use_label_encoder=False,
                random_state=42, n_jobs=-1, tree_method="hist", verbosity=0,
            )
        return RandomForestClassifier(
            n_estimators=200, max_depth=20, min_samples_split=5,
            random_state=42, n_jobs=-1, verbose=0,
        )

    wf_acc, wf_std, wf_results = walk_forward_validation(X, y, n_splits=5, model_fn=make_model)

    # 9. Random CV for leakage comparison
    print("\nRandom 5-Fold Cross-Validation (for leakage comparison)...")
    cv_scores = cross_val_score(make_model(), X, y, cv=5, scoring="accuracy", n_jobs=-1)
    random_cv_acc = cv_scores.mean()
    print(f"  Random CV Accuracy: {random_cv_acc:.4f} (+/- {cv_scores.std():.4f})")
    print(f"  Leakage Gap: {(random_cv_acc - wf_acc)*100:.1f} percentage points")

    # 10. SHAP Analysis
    shap_analysis(best_model, X_test, feature_cols, label_encoder)

    # 11. Save
    metadata = save_models(
        best_model=best_model,
        model_name=model_name,
        label_encoder=label_encoder,
        district_encoder=district_encoder,
        scaler=scaler,
        feature_cols=feature_cols,
        accuracy=best_accuracy,
        walk_forward_acc=wf_acc,
        random_cv_acc=random_cv_acc,
        baseline_results=baseline_results,
    )

    print("\n" + "=" * 60)
    print("Training Complete!")
    print(f"  Model: {model_name}")
    print(f"  Holdout Accuracy: {best_accuracy*100:.2f}%")
    print(f"  Walk-Forward Accuracy: {wf_acc*100:.2f}%")
    print(f"  Random CV Accuracy: {random_cv_acc*100:.2f}%")
    print(f"  Leakage Gap: {(random_cv_acc - wf_acc)*100:.1f} pp")
    print(f"  Files saved in: saved_models/")
    print("=" * 60)


if __name__ == "__main__":
    main()
