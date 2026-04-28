import torch
import torch.nn as nn
from torchvision import models
from typing import Optional, Dict, Any

from config import config


class HerbalModel(nn.Module):
    def __init__(
        self,
        model_name: str = "efficientnet_b0",
        num_classes: Optional[int] = None,
        use_pretrained: Optional[bool] = None,
        freeze_backbone: Optional[bool] = None,
        dropout_rate: Optional[float] = None,
    ):
        super(HerbalModel, self).__init__()

        if num_classes is None:
            num_classes = config.image_recognition.num_classes
        if use_pretrained is None:
            use_pretrained = config.image_recognition.use_pretrained
        if freeze_backbone is None:
            freeze_backbone = config.image_recognition.freeze_backbone
        if dropout_rate is None:
            dropout_rate = config.image_recognition.dropout_rate

        self.model_name = model_name
        self.num_classes = num_classes
        self.use_pretrained = use_pretrained
        self.freeze_backbone = freeze_backbone
        self.dropout_rate = dropout_rate

        self._build_model()

    def _build_model(self):
        if self.model_name.startswith("resnet"):
            self._build_resnet()
        elif self.model_name.startswith("efficientnet"):
            self._build_efficientnet()
        else:
            raise ValueError(f"不支持的模型类型: {self.model_name}")

    def _build_resnet(self):
        resnet_models = {
            "resnet18": models.resnet18,
            "resnet34": models.resnet34,
            "resnet50": models.resnet50,
            "resnet101": models.resnet101,
            "resnet152": models.resnet152,
        }

        if self.model_name not in resnet_models:
            raise ValueError(f"不支持的ResNet模型: {self.model_name}")

        weights = "IMAGENET1K_V1" if self.use_pretrained else None
        self.backbone = resnet_models[self.model_name](weights=weights)

        if self.freeze_backbone:
            for param in self.backbone.parameters():
                param.requires_grad = False

        num_ftrs = self.backbone.fc.in_features
        self.backbone.fc = nn.Sequential(
            nn.Dropout(p=self.dropout_rate),
            nn.Linear(num_ftrs, self.num_classes),
        )

    def _build_efficientnet(self):
        efficientnet_models = {
            "efficientnet_b0": models.efficientnet_b0,
            "efficientnet_b1": models.efficientnet_b1,
            "efficientnet_b2": models.efficientnet_b2,
            "efficientnet_b3": models.efficientnet_b3,
            "efficientnet_b4": models.efficientnet_b4,
            "efficientnet_b5": models.efficientnet_b5,
            "efficientnet_b6": models.efficientnet_b6,
            "efficientnet_b7": models.efficientnet_b7,
        }

        if self.model_name not in efficientnet_models:
            raise ValueError(f"不支持的EfficientNet模型: {self.model_name}")

        weights = "IMAGENET1K_V1" if self.use_pretrained else None
        self.backbone = efficientnet_models[self.model_name](weights=weights)

        if self.freeze_backbone:
            for param in self.backbone.parameters():
                param.requires_grad = False

        num_ftrs = self.backbone.classifier[1].in_features
        self.backbone.classifier = nn.Sequential(
            nn.Dropout(p=self.dropout_rate),
            nn.Linear(num_ftrs, self.num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.backbone(x)

    def freeze(self):
        for param in self.backbone.parameters():
            param.requires_grad = False

    def unfreeze(self):
        for param in self.backbone.parameters():
            param.requires_grad = True

    def get_config(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "num_classes": self.num_classes,
            "use_pretrained": self.use_pretrained,
            "freeze_backbone": self.freeze_backbone,
            "dropout_rate": self.dropout_rate,
        }


def get_model(
    model_name: Optional[str] = None,
    num_classes: Optional[int] = None,
    use_pretrained: Optional[bool] = None,
    freeze_backbone: Optional[bool] = None,
    dropout_rate: Optional[float] = None,
) -> HerbalModel:
    if model_name is None:
        model_name = config.image_recognition.model_name

    return HerbalModel(
        model_name=model_name,
        num_classes=num_classes,
        use_pretrained=use_pretrained,
        freeze_backbone=freeze_backbone,
        dropout_rate=dropout_rate,
    )


def get_available_models() -> Dict[str, list]:
    return {
        "resnet": ["resnet18", "resnet34", "resnet50", "resnet101", "resnet152"],
        "efficientnet": [
            "efficientnet_b0", "efficientnet_b1", "efficientnet_b2",
            "efficientnet_b3", "efficientnet_b4", "efficientnet_b5",
            "efficientnet_b6", "efficientnet_b7"
        ],
    }
