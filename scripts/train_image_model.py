import argparse
from pathlib import Path
from loguru import logger

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import config
from backend.image_recognition import get_data_loaders, get_model, train_model, evaluate


def parse_args():
    parser = argparse.ArgumentParser(description="训练中药材图像识别模型")

    parser.add_argument(
        "--train_dir",
        type=str,
        default=str(config.processed_data_dir / "train"),
        help="训练数据目录",
    )
    parser.add_argument(
        "--val_dir",
        type=str,
        default=None,
        help="验证数据目录（如果不指定，将从训练集拆分）",
    )
    parser.add_argument(
        "--test_dir",
        type=str,
        default=None,
        help="测试数据目录",
    )
    parser.add_argument(
        "--model_name",
        type=str,
        default=config.image_recognition.model_name,
        help="模型名称 (resnet18, resnet50, efficientnet_b0, etc.)",
    )
    parser.add_argument(
        "--num_classes",
        type=int,
        default=config.image_recognition.num_classes,
        help="类别数量",
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=config.image_recognition.batch_size,
        help="批次大小",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=config.image_recognition.epochs,
        help="训练轮数",
    )
    parser.add_argument(
        "--lr",
        type=float,
        default=config.image_recognition.learning_rate,
        help="学习率",
    )
    parser.add_argument(
        "--image_size",
        type=int,
        default=config.image_recognition.image_size,
        help="图像尺寸",
    )
    parser.add_argument(
        "--save_dir",
        type=str,
        default=str(config.models_dir),
        help="模型保存目录",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=config.image_recognition.device,
        help="训练设备 (cuda 或 cpu)",
    )
    parser.add_argument(
        "--use_pretrained",
        action="store_true",
        default=config.image_recognition.use_pretrained,
        help="使用预训练权重",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    logger.info("=" * 50)
    logger.info("中药材图像识别模型训练")
    logger.info("=" * 50)
    logger.info(f"训练数据目录: {args.train_dir}")
    logger.info(f"模型: {args.model_name}")
    logger.info(f"类别数量: {args.num_classes}")
    logger.info(f"批次大小: {args.batch_size}")
    logger.info(f"训练轮数: {args.epochs}")
    logger.info(f"学习率: {args.lr}")
    logger.info(f"图像尺寸: {args.image_size}")
    logger.info(f"设备: {args.device}")
    logger.info("=" * 50)

    logger.info("加载数据...")
    data_loaders = get_data_loaders(
        train_data_dir=args.train_dir,
        val_data_dir=args.val_dir,
        test_data_dir=args.test_dir,
        batch_size=args.batch_size,
        image_size=args.image_size,
    )

    train_loader = data_loaders["train"]
    val_loader = data_loaders["val"]

    logger.info(f"训练集样本数: {len(train_loader.dataset)}")
    logger.info(f"验证集样本数: {len(val_loader.dataset)}")

    logger.info("创建模型...")
    model = get_model(
        model_name=args.model_name,
        num_classes=args.num_classes,
        use_pretrained=args.use_pretrained,
    )

    logger.info("开始训练...")
    model, results = train_model(
        train_loader=train_loader,
        val_loader=val_loader,
        model=model,
        device=args.device,
        epochs=args.epochs,
        learning_rate=args.lr,
        save_dir=args.save_dir,
    )

    logger.info("=" * 50)
    logger.info("训练完成!")
    logger.info(f"最佳验证准确率: {results['best_val_acc']:.4f}")
    logger.info(f"总训练时间: {results['total_time']:.2f} 秒")

    if "test" in data_loaders:
        logger.info("\n在测试集上评估模型...")
        test_results = evaluate(model, data_loaders["test"], device=args.device)
        logger.info(f"测试集损失: {test_results['loss']:.4f}")
        logger.info(f"测试集准确率: {test_results['accuracy']:.4f}")

    logger.info("=" * 50)


if __name__ == "__main__":
    main()
