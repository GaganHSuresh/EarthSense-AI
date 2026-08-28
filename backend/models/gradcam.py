import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import io, base64
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from torchvision import transforms


TRANSFORM = transforms.Compose([
    transforms.Resize((64, 64)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std =[0.229, 0.224, 0.225]
    )
])


class GradCAM:
    """
    Gradient-weighted Class Activation Mapping.
    Generates a heatmap showing which parts of the image
    the model focused on to make its prediction.
    """

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model        = model
        self.target_layer = target_layer
        self.gradients    = None
        self.activations  = None
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()

        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_backward_hook(backward_hook)

    def generate(self,
                 image_tensor: torch.Tensor,
                 class_idx: int = None) -> np.ndarray:
        self.model.eval()

        output = self.model(image_tensor)

        if class_idx is None:
            class_idx = output.argmax(dim=1).item()

        self.model.zero_grad()
        output[0, class_idx].backward()

        # Pool gradients across channels
        pooled_grads = self.gradients.mean(dim=[0, 2, 3])

        # Weight activations by pooled gradients
        activations = self.activations[0]
        for i in range(activations.shape[0]):
            activations[i] *= pooled_grads[i]

        heatmap = activations.mean(dim=0).numpy()
        heatmap = np.maximum(heatmap, 0)

        # Normalise
        if heatmap.max() != 0:
            heatmap /= heatmap.max()

        return heatmap


def generate_gradcam_overlay(
    image: Image.Image,
    model: nn.Module,
    predicted_class_idx: int
) -> str:
    """
    Generate Grad-CAM heatmap overlaid on the original image.
    Returns base64-encoded PNG string.
    """
    # Get the last conv layer (layer4 for ResNet-50)
    target_layer = model.layer4[-1].conv3

    grad_cam   = GradCAM(model, target_layer)
    tensor     = TRANSFORM(image).unsqueeze(0)
    tensor.requires_grad = True

    heatmap    = grad_cam.generate(tensor, predicted_class_idx)

    # Resize heatmap to original image size
    orig_size  = image.size  # (width, height)
    heatmap_pil = Image.fromarray(
        np.uint8(255 * heatmap)
    ).resize(orig_size, Image.BILINEAR)
    heatmap_arr = np.array(heatmap_pil) / 255.0

    # Apply colormap
    colormap    = cm.get_cmap("jet")
    heatmap_rgb = colormap(heatmap_arr)[:, :, :3]
    heatmap_rgb = np.uint8(heatmap_rgb * 255)

    # Overlay onto original
    orig_arr = np.array(image.convert("RGB"), dtype=np.float32)
    overlay  = (orig_arr * 0.5 + heatmap_rgb * 0.5).astype(np.uint8)
    result   = Image.fromarray(overlay)

    # Encode to base64
    buf = io.BytesIO()
    result.save(buf, format="PNG")
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")