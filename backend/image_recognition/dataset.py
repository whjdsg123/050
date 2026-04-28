import os
from pathlib import Path
from typing import Optional, Callable, List, Tuple, Dict
from PIL import Image
import torch
from torch.utils.data import Dataset, DataLoader
import pandas as pd

from config import config


class HerbalDataset(Dataset):
    def __init__(
        self,
        data_dir: str,
        transform: Optional[Callable] = None,
        mode: str = "train",
        class_names: Optional[List[str]] = None,
    ):
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.mode = mode
        self.samples: List[Tuple[str, int]] = []
        self.class_to_idx: Dict[str, int] = {}
        self.idx_to_class: Dict[int, str] = {}

        if class_names:
            self.class_names = class_names
        else:
            self.class_names = sorted(
                [d for d in self.data_dir.iterdir() if d.is_dir()]
            )

        self.class_to_idx = {cls: idx for idx, cls in enumerate(self.class_names)}
        self.idx_to_class = {idx: cls for cls, idx in self.class_to_idx.items()}

        self._load_samples()

    def _load_samples(self):
        for class_name in self.class_names:
            class_dir = self.data_dir / class_name
            if not class_dir.exists():
                continue

            for img_path in class_dir.iterdir():
                if img_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
                    self.samples.append((str(img_path), self.class_to_idx[class_name]))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        img_path, label = self.samples[idx]
        img = Image.open(img_path).convert('RGB')

        if self.transform:
            img = self.transform(img)

        return img, label

    def get_class_names(self) -> List[str]:
        return self.class_names

    def get_class_to_idx(self) -> Dict[str, int]:
        return self.class_to_idx


class HerbDataset(Dataset):
    def __init__(
        self,
        data_dir: str,
        csv_file: Optional[str] = None,
        transform: Optional[Callable] = None,
    ):
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.samples: List[Tuple[str, int]] = []
        self.class_to_idx: Dict[str, int] = {}
        self.idx_to_class: Dict[int, str] = {}

        if csv_file:
            self._load_from_csv(csv_file)
        else:
            self._load_from_directory()

    def _load_from_csv(self, csv_file: str):
        df = pd.read_csv(csv_file)
        if 'image_path' not in df.columns or 'label' not in df.columns:
            raise ValueError("CSV文件必须包含 'image_path' 和 'label' 列")

        self.class_names = sorted(df['label'].unique().tolist())
        self.class_to_idx = {cls: idx for idx, cls in enumerate(self.class_names)}
        self.idx_to_class = {idx: cls for cls, idx in self.class_to_idx.items()}

        for _, row in df.iterrows():
            img_path = self.data_dir / row['image_path']
            if img_path.exists():
                self.samples.append((str(img_path), self.class_to_idx[row['label']]))

    def _load_from_directory(self):
        self.class_names = sorted(
            [d.name for d in self.data_dir.iterdir() if d.is_dir()]
        )
        self.class_to_idx = {cls: idx for idx, cls in enumerate(self.class_names)}
        self.idx_to_class = {idx: cls for cls, idx in self.class_to_idx.items()}

        for class_name in self.class_names:
            class_dir = self.data_dir / class_name
            if not class_dir.exists():
                continue

            for img_path in class_dir.iterdir():
                if img_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
                    self.samples.append((str(img_path), self.class_to_idx[class_name]))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        img_path, label = self.samples[idx]
        img = Image.open(img_path).convert('RGB')

        if self.transform:
            img = self.transform(img)

        return img, label

    def get_class_names(self) -> List[str]:
        return self.class_names

    def get_class_to_idx(self) -> Dict[str, int]:
        return self.class_to_idx

    def get_num_classes(self) -> int:
        return len(self.class_names)
