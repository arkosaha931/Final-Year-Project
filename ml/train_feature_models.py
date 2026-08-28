import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    RocCurveDisplay, accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

NON_FEATURE_COLS = ["filepath", "label", "decode_method"]


def load_data(path):
    df = pd.read_csv(path)
    feature_cols = [c for c in df.columns if c not in NON_FEATURE_COLS]
    X = df[feature_cols].fillna(0).values
    y = df["label"].values
    return X, y, feature_cols


def build_models():
    return {
        "logistic_regression": LogisticRegression(max_iter=1000, n_jobs=-1),
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=None, n_jobs=-1, random_state=42
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(random_state=42),
        "linear_svm": CalibratedClassifierCV(LinearSVC(max_iter=5000), cv=3),
    }


def evaluate(model, X, y):
    preds = model.predict(X)
    proba = model.predict_proba(X)[:, 1]
    return {
        "accuracy": accuracy_score(y, preds),
        "precision": precision_score(y, preds),
        "recall": recall_score(y, preds),
        "f1": f1_score(y, preds),
        "roc_auc": roc_auc_score(y, proba),
    }, preds, proba


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", default="data/features.csv")
    parser.add_argument("--out-dir", default="reports")
    parser.add_argument("--models-dir", default="models")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    models_dir = Path(args.models_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    X, y, feature_cols = load_data(args.features)

    X_trainval, X_test, y_trainval, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_trainval, y_trainval, test_size=0.2, stratify=y_trainval, random_state=42
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_val_s = scaler.transform(X_val)
    X_test_s = scaler.transform(X_test)

    results = {}
    trained_models = {}
    roc_fig, roc_ax = plt.subplots(figsize=(6, 6))

    for name, model in build_models().items():
        print(f"Training {name}...")
        model.fit(X_train_s, y_train)
        trained_models[name] = model

        val_metrics, _, _ = evaluate(model, X_val_s, y_val)
        test_metrics, test_preds, test_proba = evaluate(model, X_test_s, y_test)
        results[name] = {"val": val_metrics, "test": test_metrics}

        print(f"  val:  {val_metrics}")
        print(f"  test: {test_metrics}")

        cm = confusion_matrix(y_test, test_preds)
        plt.figure(figsize=(4, 4))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                    xticklabels=["benign", "malicious"],
                    yticklabels=["benign", "malicious"])
        plt.title(f"Confusion Matrix — {name}")
        plt.ylabel("True")
        plt.xlabel("Predicted")
        plt.tight_layout()
        plt.savefig(out_dir / f"confusion_matrix_{name}.png")
        plt.close()

        RocCurveDisplay.from_predictions(y_test, test_proba, name=name, ax=roc_ax)

    roc_ax.set_title("ROC Curves — Feature-Based Models")
    roc_fig.tight_layout()
    roc_fig.savefig(out_dir / "roc_curves.png")
    plt.close(roc_fig)

    # Feature importance from Random Forest
    rf = trained_models["random_forest"]
    importances = pd.Series(rf.feature_importances_, index=feature_cols).sort_values(ascending=False)
    plt.figure(figsize=(8, 8))
    importances.head(20).plot(kind="barh")
    plt.gca().invert_yaxis()
    plt.title("Top 20 Feature Importances — Random Forest")
    plt.tight_layout()
    plt.savefig(out_dir / "feature_importance_rf.png")
    plt.close()
    importances.to_csv(out_dir / "feature_importance_rf.csv", header=["importance"])

    # Pick best model by test F1
    best_name = max(results, key=lambda n: results[n]["test"]["f1"])
    print(f"\nBest model: {best_name}")

    joblib.dump(trained_models[best_name], models_dir / "best_feature_model.joblib")
    joblib.dump(scaler, models_dir / "feature_scaler.joblib")
    joblib.dump(feature_cols, models_dir / "feature_columns.joblib")

    with open(out_dir / "feature_based_results.json", "w") as f:
        json.dump({"results": results, "best_model": best_name}, f, indent=2)

    pd.DataFrame({name: r["test"] for name, r in results.items()}).T.to_csv(
        out_dir / "feature_based_results.csv"
    )
    print(f"\nSaved results to {out_dir}, best model to {models_dir}")


if __name__ == "__main__":
    main()