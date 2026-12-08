
from pathlib import Path

import numpy as np
from PIL import Image

import torch
import torch.nn.functional as F
from captum.attr import IntegratedGradients, Saliency

from model_training import crack_type_classifier


DEVICE = crack_type_classifier.DEVICE


def create_segmentation_overlay(image_path, mask_path, output_dir):
    """
    Creates a red-highlighted crack overlay using the U-Net mask.
    """

    image_path = Path(image_path)
    mask_path = Path(mask_path)
    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    original = Image.open(image_path).convert("RGB")
    mask = Image.open(mask_path).convert("L")

    if mask.size != original.size:
        mask = mask.resize(
            original.size,
            Image.Resampling.NEAREST
        )

    image_array = np.asarray(original, dtype=np.float32)
    mask_array = np.asarray(mask) > 0

    overlay = image_array.copy()

    red = np.zeros_like(overlay)
    red[:, :, 0] = 255

    alpha = 0.45

    overlay[mask_array] = (
        (1 - alpha) * image_array[mask_array]
        + alpha * red[mask_array]
    )

    overlay = np.clip(overlay, 0, 255).astype(np.uint8)

    output_name = f"{image_path.stem}_crack_overlay.png"
    output_path = output_dir / output_name

    Image.fromarray(overlay).save(output_path)

    return output_name


def create_gradcam(image_path, detection, detection_index, output_dir):
    """
    Generates Grad-CAM for one YOLO detection using ResNet18.
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    model = crack_type_classifier.load_classifier()

    input_tensor = crack_type_classifier.prepare_damage_crop(
        Image.open(image_path).convert("RGB"),
        detection["bbox"]
    ).to(DEVICE)

    activations = []
    gradients = []

    target_layer = model.layer4[-1]

    def forward_hook(module, inputs, output):
        activations.append(output)
        output.register_hook(
            lambda gradient: gradients.append(gradient)
        )

    hook = target_layer.register_forward_hook(forward_hook)

    try:
        model.zero_grad()

        logits = model(input_tensor)

        predicted_id = int(
            torch.argmax(logits, dim=1).item()
        )

        logits[0, predicted_id].backward()

        if not activations or not gradients:
            raise RuntimeError("Grad-CAM activations or gradients unavailable.")

        activation = activations[0].detach()
        gradient = gradients[0].detach()

        weights = gradient.mean(
            dim=(2, 3),
            keepdim=True
        )

        cam = torch.sum(
            weights * activation,
            dim=1,
            keepdim=True
        )

        cam = F.relu(cam)

        cam = F.interpolate(
            cam,
            size=(128, 128),
            mode="bilinear",
            align_corners=False
        )

        cam = cam[0, 0].cpu().numpy()

        cam_min = float(cam.min())
        cam_max = float(cam.max())

        if cam_max > cam_min:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        # Convert normalized Grad-CAM into a colored heatmap.
        red = np.clip(1.5 - np.abs(4 * cam - 3), 0, 1)
        green = np.clip(1.5 - np.abs(4 * cam - 2), 0, 1)
        blue = np.clip(1.5 - np.abs(4 * cam - 1), 0, 1)

        heatmap = np.stack(
            [red, green, blue],
            axis=2
        )

        heatmap = (heatmap * 255).astype(np.uint8)

        # Reconstruct the classifier input crop for visualization.
        crop = input_tensor[0].detach().cpu()

        mean = crack_type_classifier.MEAN
        std = crack_type_classifier.STD

        crop = crop * std + mean
        crop = crop.clamp(0, 1)

        crop_array = (
            crop.permute(1, 2, 0).numpy() * 255
        ).astype(np.uint8)

        # Blend the heatmap with the classifier crop.
        blended = (
            0.55 * crop_array.astype(np.float32)
            + 0.45 * heatmap.astype(np.float32)
        )

        blended = np.clip(
            blended, 0, 255
        ).astype(np.uint8)

        output_name = (
            f"{Path(image_path).stem}_gradcam_{detection_index}.png"
        )

        output_path = output_dir / output_name

        Image.fromarray(blended).save(output_path)

        class_names = crack_type_classifier._loaded_class_names

        return {
            "detection_index": detection_index,
            "status": "Success",
            "predicted_class": class_names[predicted_id],
            "image": output_name,
            "error": None
        }

    finally:
        hook.remove()


def create_captum_explanations(
    image_path,
    detection,
    detection_index,
    output_dir
):
    """
    Generates Integrated Gradients and Saliency explanations
    using Captum and the existing trained ResNet18 classifier.
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    model = crack_type_classifier.load_classifier()

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    input_tensor = crack_type_classifier.prepare_damage_crop(
        image,
        detection["bbox"]
    ).to(DEVICE)

    # Get the predicted class without disabling gradients
    with torch.no_grad():
        logits = model(input_tensor)
        predicted_id = int(torch.argmax(logits, dim=1).item())

    class_names = crack_type_classifier._loaded_class_names
    predicted_class = class_names[predicted_id]

    # Baseline represents a black image in normalized input space.
    mean = crack_type_classifier.MEAN.to(DEVICE)
    std = crack_type_classifier.STD.to(DEVICE)

    baseline = (torch.zeros_like(input_tensor) - mean) / std

    results = {}

    def save_attribution(attribution, method_name):
        # Combine channel contributions into one heatmap.
        importance = attribution.abs().sum(dim=1)[0]
        importance = importance.detach().cpu().numpy()

        minimum = float(importance.min())
        maximum = float(importance.max())

        if maximum > minimum:
            importance = (
                importance - minimum
            ) / (maximum - minimum)
        else:
            importance = np.zeros_like(importance)

        # Create a colored heatmap.
        red = np.clip(
            1.5 - np.abs(4 * importance - 3), 0, 1
        )
        green = np.clip(
            1.5 - np.abs(4 * importance - 2), 0, 1
        )
        blue = np.clip(
            1.5 - np.abs(4 * importance - 1), 0, 1
        )

        heatmap = np.stack(
            [red, green, blue], axis=2
        )

        heatmap = (heatmap * 255).astype(np.uint8)

        # Reconstruct original normalized crop.
        crop = input_tensor[0].detach().cpu()

        crop = (
            crop * crack_type_classifier.STD
            + crack_type_classifier.MEAN
        ).clamp(0, 1)

        crop_array = (
            crop.permute(1, 2, 0).numpy() * 255
        ).astype(np.uint8)

        blended = (
            0.55 * crop_array.astype(np.float32)
            + 0.45 * heatmap.astype(np.float32)
        )

        blended = np.clip(
            blended, 0, 255
        ).astype(np.uint8)

        output_name = (
            f"{Path(image_path).stem}_"
            f"{method_name}_{detection_index}.png"
        )

        Image.fromarray(blended).save(
            output_dir / output_name
        )

        return output_name

    # 1. Integrated Gradients
    try:
        integrated_gradients = IntegratedGradients(model)

        ig_attribution = integrated_gradients.attribute(
            input_tensor,
            baselines=baseline,
            target=predicted_id,
            n_steps=32
        )

        ig_image = save_attribution(
            ig_attribution,
            "integrated_gradients"
        )

        results["integrated_gradients"] = {
            "status": "Success",
            "image": ig_image,
            "error": None
        }

    except Exception as error:
        results["integrated_gradients"] = {
            "status": "Failed",
            "image": None,
            "error": str(error)
        }

    # 2. Saliency
    try:
        saliency = Saliency(model)

        saliency_attribution = saliency.attribute(
            input_tensor,
            target=predicted_id,
            abs=True
        )

        saliency_image = save_attribution(
            saliency_attribution,
            "saliency"
        )

        results["saliency"] = {
            "status": "Success",
            "image": saliency_image,
            "error": None
        }

    except Exception as error:
        results["saliency"] = {
            "status": "Failed",
            "image": None,
            "error": str(error)
        }

    return {
        "detection_index": detection_index,
        "predicted_class": predicted_class,
        "methods": results
    }

def generate_explainability(
    image_path,
    segmentation_result,
    detection_result,
    output_dir
):
    """
    Generates U-Net overlay and ResNet18 Grad-CAM visualizations.
    """

    result = {
        "status": "Success",
        "overlay_image": None,
        "gradcam_results": [],
        "captum_results": [],
        "error": None
    }

    output_dir = Path(output_dir)

    # U-Net segmentation overlay.
    if (
        segmentation_result.get("status") == "Success"
        and segmentation_result.get("mask_image")
    ):
        try:
            mask_path = (
                output_dir / segmentation_result["mask_image"]
            )

            result["overlay_image"] = create_segmentation_overlay(
                image_path,
                mask_path,
                output_dir
            )

        except Exception as error:
            result["overlay_error"] = str(error)

    
    # ResNet18 Grad-CAM and Captum for every YOLO detection.
    detections = detection_result.get("detections", [])

    if detections:
        for index, detection in enumerate(detections, start=1):
            try:
                gradcam_result = create_gradcam(
                    image_path,
                    detection,
                    index,
                    output_dir
                )

                result["gradcam_results"].append(gradcam_result)

            except Exception as error:
                result["gradcam_results"].append({
                    "detection_index": index,
                    "status": "Failed",
                    "predicted_class": None,
                    "image": None,
                    "error": str(error)
                })

            # Captum explanations
            try:
                captum_result = create_captum_explanations(
                    image_path,
                    detection,
                    index,
                    output_dir
                )

                result["captum_results"].append(
                    captum_result
                )

            except Exception as error:
                result["captum_results"].append({
                    "detection_index": index,
                    "status": "Failed",
                    "error": str(error)
                })

    else:
        result["gradcam_message"] = (
            "No YOLO detections were available for Grad-CAM."
        )

    if (
        result["overlay_image"] is None
        and not result["gradcam_results"]
        and not result["captum_results"]
    ):
        result["status"] = "Unavailable"

    return result
