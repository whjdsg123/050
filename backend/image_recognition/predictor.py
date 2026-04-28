import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple, Union
from PIL import Image
import torch
import torch.nn as nn
from torchvision import transforms
import numpy as np

from config import config
from .model import HerbalModel, get_model
from .transforms import get_predict_transform


class ImagePredictor:
    def __init__(
        self,
        model: Optional[nn.Module] = None,
        model_path: Optional[str] = None,
        class_names: Optional[List[str]] = None,
        device: Optional[str] = None,
        image_size: Optional[int] = None,
    ):
        if device is None:
            device = config.image_recognition.device
        if image_size is None:
            image_size = config.image_recognition.image_size

        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.image_size = image_size
        self.class_names = class_names
        self.transform = get_predict_transform(image_size)

        if model is None:
            if model_path:
                self.model = self._load_model_from_checkpoint(model_path)
            else:
                self.model = get_model()
        else:
            self.model = model

        self.model = self.model.to(self.device)
        self.model.eval()

    def _load_model_from_checkpoint(self, checkpoint_path: str) -> nn.Module:
        checkpoint = torch.load(checkpoint_path, map_location=self.device)

        model_config = checkpoint.get("model_config", {})
        if model_config:
            model = HerbalModel(**model_config)
        else:
            model = get_model()

        model.load_state_dict(checkpoint["model_state_dict"])
        return model

    def _preprocess_image(self, image: Image.Image) -> torch.Tensor:
        img_tensor = self.transform(image)
        img_tensor = img_tensor.unsqueeze(0)
        return img_tensor

    def predict(
        self,
        image: Union[str, Path, Image.Image],
        top_k: int = 5,
        return_class_name: bool = True,
    ) -> Dict[str, Any]:
        if isinstance(image, (str, Path)):
            image = Image.open(image).convert("RGB")

        img_tensor = self._preprocess_image(image)
        img_tensor = img_tensor.to(self.device)

        with torch.no_grad():
            outputs = self.model(img_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            top_probs, top_indices = torch.topk(probabilities, k=min(top_k, probabilities.size(1)))

        top_probs = top_probs.cpu().numpy().flatten()
        top_indices = top_indices.cpu().numpy().flatten()

        predictions = []
        for prob, idx in zip(top_probs, top_indices):
            if self.class_names and return_class_name:
                class_name = self.class_names[idx] if idx < len(self.class_names) else str(idx)
                predictions.append({
                    "class_name": class_name,
                    "class_index": int(idx),
                    "confidence": float(prob),
                })
            else:
                predictions.append({
                    "class_index": int(idx),
                    "confidence": float(prob),
                })

        best_prediction = predictions[0] if predictions else None

        return {
            "predictions": predictions,
            "best_prediction": best_prediction,
            "total_classes": len(self.class_names) if self.class_names else None,
        }

    def predict_batch(
        self,
        images: List[Union[str, Path, Image.Image]],
        top_k: int = 5,
        batch_size: int = 32,
    ) -> List[Dict[str, Any]]:
        results = []

        for i in range(0, len(images), batch_size):
            batch_images = images[i:i + batch_size]
            batch_tensors = []

            for img in batch_images:
                if isinstance(img, (str, Path)):
                    img = Image.open(img).convert("RGB")
                img_tensor = self._preprocess_image(img)
                batch_tensors.append(img_tensor)

            batch_tensor = torch.cat(batch_tensors, dim=0)
            batch_tensor = batch_tensor.to(self.device)

            with torch.no_grad():
                outputs = self.model(batch_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                top_probs, top_indices = torch.topk(probabilities, k=min(top_k, probabilities.size(1)))

            top_probs = top_probs.cpu().numpy()
            top_indices = top_indices.cpu().numpy()

            for j in range(len(batch_images)):
                predictions = []
                for prob, idx in zip(top_probs[j], top_indices[j]):
                    if self.class_names:
                        class_name = self.class_names[idx] if idx < len(self.class_names) else str(idx)
                        predictions.append({
                            "class_name": class_name,
                            "class_index": int(idx),
                            "confidence": float(prob),
                        })
                    else:
                        predictions.append({
                            "class_index": int(idx),
                            "confidence": float(prob),
                        })

                results.append({
                    "predictions": predictions,
                    "best_prediction": predictions[0] if predictions else None,
                })

        return results

    def set_class_names(self, class_names: List[str]):
        self.class_names = class_names


def predict_image(
    image_path: str,
    model_path: Optional[str] = None,
    model: Optional[nn.Module] = None,
    class_names: Optional[List[str]] = None,
    top_k: int = 5,
    device: Optional[str] = None,
) -> Dict[str, Any]:
    predictor = ImagePredictor(
        model=model,
        model_path=model_path,
        class_names=class_names,
        device=device,
    )
    return predictor.predict(image_path, top_k=top_k)


def batch_predict(
    image_paths: List[str],
    model_path: Optional[str] = None,
    model: Optional[nn.Module] = None,
    class_names: Optional[List[str]] = None,
    top_k: int = 5,
    batch_size: int = 32,
    device: Optional[str] = None,
) -> List[Dict[str, Any]]:
    predictor = ImagePredictor(
        model=model,
        model_path=model_path,
        class_names=class_names,
        device=device,
    )
    return predictor.predict_batch(image_paths, top_k=top_k, batch_size=batch_size)


def load_class_names_from_file(file_path: str) -> List[str]:
    with open(file_path, 'r', encoding='utf-8') as f:
        class_names = [line.strip() for line in f if line.strip()]
    return class_names
