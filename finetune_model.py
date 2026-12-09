import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import numpy as np

# ==========================
# SETTINGS
# ==========================

IMG_SIZE = 224
BATCH_SIZE = 16
EPOCHS = 20

DATASET_DIR = "dataset/train"  # Update with your dataset path
MODEL_PATH = "dr_model.h5"


# ==========================
# CUSTOM FOCAL LOSS
# ==========================

def focal_loss(gamma=2., alpha=.25):

    def loss(y_true, y_pred):

        epsilon = 1e-7
        y_pred = tf.clip_by_value(y_pred, epsilon, 1. - epsilon)

        cross_entropy = -y_true * tf.math.log(y_pred)

        weight = alpha * tf.pow(1 - y_pred, gamma)

        loss = weight * cross_entropy

        return tf.reduce_sum(loss, axis=1)

    return loss


# ==========================
# LOAD MODEL
# ==========================

print("Loading existing model...")

model = tf.keras.models.load_model(MODEL_PATH, compile=False)

print("Model loaded successfully!")


# ==========================
# FREEZE MOST LAYERS
# ==========================

for layer in model.layers[:-20]:
    layer.trainable = False

for layer in model.layers[-20:]:
    layer.trainable = True


# ==========================
# DATA GENERATOR
# ==========================

datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    zoom_range=0.2,
    horizontal_flip=True,
    validation_split=0.2
)

train_data = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    subset="training"
)

val_data = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    subset="validation"
)


# ==========================
# CLASS WEIGHTS
# ==========================

class_weights = {
    0: 1.0,
    1: 1.2,
    2: 1.5,
    3: 3.0,
    4: 3.5
}


# ==========================
# COMPILE MODEL
# ==========================

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
    loss=focal_loss(),
    metrics=["accuracy"]
)


# ==========================
# CALLBACKS
# ==========================

early_stop = tf.keras.callbacks.EarlyStopping(
    monitor="val_loss",
    patience=5,
    restore_best_weights=True
)

checkpoint = tf.keras.callbacks.ModelCheckpoint(
    "best_dr_model.h5",
    monitor="val_accuracy",
    save_best_only=True
)


# ==========================
# TRAIN MODEL
# ==========================

history = model.fit(
    train_data,
    validation_data=val_data,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=[early_stop, checkpoint]
)


# ==========================
# SAVE FINAL MODEL
# ==========================

model.save("dr_model_finetuned.h5")

print("Training completed!")
print("Saved model: dr_model_finetuned.h5")