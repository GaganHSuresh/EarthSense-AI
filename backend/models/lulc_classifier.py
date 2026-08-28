import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import numpy as np
import os

# The 10 EuroSAT land cover classes
LULC_CLASSES = [
    "AnnualCrop",
    "Forest", 
    "HerbaceousVegetation",
    "Highway",
    "Industrial",
    "Pasture",
    "PermanentCrop",
    "Residential",
    "River",
    "SeaLake"
]

# Colours for the map overlay (hex)
CLASS_COLORS = {
    "AnnualCrop":           "#F5C518",
    "Forest":               "#228B22",
    "HerbaceousVegetation": "#90EE90",
    "Highway":              "#808080",
    "Industrial":           "#FF4500",
    "Pasture":              "#98FB98",
    "PermanentCrop":        "#DAA520",
    "Residential":          "#FF6347",
    "River":                "#1E90FF",
    "SeaLake":              "#00BFFF"
}

# Image preprocessing — must match what ResNet-50 expects
TRANSFORM = transforms.Compose([
    transforms.Resize((64, 64)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


def build_model(num_classes: int = 10) -> nn.Module:
    """
    Load ResNet-50 with pretrained ImageNet weights.
    Replace the final layer with 10 outputs for EuroSAT classes.
    """
    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
    
    # Replace final fully connected layer
    in_features = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, num_classes)
    )
    return model


def load_model(weights_path: str = None) -> nn.Module:
    """
    Load model. If weights exist, load them.
    Otherwise return the base model (for training).
    """
    model = build_model()
    
    if weights_path and os.path.exists(weights_path):
        print(f"Loading weights from {weights_path}")
        state_dict = torch.load(weights_path, map_location=torch.device("cpu"))
        model.load_state_dict(state_dict)
        print("Weights loaded successfully")
    else:
        print("No weights found — model using ImageNet pretrained weights only")
    
    model.eval()
    return model


def predict(image: Image.Image, model: nn.Module) -> dict:
    """
    Given a PIL image, return the predicted class and confidence scores.
    """
    # Preprocess
    tensor = TRANSFORM(image).unsqueeze(0)  # shape: [1, 3, 64, 64]
    
    with torch.no_grad():
        outputs = model(tensor)
        probabilities = torch.softmax(outputs, dim=1)[0]
    
    # Build result
    scores = {
        LULC_CLASSES[i]: round(float(probabilities[i]) * 100, 2)
        for i in range(len(LULC_CLASSES))
    }
    
    predicted_class = max(scores, key=scores.get)
    confidence = scores[predicted_class]
    
    return {
        "predicted_class": predicted_class,
        "confidence": confidence,
        "color": CLASS_COLORS[predicted_class],
        "all_scores": scores,
        "low_confidence": confidence < 60.0
    }