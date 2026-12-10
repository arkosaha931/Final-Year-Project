import os
os.environ["KERAS_BACKEND"] = "torch"  # must be set before keras is imported

import argparse
import json
from pathlib import Path

import keras
import torch
import matplotlib.pyplot as plt
import seaborn as sns
from keras import layers, models
from sklearn.metrics import (
    RocCurveDisplay, accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)

from cnn_dataset import IMG_SIZE, load_splits

OUT_DIR = Path("reports")
MODEL_DIR = Path("models")


def build_model():
    model = models.Sequential([
        layers.Input(shape=(IMG_SIZE, IMG_SIZE, 1)),

        layers.Conv2D(32, 3, activation="relu", padding="same"),
        layers.BatchNormalization(momentum=0.9),
        layers.MaxPooling2D(),

        layers.Conv2D(64, 3, activation="relu", padding="same"),
        layers.BatchNormalization(momentum=0.9),
        layers.MaxPooling2D(),

        layers.Conv2D(128, 3, activation="relu", padding="same"),
        layers.BatchNormalization(momentum=0.9),
        layers.MaxPooling2D(),

        layers.Conv2D(128, 3, activation="relu", padding="same"),
        layers.BatchNormalization(momentum=0.9),
        layers.MaxPooling2D(),

        layers.Flatten(),  # keeps WHERE each pattern is, unlike global average pooling
        layers.Dense(128, activation="relu"),
        layers.Dropout(0.4),
        layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(
        optimizer=keras.optimizers.Adam(1e-3),
        loss="binary_crossentropy",
        metrics=["accuracy", keras.metrics.AUC(name="auc")],
    )
    return model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--limit", type=int, default=None, help="cap images per class, for a quick test")
    args = parser.parse_args()

    OUT_DIR.mkdir(exist_ok=True)
    MODEL_DIR.mkdir(exist_ok=True)

    print("Backend:", keras.backend.backend(), "| GPU:", torch.cuda.is_available())

    train_ds, val_ds, test_ds, (_, y_test) = load_splits(limit=args.limit)

    model = build_model()
    model.summary()

    callbacks = [
        keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=4, restore_best_weights=True),
        keras.callbacks.ModelCheckpoint(str(MODEL_DIR / "cnn_best.keras"), monitor="val_auc", mode="max", save_best_only=True),
    ]

    history = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs, callbacks=callbacks)

    plt.figure(figsize=(10, 4))
    plt.subplot(1, 2, 1)
    plt.plot(history.history["loss"], label="train")
    plt.plot(history.history["val_loss"], label="val")
    plt.title("Loss")
    plt.legend()
    plt.subplot(1, 2, 2)
    plt.plot(history.history["accuracy"], label="train")
    plt.plot(history.history["val_accuracy"], label="val")
    plt.title("Accuracy")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT_DIR / "cnn_training_curves.png")
    plt.close()

    y_proba = model.predict(test_ds).ravel()
    y_pred = (y_proba >= 0.5).astype(int)

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred),
        "recall": recall_score(y_test, y_pred),
        "f1": f1_score(y_test, y_pred),
        "roc_auc": roc_auc_score(y_test, y_proba),
    }
    print("Test metrics:", metrics)
    with open(OUT_DIR / "cnn_results.json", "w") as f:
        json.dump(metrics, f, indent=2)

    cm = confusion_matrix(y_test, y_pred)
    plt.figure(figsize=(4, 4))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["benign", "malicious"], yticklabels=["benign", "malicious"])
    plt.title("Confusion Matrix - CNN")
    plt.ylabel("True")
    plt.xlabel("Predicted")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "cnn_confusion_matrix.png")
    plt.close()

    RocCurveDisplay.from_predictions(y_test, y_proba, name="CNN")
    plt.title("ROC Curve - CNN")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "cnn_roc_curve.png")
    plt.close()

    model.save(MODEL_DIR / "cnn_final.keras")
    print("Saved model and reports.")


if __name__ == "__main__":
    main()