import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

from ml_training.scripts.common import (
    ARTIFACT_DIR,
    DATA_DIR,
    PLANTVILLAGE_URL,
    REPORT_DIR,
    dataset_info,
    ensure_directories,
    update_manifest,
    write_json,
)

TASK = "DISEASE_DETECTION"


def locate_dataset(root):
    root = Path(root)
    train_dir = root / "train" if (root / "train").exists() else None
    if train_dir is None:
        matches = list(root.rglob("train"))
        train_dir = matches[0] if matches else None
    if train_dir is None:
        raise FileNotFoundError("PlantVillage train/validation/test directories were not found.")
    base = train_dir.parent
    for split in ("train", "validation", "test"):
        if not (base / split).exists():
            raise FileNotFoundError(f"Required split directory is missing: {base / split}")
    return base


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=DATA_DIR / "plantvillage" / "dataset")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--image-size", type=int, default=128)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    ensure_directories()
    try:
        import tensorflow as tf
    except ImportError:
        raise SystemExit(
            "TensorFlow is not installed. Install requirements.txt (or tensorflow) and run this script again. "
            "No disease model has been generated."
        )
    base_dir = locate_dataset(args.dataset_dir)
    train_ds = tf.keras.utils.image_dataset_from_directory(
        base_dir / "train",
        image_size=(args.image_size, args.image_size),
        batch_size=args.batch_size,
        label_mode="int",
        shuffle=True,
        seed=42,
    )
    validation_ds = tf.keras.utils.image_dataset_from_directory(
        base_dir / "validation",
        image_size=(args.image_size, args.image_size),
        batch_size=args.batch_size,
        label_mode="int",
        shuffle=False,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        base_dir / "test",
        image_size=(args.image_size, args.image_size),
        batch_size=args.batch_size,
        label_mode="int",
        shuffle=False,
    )
    class_names = train_ds.class_names
    if class_names != validation_ds.class_names or class_names != test_ds.class_names:
        raise RuntimeError("Class ordering differs between PlantVillage splits.")
    augmentation = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.08),
            tf.keras.layers.RandomZoom(0.1),
            tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1.0),
        ]
    )
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(args.image_size, args.image_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False
    inputs = tf.keras.Input(shape=(args.image_size, args.image_size, 3))
    x = augmentation(inputs)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.25)(x)
    outputs = tf.keras.layers.Dense(len(class_names), activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=2, restore_best_weights=True),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=1, min_lr=1e-5),
    ]
    history = model.fit(train_ds, validation_data=validation_ds, epochs=args.epochs, callbacks=callbacks)
    evaluation = model.evaluate(test_ds, return_dict=True)
    loss = evaluation["loss"]
    accuracy = evaluation["accuracy"]
    probabilities = model.predict(test_ds, verbose=0)
    predictions = np.argmax(probabilities, axis=1)
    labels = np.concatenate([label.numpy() for _, label in test_ds], axis=0)
    report = classification_report(labels, predictions, target_names=class_names, output_dict=True, zero_division=0)
    matrix = confusion_matrix(labels, predictions)
    model_path = ARTIFACT_DIR / "disease_detection" / "plantvillage_mobilenetv2.keras"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model.save(model_path)
    labels_path = ARTIFACT_DIR / "disease_detection" / "class_names.json"
    write_json(labels_path, class_names)
    metrics = {
        "task": TASK,
        "selected_model": "mobilenet_v2_transfer_learning",
        "test_accuracy": round(float(accuracy), 6),
        "test_loss": round(float(loss), 6),
        "classes": class_names,
        "image_size": args.image_size,
        "epochs_requested": args.epochs,
        "epochs_completed": len(history.history.get("accuracy", [])),
        "train_images": int(tf.data.experimental.cardinality(train_ds).numpy() * args.batch_size),
        "test_images": int(len(labels)),
        "classification_report": report,
        "dataset_split_notes": "Uses the dataset's existing train/validation/test folders; no images are shared across splits in this distribution.",
    }
    metrics_path = ARTIFACT_DIR / "disease_detection" / "metrics.json"
    write_json(metrics_path, metrics)
    report_dir = REPORT_DIR / "disease_detection"
    report_dir.mkdir(parents=True, exist_ok=True)
    fig, axis = plt.subplots(figsize=(14, 12))
    image = axis.imshow(matrix, cmap="Greens")
    axis.set_xticks(range(len(class_names)))
    axis.set_yticks(range(len(class_names)))
    axis.set_xticklabels(class_names, rotation=90, fontsize=7)
    axis.set_yticklabels(class_names, fontsize=7)
    axis.set_title("PlantVillage disease detection confusion matrix")
    axis.set_xlabel("Predicted")
    axis.set_ylabel("Actual")
    fig.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.savefig(report_dir / "confusion_matrix.png", dpi=150)
    plt.close()
    history_frame = pd.DataFrame(history.history)
    history_frame.to_csv(report_dir / "training_history.csv", index=False)
    if not history_frame.empty:
        fig, axis = plt.subplots(figsize=(8, 5))
        axis.plot(history_frame.index + 1, history_frame["accuracy"], marker="o", label="Train accuracy")
        axis.plot(history_frame.index + 1, history_frame["val_accuracy"], marker="o", label="Validation accuracy")
        axis.set_xlabel("Epoch")
        axis.set_ylabel("Accuracy")
        axis.set_title("Disease model training")
        axis.legend()
        plt.tight_layout()
        plt.savefig(report_dir / "training_accuracy.png", dpi=150)
        plt.close()
    update_manifest(
        TASK,
        {
            "name": "PlantVillage Disease Detection",
            "version": "1.0.0",
            "task": TASK,
            "algorithm": "MobileNetV2 transfer learning (TensorFlow/Keras)",
            "artifact_file": str(model_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics_file": str(metrics_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "labels_file": str(labels_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics": metrics,
            "features": ["leaf_image"],
            "classes": class_names,
            "metadata": {"image_size": args.image_size, "class_names": class_names},
            "dataset": dataset_info(
                "PlantVillage (15-class Kaggle mirror)",
                PLANTVILLAGE_URL,
                "Original PlantVillage: CC BY-SA 3.0. Kaggle mirror used here declares CC0; verify before redistribution.",
                metrics["train_images"] + metrics["test_images"],
                ["leaf_image"],
                "disease_class",
                "This is a benchmark model trained on lab-style leaf images. It is decision support, not a field-validated diagnosis.",
            ),
            "description": "MobileNetV2 image classifier for 15 pepper, potato, and tomato classes. Not field-validated.",
        },
    )
    print(json.dumps({"test_accuracy": metrics["test_accuracy"], "classes": len(class_names)}, indent=2))


if __name__ == "__main__":
    main()
