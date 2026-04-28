import os
from pathlib import Path
from typing import Optional, List, Dict
from dataclasses import dataclass, field


@dataclass
class ImageRecognitionConfig:
    model_name: str = "efficientnet_b0"
    num_classes: int = 100
    image_size: int = 224
    batch_size: int = 32
    learning_rate: float = 1e-4
    epochs: int = 50
    dropout_rate: float = 0.2
    weight_decay: float = 1e-5
    early_stopping_patience: int = 10
    reduce_lr_factor: float = 0.5
    reduce_lr_patience: int = 5
    device: str = "cuda"
    use_pretrained: bool = True
    freeze_backbone: bool = False


@dataclass
class Neo4jConfig:
    uri: str = "bolt://localhost:7687"
    user: str = "neo4j"
    password: str = "password"
    database: str = "neo4j"
    max_connection_pool_size: int = 50
    connection_timeout: int = 30


@dataclass
class CrawlerConfig:
    sites: List[Dict] = field(default_factory=lambda: [
        {
            "name": "zhongyaocai",
            "start_urls": ["https://www.zhongyaocai.com/"],
            "allowed_domains": ["zhongyaocai.com"],
        },
    ])
    download_delay: float = 1.0
    concurrent_requests: int = 16
    item_pipelines: Dict = field(default_factory=lambda: {
        "backend.crawler.pipelines.HerbPipeline": 300,
        "backend.crawler.pipelines.Neo4jPipeline": 400,
    })
    output_dir: str = "data/raw/crawler"


@dataclass
class NLPConfig:
    jieba_dict_path: Optional[str] = None
    stop_words_path: Optional[str] = None
    intent_threshold: float = 0.6
    default_intent: str = "unknown"


@dataclass
class SpeechConfig:
    language: str = "zh-CN"
    sample_rate: int = 16000
    channels: int = 1
    chunk: int = 1024
    timeout: int = 5
    phrase_time_limit: int = 10


@dataclass
class APIConfig:
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: list = field(default_factory=lambda: ["jpg", "jpeg", "png", "bmp"])


@dataclass
class Config:
    # 项目根目录
    project_root: Path = Path(__file__).parent.absolute()

    # 数据目录
    data_dir: Path = project_root / "data"
    raw_data_dir: Path = data_dir / "raw"
    processed_data_dir: Path = data_dir / "processed"
    models_dir: Path = data_dir / "models"

    # 各模块配置
    image_recognition: ImageRecognitionConfig = field(default_factory=ImageRecognitionConfig)
    neo4j: Neo4jConfig = field(default_factory=Neo4jConfig)
    crawler: CrawlerConfig = field(default_factory=CrawlerConfig)
    nlp: NLPConfig = field(default_factory=NLPConfig)
    speech: SpeechConfig = field(default_factory=SpeechConfig)
    api: APIConfig = field(default_factory=APIConfig)

    def __post_init__(self):
        # 创建必要的目录
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)


# 全局配置实例
config = Config()
