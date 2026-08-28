import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import numpy as np


TRANSFORM = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std =[0.229, 0.224, 0.225]
    )
])


class SiameseCNN(nn.Module):
    """
    Siamese CNN for change detection.
    Two identical ResNet-18 branches share weights.
    The absolute difference of their feature vectors
    is passed through a classifier head.
    """
    def __init__(self):
        super(SiameseCNN, self).__init__()

        # Shared backbone — ResNet-18 without final FC layer
        backbone = models.resnet18(
            weights=models.ResNet18_Weights.IMAGENET1K_V1
        )
        self.feature_extractor = nn.Sequential(
            *list(backbone.children())[:-1]   # remove avgpool+fc → shape [B,512,1,1]
        )

        # Classifier head
        self.classifier = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 2)   # 0 = no change, 1 = change detected
        )

    def forward_one(self, x: torch.Tensor) -> torch.Tensor:
        features = self.feature_extractor(x)
        return features.view(features.size(0), -1)   # flatten → [B, 512]

    def forward(self,
                img1: torch.Tensor,
                img2: torch.Tensor) -> torch.Tensor:
        feat1  = self.forward_one(img1)
        feat2  = self.forward_one(img2)
        diff   = torch.abs(feat1 - feat2)
        output = self.classifier(diff)
        return output


def load_model(weights_path: str = None) -> SiameseCNN:
    model = SiameseCNN()
    if weights_path:
        import os
        if os.path.exists(weights_path):
            print(f"Loading change detection weights from {weights_path}")
            state_dict = torch.load(
                weights_path,
                map_location=torch.device("cpu")
            )
            model.load_state_dict(state_dict)
            print("Change detection weights loaded")
        else:
            print("No change detection weights — using pretrained backbone")
    model.eval()
    return model


def predict(image1: Image.Image,
            image2: Image.Image,
            model: SiameseCNN) -> dict:
    """
    Compare two satellite images of the same location at different times.
    Returns whether significant change was detected.
    """
    t1 = TRANSFORM(image1).unsqueeze(0)
    t2 = TRANSFORM(image2).unsqueeze(0)

    with torch.no_grad():
        output  = model(t1, t2)
        probs   = torch.softmax(output, dim=1)[0]
        pred    = int(torch.argmax(probs).item())

    no_change_conf = round(float(probs[0]) * 100, 2)
    change_conf    = round(float(probs[1]) * 100, 2)

    # Pixel-level difference map for visualisation
    arr1 = np.array(image1.resize((256, 256)),
                    dtype=np.float32) / 255.0
    arr2 = np.array(image2.resize((256, 256)),
                    dtype=np.float32) / 255.0
    diff_map    = np.abs(arr1 - arr2).mean(axis=2)
    change_area = float(np.sum(diff_map > 0.15) / diff_map.size * 100)

    change_detected = pred == 1 or change_area > 20.0

    # Severity
    if change_area >= 50:
        severity       = "Critical"
        severity_color = "#E74C3C"
    elif change_area >= 30:
        severity       = "High"
        severity_color = "#E67E22"
    elif change_area >= 15:
        severity       = "Moderate"
        severity_color = "#F4D03F"
    elif change_area >= 5:
        severity       = "Low"
        severity_color = "#82E0AA"
    else:
        severity       = "Minimal"
        severity_color = "#27AE60"

    return {
        "change_detected":      change_detected,
        "change_confidence":    change_conf,
        "no_change_confidence": no_change_conf,
        "change_area_percent":  round(change_area, 2),
        "severity":             severity,
        "severity_color":       severity_color,
        "interpretation":       _interpret_change(change_area, change_detected)
    }


def _interpret_change(change_area: float,
                      detected: bool) -> str:
    if not detected:
        return ("No significant land cover change detected "
                "between the two images.")
    if change_area >= 50:
        return ("Critical change detected — more than half the area "
                "has significantly changed. Possible large-scale "
                "disaster, deforestation, or urban expansion.")
    elif change_area >= 30:
        return ("High change detected — substantial land cover "
                "modification found. Immediate review recommended.")
    elif change_area >= 15:
        return ("Moderate change detected — notable differences "
                "in land cover. Could indicate gradual deforestation "
                "or seasonal flooding.")
    else:
        return ("Low-level change detected — minor differences found. "
                "May indicate small construction, seasonal crop changes, "
                "or vegetation stress.")