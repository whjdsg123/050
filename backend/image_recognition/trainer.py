import os
import time
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader
from loguru import logger
from tqdm import tqdm

from config import config
from .model import HerbalModel, get_model


class EarlyStopping:
    def __init__(self, patience: int = 10, min_delta: float = 0.0, mode: str = "min"):
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best_score = None
        self.early_stop = False

        if mode == "min":
            self.is_better = lambda score, best: score < best - min_delta
        else:
            self.is_better = lambda score, best: score > best + min_delta

    def __call__(self, score: float) -> bool:
        if self.best_score is None:
            self.best_score = score
            return False

        if self.is_better(score, self.best_score):
            self.best_score = score
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True

        return self.early_stop


class Trainer:
    def __init__(
        self,
        model: nn.Module,
        device: Optional[str] = None,
        learning_rate: Optional[float] = None,
        weight_decay: Optional[float] = None,
        epochs: Optional[int] = None,
        save_dir: Optional[str] = None,
        early_stopping_patience: Optional[int] = None,
        reduce_lr_factor: Optional[float] = None,
        reduce_lr_patience: Optional[int] = None,
    ):
        if device is None:
            device = config.image_recognition.device
        if learning_rate is None:
            learning_rate = config.image_recognition.learning_rate
        if weight_decay is None:
            weight_decay = config.image_recognition.weight_decay
        if epochs is None:
            epochs = config.image_recognition.epochs
        if save_dir is None:
            save_dir = str(config.models_dir)
        if early_stopping_patience is None:
            early_stopping_patience = config.image_recognition.early_stopping_patience
        if reduce_lr_factor is None:
            reduce_lr_factor = config.image_recognition.reduce_lr_factor
        if reduce_lr_patience is None:
            reduce_lr_patience = config.image_recognition.reduce_lr_patience

        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.model = model.to(self.device)
        self.learning_rate = learning_rate
        self.weight_decay = weight_decay
        self.epochs = epochs
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = optim.AdamW(
            model.parameters(),
            lr=learning_rate,
            weight_decay=weight_decay,
        )
        self.scheduler = ReduceLROnPlateau(
            self.optimizer,
            mode="max",
            factor=reduce_lr_factor,
            patience=reduce_lr_patience,
        )
        self.early_stopping = EarlyStopping(
            patience=early_stopping_patience,
            mode="max",
        )

        self.best_val_acc = 0.0
        self.history: Dict[str, list] = {
            "train_loss": [],
            "train_acc": [],
            "val_loss": [],
            "val_acc": [],
        }

    def _train_epoch(self, train_loader: DataLoader) -> Tuple[float, float]:
        self.model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        pbar = tqdm(train_loader, desc="Training")
        for images, labels in pbar:
            images = images.to(self.device)
            labels = labels.to(self.device)

            self.optimizer.zero_grad()
            outputs = self.model(images)
            loss = self.criterion(outputs, labels)
            loss.backward()
            self.optimizer.step()

            running_loss += loss.item() * images.size(0)
            _, predicted = torch.max(outputs.data, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

            pbar.set_postfix({"loss": f"{loss.item():.4f}", "acc": f"{100 * correct / total:.2f}%")

        epoch_loss = running_loss / len(train_loader.dataset)
        epoch_acc = correct / total
        return epoch_loss, epoch_acc

    def _validate(self, val_loader: DataLoader) -> Tuple[float, float]:
        self.model.eval()
        running_loss = 0.0
        correct = 0
        total = 0

        with torch.no_grad():
            for images, labels in tqdm(val_loader, desc="Validating"):
                images = images.to(self.device)
                labels = labels.to(self.device)

                outputs = self.model(images)
                loss = self.criterion(outputs, labels)

                running_loss += loss.item() * images.size(0)
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()

        epoch_loss = running_loss / len(val_loader.dataset)
        epoch_acc = correct / total
        return epoch_loss, epoch_acc

    def train(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        save_best_only: bool = True,
    ) -> Dict[str, Any]:
        logger.info(f"开始训练，设备: {self.device}")
        start_time = time.time()

        for epoch in range(self.epochs):
            logger.info(f"\nEpoch {epoch + 1}/{self.epochs}")

            train_loss, train_acc = self._train_epoch(train_loader)
            val_loss, val_acc = self._validate(val_loader)

            self.scheduler.step(val_acc)

            self.history["train_loss"].append(train_loss)
            self.history["train_acc"].append(train_acc)
            self.history["val_loss"].append(val_loss)
            self.history["val_acc"].append(val_acc)

            logger.info(
                f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.4f} | "
                f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}"
            )

            if val_acc > self.best_val_acc:
                self.best_val_acc = val_acc
                self.save_model(is_best=True)
                logger.info(f"保存最佳模型，验证准确率: {val_acc:.4f}")
            elif not save_best_only:
                self.save_model(is_best=False, epoch=epoch + 1)

            if self.early_stopping(val_acc):
                logger.info(f"早停触发，停止训练")
                break

        total_time = time.time() - start_time
        logger.info(f"训练完成，总用时: {total_time:.2f} 秒")
        logger.info(f"最佳验证准确率: {self.best_val_acc:.4f}")

        return {
            "history": self.history,
            "best_val_acc": self.best_val_acc,
            "total_time": total_time,
        }

    def save_model(self, is_best: bool = True, epoch: Optional[int] = None):
        if isinstance(self.model, nn.DataParallel):
            model_state = self.model.module.state_dict()
        else:
            model_state = self.model.state_dict()

        checkpoint = {
            "model_state_dict": model_state,
            "optimizer_state_dict": self.optimizer.state_dict(),
            "scheduler_state_dict": self.scheduler.state_dict(),
            "best_val_acc": self.best_val_acc,
            "history": self.history,
            "model_config": getattr(self.model, "get_config", lambda: {})(),
        }

        if is_best:
            path = self.save_dir / "best_model.pth"
        else:
            path = self.save_dir / f"model_epoch_{epoch}.pth"

        torch.save(checkpoint, path)
        logger.info(f"模型已保存至: {path}")

    def load_model(self, checkpoint_path: str) -> Dict[str, Any]:
        checkpoint = torch.load(checkpoint_path, map_location=self.device)

        if isinstance(self.model, nn.DataParallel):
            self.model.module.load_state_dict(checkpoint["model_state_dict"])
        else:
            self.model.load_state_dict(checkpoint["model_state_dict"])

        self.optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        self.scheduler.load_state_dict(checkpoint["scheduler_state_dict"])

        if "best_val_acc" in checkpoint:
            self.best_val_acc = checkpoint["best_val_acc"]
        if "history" in checkpoint:
            self.history = checkpoint["history"]

        logger.info(f"模型已从 {checkpoint_path} 加载")
        return checkpoint


def train_model(
    train_loader: DataLoader,
    val_loader: DataLoader,
    model: Optional[nn.Module] = None,
    num_classes: Optional[int] = None,
    device: Optional[str] = None,
    epochs: Optional[int] = None,
    learning_rate: Optional[float] = None,
    save_dir: Optional[str] = None,
) -> Tuple[nn.Module, Dict[str, Any]]:
    if model is None:
        model = get_model(num_classes=num_classes)

    trainer = Trainer(
        model=model,
        device=device,
        learning_rate=learning_rate,
        epochs=epochs,
        save_dir=save_dir,
    )

    results = trainer.train(train_loader, val_loader)
    return model, results


def evaluate(
    model: nn.Module,
    test_loader: DataLoader,
    device: Optional[str] = None,
) -> Dict[str, float]:
    if device is None:
        device = config.image_recognition.device

    device = torch.device(device if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    model.eval()

    criterion = nn.CrossEntropyLoss()
    running_loss = 0.0
    correct = 0
    total = 0
    all_predictions = []
    all_labels = []

    with torch.no_grad():
        for images, labels in tqdm(test_loader, desc="Evaluating"):
            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)
            loss = criterion(outputs, labels)

            running_loss += loss.item() * images.size(0)
            _, predicted = torch.max(outputs.data, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

            all_predictions.extend(predicted.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())

    loss = running_loss / len(test_loader.dataset)
    accuracy = correct / total

    return {
        "loss": loss,
        "accuracy": accuracy,
        "predictions": all_predictions,
        "labels": all_labels,
    }
