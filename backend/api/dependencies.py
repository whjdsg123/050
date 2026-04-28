from typing import Optional
from functools import lru_cache

from config import config

_qa_system_instance = None
_graph_query_instance = None
_image_predictor_instance = None
_speech_recognizer_instance = None
_herb_comparison_instance = None


def get_qa_system():
    global _qa_system_instance
    if _qa_system_instance is None:
        from backend.nlp import QASystem
        _qa_system_instance = QASystem()
    return _qa_system_instance


def get_graph_query():
    global _graph_query_instance
    if _graph_query_instance is None:
        from backend.knowledge_graph import GraphQuery
        _graph_query_instance = GraphQuery()
    return _graph_query_instance


def get_image_predictor():
    global _image_predictor_instance
    if _image_predictor_instance is None:
        from backend.image_recognition import ImagePredictor
        _image_predictor_instance = ImagePredictor()
    return _image_predictor_instance


def get_speech_recognizer():
    global _speech_recognizer_instance
    if _speech_recognizer_instance is None:
        from backend.speech import SpeechRecognizer
        _speech_recognizer_instance = SpeechRecognizer()
    return _speech_recognizer_instance


def get_herb_comparison():
    global _herb_comparison_instance
    if _herb_comparison_instance is None:
        from backend.comparison import HerbComparison
        _herb_comparison_instance = HerbComparison()
    return _herb_comparison_instance


@lru_cache()
def get_config():
    return config
