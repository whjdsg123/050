import argparse
from pathlib import Path
from loguru import logger

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import config
from backend.image_recognition import predict_image, load_class_names_from_file


def parse_args():
    parser = argparse.ArgumentParser(description="中药材图像识别预测")

    parser.add_argument(
        "--image_path",
        type=str,
        required=True,
        help="要预测的图像路径",
    )
    parser.add_argument(
        "--model_path",
        type=str,
        default=str(config.models_dir / "best_model.pth"),
        help="训练好的模型路径",
    )
    parser.add_argument(
        "--class_names_file",
        type=str,
        default=None,
        help="类别名称文件（每行一个类别名）",
    )
    parser.add_argument(
        "--top_k",
        type=int,
        default=5,
        help="返回前K个预测结果",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=config.image_recognition.device,
        help="推理设备 (cuda 或 cpu)",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    logger.info("=" * 50)
    logger.info("中药材图像识别预测")
    logger.info("=" * 50)
    logger.info(f"图像路径: {args.image_path}")
    logger.info(f"模型路径: {args.model_path}")
    logger.info(f"返回Top-K: {args.top_k}")

    class_names = None
    if args.class_names_file and Path(args.class_names_file).exists():
        class_names = load_class_names_from_file(args.class_names_file)
        logger.info(f"加载类别名称: {len(class_names)} 个类别")

    logger.info("开始预测...")

    result = predict_image(
        image_path=args.image_path,
        model_path=args.model_path,
        class_names=class_names,
        top_k=args.top_k,
        device=args.device,
    )

    logger.info("\n预测结果:")
    logger.info("-" * 50)

    best = result["best_prediction"]
    if best:
        logger.info(f"\n最佳预测:")
        if "class_name" in best:
            logger.info(f"  药材名称: {best['class_name']}")
        logger.info(f"  类别索引: {best['class_index']}")
        logger.info(f"  置信度: {best['confidence']:.4%}")

    if len(result["predictions"]) > 1:
        logger.info(f"\nTop-{args.top_k} 预测:")
        for i, pred in enumerate(result["predictions"], 1):
            if "class_name" in pred:
                logger.info(f"  {i}. {pred['class_name']}: {pred['confidence']:.4%}")
            else:
                logger.info(f"  {i}. Class {pred['class_index']}: {pred['confidence']:.4%}")

    logger.info("\n" + "=" * 50)

    return result


if __name__ == "__main__":
    main()
