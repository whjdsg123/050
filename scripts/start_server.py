import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

import uvicorn
from config import config


def main():
    print("=" * 60)
    print("中药材识别与知识图谱问答系统")
    print("=" * 60)
    print(f"服务器地址: http://{config.api.host}:{config.api.port}")
    print(f"API 文档: http://{config.api.host}:{config.api.port}/docs")
    print(f"调试模式: {'开启' if config.api.debug else '关闭'}")
    print("=" * 60)
    print("\n使用方法:")
    print("  - 访问 /docs 查看 API 文档并在线测试")
    print("  - POST /api/v1/predict 上传图片识别药材")
    print("  - POST /api/v1/qa 自然语言问答")
    print("  - POST /api/v1/compare 对比药材属性")
    print("  - POST /api/v1/speech/recognize 语音识别")
    print("  - POST /api/v1/init-example-data 初始化示例数据")
    print("\n" + "=" * 60)

    uvicorn.run(
        "main:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.debug,
    )


if __name__ == "__main__":
    main()
