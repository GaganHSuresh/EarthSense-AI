import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import os

DISASTER_CLASSES = [
    "cyclone",
    "earthquake",
    "fire",
    "flood",
    "normal"
]

CLASS_COLORS = {
    "cyclone":    "#9B59B6",
    "earthquake": "#E67E22",
    "fire":       "#E74C3C",
    "flood":      "#2980B9",
    "normal":     "#27AE60"
}

CLASS_DESCRIPTIONS = {
    "cyclone":    "Cyclone or hurricane activity detected",
    "earthquake": "Earthquake structural damage detected",
    "fire":       "Wildfire or fire damage detected",
    "flood":      "Flooding or water inundation detected",
    "normal":     "No disaster detected"
}

TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


def build_model(num_classes: int = 5) -> nn.Module:
    model = models.efficientnet_b4(
        weights=models.EfficientNet_B4_Weights.IMAGENET1K_V1
    )
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(0.4),
        nn.Linear(in_features, num_classes)
    )
    return model


def load_model(weights_path: str = None) -> nn.Module:
    model = build_model()
    if weights_path and os.path.exists(weights_path):
        print(f"Loading disaster model weights from {weights_path}")
        state_dict = torch.load(
            weights_path,
            map_location=torch.device("cpu")
        )
        model.load_state_dict(state_dict)
        print("Disaster model weights loaded successfully")
    else:
        print("No disaster weights found — using ImageNet pretrained weights")
    model.eval()
    return model


def predict(image: Image.Image, model: nn.Module) -> dict:
    tensor = TRANSFORM(image).unsqueeze(0)

    with torch.no_grad():
        outputs       = model(tensor)
        probabilities = torch.softmax(outputs, dim=1)[0]

    scores = {
        DISASTER_CLASSES[i]: round(float(probabilities[i]) * 100, 2)
        for i in range(len(DISASTER_CLASSES))
    }

    predicted_class = max(scores, key=scores.get)
    confidence      = scores[predicted_class]
    is_disaster     = predicted_class != "normal" and confidence >= 60.0

    return {
        "predicted_class": predicted_class,
        "confidence":      confidence,
        "color":           CLASS_COLORS[predicted_class],
        "description":     CLASS_DESCRIPTIONS[predicted_class],
        "is_disaster":     is_disaster,
        "all_scores":      scores,
        "low_confidence":  confidence < 60.0,
        "alert_required":  is_disaster and confidence >= 75.0
    }