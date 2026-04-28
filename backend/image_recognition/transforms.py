import torch
from torchvision import transforms
from typing import Optional, Tuple

from config import config


def get_train_transform(image_size: Optional[int] = None) -> transforms.Compose:
    if image_size is None:
        image_size = config.image_recognition.image_size

    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
        transforms.RandomAffine(degrees=0, translate=(0.1, 0.1), scale=(0.9, 1.1)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        ),
    ])


def get_val_transform(image_size: Optional[int] = None) -> transforms.Compose:
    if image_size is None:
        image_size = config.image_recognition.image_size

    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        ),
    ])


def get_predict_transform(image_size: Optional[int] = None) -> transforms.Compose:
    return get_val_transform(image_size)


def get_inverse_transform() -> transforms.Compose:
    return transforms.Compose([
        transforms.Normalize(
            mean=[-0.485/0.229, -0.456/0.224, -0.406/0.225],
            std=[1/0.229, 1/0.224, 1/0.225]
        ),
        transforms.ToPILImage(),
    ])
