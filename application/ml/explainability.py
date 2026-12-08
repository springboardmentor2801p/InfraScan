"""Grad-CAM explanations for the existing MobileNetV2 classifier."""

from pathlib import Path
from typing import Any, Dict, Optional, Union

import numpy as np
import torch
from PIL import Image

from classification import CLASS_NAMES, get_transforms, load_classifier


class ExplainabilityUnavailable(RuntimeError):
    """Raised when an explanation cannot be generated safely."""


def _jet_colormap(values: np.ndarray) -> np.ndarray:
    """Small dependency-free JET-like color map returning uint8 RGB."""
    x = np.clip(values.astype(np.float32), 0.0, 1.0)
    red = np.clip(1.5 - np.abs(4.0 * x - 3.0), 0.0, 1.0)
    green = np.clip(1.5 - np.abs(4.0 * x - 2.0), 0.0, 1.0)
    blue = np.clip(1.5 - np.abs(4.0 * x - 1.0), 0.0, 1.0)
    return np.round(np.stack([red, green, blue], axis=-1) * 255).astype(np.uint8)


def generate_gradcam(
    image_input: Union[str, Path, Image.Image],
    target_class: Optional[int] = None,
    model: Optional[torch.nn.Module] = None,
) -> Dict[str, Any]:
    """Return predicted class, confidence, heatmap and overlay at source size."""
    if isinstance(image_input, (str, Path)):
        with Image.open(image_input) as source:
            original = source.convert("RGB")
    elif isinstance(image_input, Image.Image):
        original = image_input.convert("RGB")
    else:
        raise ValueError("Grad-CAM input must be an image path or PIL image.")

    classifier = model or load_classifier()
    if classifier is None:
        raise ExplainabilityUnavailable("The MobileNetV2 checkpoint is unavailable.")
    if not hasattr(classifier, "features") or len(classifier.features) == 0:
        raise ExplainabilityUnavailable("The classifier has no supported convolutional target layer.")

    target_layer = classifier.features[-1]
    captured: Dict[str, torch.Tensor] = {}

    def capture_activation(_module, _inputs, output):
        captured["activation"] = output
        if output.requires_grad:
            output.register_hook(lambda grad: captured.__setitem__("gradient", grad))

    handle = target_layer.register_forward_hook(capture_activation)
    was_training = classifier.training
    classifier.eval()
    classifier.zero_grad(set_to_none=True)
    try:
        _, eval_transform = get_transforms()
        try:
            device = next(classifier.parameters()).device
        except StopIteration:
            device = torch.device("cpu")
        input_tensor = eval_transform(original).unsqueeze(0).to(device)
        with torch.enable_grad():
            logits = classifier(input_tensor)
            probabilities = torch.softmax(logits.detach(), dim=1)[0]
            predicted_id = int(torch.argmax(probabilities).item())
            selected_id = predicted_id if target_class is None else int(target_class)
            if selected_id not in (0, 1):
                raise ValueError("Grad-CAM target_class must be 0 or 1.")
            logits[0, selected_id].backward()

        activation = captured.get("activation")
        gradient = captured.get("gradient")
        if activation is None or gradient is None:
            raise ExplainabilityUnavailable("Grad-CAM activations or gradients were not captured.")
        weights = gradient.mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((weights * activation).sum(dim=1, keepdim=True))[0, 0]
        cam = cam.detach().cpu().numpy().astype(np.float32)
        minimum, maximum = float(cam.min()), float(cam.max())
        cam = (cam - minimum) / (maximum - minimum) if maximum > minimum else np.zeros_like(cam)

        heatmap_gray = Image.fromarray(np.uint8(np.clip(cam, 0, 1) * 255)).resize(
            original.size, Image.Resampling.BILINEAR
        )
        heatmap = Image.fromarray(_jet_colormap(np.asarray(heatmap_gray, dtype=np.float32) / 255.0), mode="RGB")
        overlay = Image.blend(original, heatmap, alpha=0.42)
        return {
            "predicted_class": CLASS_NAMES[predicted_id],
            "predicted_class_id": predicted_id,
            "target_class": CLASS_NAMES[selected_id],
            "target_class_id": selected_id,
            "confidence": float(probabilities[predicted_id].item()),
            "width": original.width,
            "height": original.height,
            "target_layer": "features[-1]",
            "heatmap": heatmap,
            "overlay": overlay,
        }
    finally:
        handle.remove()
        classifier.zero_grad(set_to_none=True)
        classifier.train(was_training)


def _generate_cam(image_input, target_class, model, *, gradcam_plus_plus: bool):
    """Generate a CAM with actual feature gradients at the source image size."""
    if isinstance(image_input, (str, Path)):
        with Image.open(image_input) as source:
            original = source.convert("RGB")
    elif isinstance(image_input, Image.Image):
        original = image_input.convert("RGB")
    else:
        raise ValueError("CAM input must be an image path or PIL image.")
    classifier = model or load_classifier()
    if classifier is None or not hasattr(classifier, "features") or len(classifier.features) == 0:
        raise ExplainabilityUnavailable("The classifier or its convolutional target layer is unavailable.")
    target_layer = classifier.features[-1]
    captured: Dict[str, torch.Tensor] = {}

    def capture(_module, _inputs, output):
        captured["activation"] = output
        if output.requires_grad:
            output.register_hook(lambda grad: captured.__setitem__("gradient", grad))

    handle = target_layer.register_forward_hook(capture)
    was_training = classifier.training
    classifier.eval(); classifier.zero_grad(set_to_none=True)
    try:
        _, eval_transform = get_transforms()
        try:
            device = next(classifier.parameters()).device
        except StopIteration:
            device = torch.device("cpu")
        tensor = eval_transform(original).unsqueeze(0).to(device)
        with torch.enable_grad():
            logits = classifier(tensor)
            probs = torch.softmax(logits.detach(), dim=1)[0]
            predicted = int(probs.argmax().item())
            selected = predicted if target_class is None else int(target_class)
            if selected < 0 or selected >= logits.shape[1]:
                raise ValueError("target_class is outside the classifier output range")
            score = logits[0, selected]
            if gradcam_plus_plus:
                activation = captured.get("activation")
                if activation is None:
                    raise ExplainabilityUnavailable("CAM activation was not captured.")
                # Grad-CAM++ uses powers of first-order gradients as a stable
                # approximation; backpropagating through ReLU higher-order
                # derivatives would collapse to zero for this classifier.
                gradient = torch.autograd.grad(score, activation, retain_graph=True)[0]
                grad2, grad3 = gradient.square(), gradient.pow(3)
                spatial_sum = (activation * grad3).sum(dim=(2, 3), keepdim=True)
                alpha = grad2 / (2.0 * grad2 + spatial_sum + 1e-8)
                weights = (alpha * torch.relu(gradient)).sum(dim=(2, 3), keepdim=True)
                activation_cam = torch.relu((weights * activation).sum(dim=1))[0]
            else:
                score.backward()
                activation, gradient = captured.get("activation"), captured.get("gradient")
                if activation is None or gradient is None:
                    raise ExplainabilityUnavailable("CAM activations or gradients were not captured.")
                weights = gradient.mean(dim=(2, 3), keepdim=True)
                activation_cam = torch.relu((weights * activation).sum(dim=1))[0]
        cam = activation_cam.detach().cpu().numpy().astype(np.float32)
        low, high = float(cam.min()), float(cam.max())
        cam = (cam - low) / (high - low) if high > low else np.zeros_like(cam)
        gray = Image.fromarray(np.uint8(cam * 255)).resize(original.size, Image.Resampling.BILINEAR)
        heatmap = Image.fromarray(_jet_colormap(np.asarray(gray, dtype=np.float32) / 255.0), mode="RGB")
        return {"predicted_class": CLASS_NAMES[predicted], "predicted_class_id": predicted,
                "target_class": CLASS_NAMES[selected], "target_class_id": selected,
                "confidence": float(probs[predicted].item()), "width": original.width,
                "height": original.height, "target_layer": "features[-1]",
                "heatmap": heatmap, "overlay": Image.blend(original, heatmap, alpha=0.42)}
    finally:
        handle.remove(); classifier.zero_grad(set_to_none=True); classifier.train(was_training)


def generate_gradcam_pp(image_input, target_class: Optional[int] = None, model=None) -> Dict[str, Any]:
    """Grad-CAM++ for the existing MobileNetV2 convolutional classifier."""
    return _generate_cam(image_input, target_class, model, gradcam_plus_plus=True)


def generate_saliency(image_input, target_class: Optional[int] = None, model=None) -> Dict[str, Any]:
    """Input-gradient saliency for the existing classifier; no model inference is faked."""
    if isinstance(image_input, (str, Path)):
        with Image.open(image_input) as source:
            original = source.convert("RGB")
    elif isinstance(image_input, Image.Image):
        original = image_input.convert("RGB")
    else:
        raise ValueError("Saliency input must be an image path or PIL image.")
    classifier = model or load_classifier()
    if classifier is None:
        raise ExplainabilityUnavailable("The classifier checkpoint is unavailable.")
    was_training = classifier.training
    classifier.eval(); classifier.zero_grad(set_to_none=True)
    try:
        _, eval_transform = get_transforms()
        try:
            device = next(classifier.parameters()).device
        except StopIteration:
            device = torch.device("cpu")
        tensor = eval_transform(original).unsqueeze(0).to(device).requires_grad_(True)
        with torch.enable_grad():
            logits = classifier(tensor)
            probs = torch.softmax(logits.detach(), dim=1)[0]
            predicted = int(probs.argmax().item())
            selected = predicted if target_class is None else int(target_class)
            if selected < 0 or selected >= logits.shape[1]:
                raise ValueError("target_class is outside the classifier output range")
            gradient = torch.autograd.grad(logits[0, selected], tensor)[0]
        saliency = gradient.detach().abs().amax(dim=1)[0].cpu().numpy()
        low, high = float(saliency.min()), float(saliency.max())
        saliency = (saliency - low) / (high - low) if high > low else np.zeros_like(saliency)
        gray = Image.fromarray(np.uint8(saliency * 255)).resize(original.size, Image.Resampling.BILINEAR)
        heatmap = Image.fromarray(_jet_colormap(np.asarray(gray, dtype=np.float32) / 255.0), mode="RGB")
        return {"predicted_class": CLASS_NAMES[predicted], "predicted_class_id": predicted,
                "target_class": CLASS_NAMES[selected], "target_class_id": selected,
                "confidence": float(probs[predicted].item()), "width": original.width,
                "height": original.height, "method": "absolute input gradient, max RGB channel",
                "heatmap": heatmap, "overlay": Image.blend(original, heatmap, alpha=0.42)}
    finally:
        classifier.zero_grad(set_to_none=True); classifier.train(was_training)
