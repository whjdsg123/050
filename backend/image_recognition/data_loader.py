import os
from pathlib import Path
from typing import Optional, Dict, Tuple
import torch
from torch.utils.data import DataLoader, random_split
from torchvision import transforms

from config import config
from .dataset import HerbalDataset, HerbDataset
from .transforms import get_train_transform, get_val_transform


def get_data_loaders(
    train_data_dir: Optional[str] = None,
    val_data_dir: Optional[str] = None,
    test_data_dir: Optional[str] = None,
    batch_size: Optional[int] = None,
    image_size: Optional[int] = None,
    num_workers: int = 4,
    pin_memory: bool = True,
    class_names: Optional[list] = None,
) -> Dict[str, DataLoader]:
    if batch_size is None:
        batch_size = config.image_recognition.batch_size

    if image_size is None:
        image_size = config.image_recognition.image_size

    if train_data_dir is None:
        train_data_dir = str(config.processed_data_dir / "train")

    train_transform = get_train_transform(image_size)
    val_transform = get_val_transform(image_size)

    data_loaders = {}

    train_dataset = HerbalDataset(
        data_dir=train_data_dir,
        transform=train_transform,
        mode="train",
        class_names=class_names,
    )

    if val_data_dir is None:
        train_size = int(0.8 * len(train_dataset))
        val_size = len(train_dataset) - train_size
        train_subset, val_subset = random_split(train_dataset, [train_size, val_size])

        val_dataset = HerbalDataset(
            data_dir=train_data_dir,
            transform=val_transform,
            mode="val",
            class_names=class_names,
        )
        val_subset.dataset = val_dataset
    else:
        val_dataset = HerbalDataset(
            data_dir=val_data_dir,
            transform=val_transform,
            mode="val",
            class_names=class_names,
        )
        train_subset = train_dataset
        val_subset = val_dataset

    data_loaders["train"] = DataLoader(
        train_subset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=pin_memory,
        drop_last=True,
    )

    data_loaders["val"] = DataLoader(
        val_subset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=pin_memory,
    )

    if test_data_dir:
        test_dataset = HerbalDataset(
            data_dir=test_data_dir,
            transform=val_transform,
            mode="test",
            class_names=class_names,
        )
        data_loaders["test"] = DataLoader(
            test_dataset,
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=pin_memory,
        )

    return data_loaders


def get_single_data_loader(
    data_dir: str,
    batch_size: Optional[int] = None,
    image_size: Optional[int] = None,
    num_workers: int = 4,
    pin_memory: bool = True,
    shuffle: bool = False,
) -> DataLoader:
    if batch_size is None:
        batch_size = config.image_recognition.batch_size

    if image_size is None:
        image_size = config.image_recognition.image_size

    transform = get_val_transform(image_size)
    dataset = HerbalDataset(data_dir=data_dir, transform=transform, mode="predict")

    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        pin_memory=pin_memory,
    )


def get_predict_transform(image_size: Optional[int] = None) -> transforms.Compose:
    return get_val_transform(image_size)
