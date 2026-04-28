import os
import tempfile
from typing import Optional, Dict, Any
from pathlib import Path
from loguru import logger

from config import config


class SpeechRecognizer:
    def __init__(
        self,
        language: Optional[str] = None,
        sample_rate: Optional[int] = None,
        timeout: Optional[int] = None,
        phrase_time_limit: Optional[int] = None,
    ):
        self.language = language or config.speech.language
        self.sample_rate = sample_rate or config.speech.sample_rate
        self.channels = config.speech.channels
        self.chunk = config.speech.chunk
        self.timeout = timeout or config.speech.timeout
        self.phrase_time_limit = phrase_time_limit or config.speech.phrase_time_limit

        self._recognizer = None
        self._available = True
        self._init_recognizer()

    def _init_recognizer(self):
        try:
            import speech_recognition as sr
            self._recognizer = sr.Recognizer()
            self._sr = sr
            logger.info("SpeechRecognizer 初始化成功")
        except ImportError:
            logger.warning("SpeechRecognition 未安装，语音识别功能不可用")
            self._available = False
            self._recognizer = None
        except Exception as e:
            logger.warning(f"SpeechRecognizer 初始化失败: {e}")
            self._available = False
            self._recognizer = None

    @property
    def is_available(self) -> bool:
        return self._available and self._recognizer is not None

    def listen_from_microphone(
        self,
        timeout: Optional[int] = None,
        phrase_time_limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        if not self.is_available:
            return {
                'success': False,
                'text': '',
                'error': 'SpeechRecognition 未安装或初始化失败',
            }

        try:
            timeout = timeout or self.timeout
            phrase_time_limit = phrase_time_limit or self.phrase_time_limit

            with self._sr.Microphone() as source:
                logger.info("正在调整麦克风环境噪音...")
                self._recognizer.adjust_for_ambient_noise(source, duration=1)

                logger.info("请开始说话...")
                audio = self._recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit,
                )

                logger.info("正在识别...")
                try:
                    text = self._recognizer.recognize_google(
                        audio,
                        language=self.language,
                    )
                    logger.info(f"识别结果: {text}")

                    return {
                        'success': True,
                        'text': text,
                        'error': None,
                    }

                except self._sr.UnknownValueError:
                    logger.warning("无法识别语音")
                    return {
                        'success': False,
                        'text': '',
                        'error': '无法识别语音，请说清楚一些',
                    }

                except self._sr.RequestError as e:
                    logger.error(f"Google Speech Recognition 服务错误: {e}")
                    return {
                        'success': False,
                        'text': '',
                        'error': f'语音识别服务错误: {str(e)}',
                    }

        except Exception as e:
            logger.error(f"录音或识别失败: {e}")
            return {
                'success': False,
                'text': '',
                'error': f'录音或识别失败: {str(e)}',
            }

    def recognize_from_file(
        self,
        audio_file: str,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.is_available:
            return {
                'success': False,
                'text': '',
                'error': 'SpeechRecognition 未安装或初始化失败',
            }

        try:
            language = language or self.language

            audio_path = Path(audio_file)
            if not audio_path.exists():
                return {
                    'success': False,
                    'text': '',
                    'error': f'音频文件不存在: {audio_file}',
                }

            with self._sr.AudioFile(str(audio_path)) as source:
                audio = self._recognizer.record(source)

                try:
                    text = self._recognizer.recognize_google(
                        audio,
                        language=language,
                    )
                    logger.info(f"识别结果: {text}")

                    return {
                        'success': True,
                        'text': text,
                        'error': None,
                    }

                except self._sr.UnknownValueError:
                    logger.warning("无法识别音频内容")
                    return {
                        'success': False,
                        'text': '',
                        'error': '无法识别音频内容',
                    }

                except self._sr.RequestError as e:
                    logger.error(f"Google Speech Recognition 服务错误: {e}")
                    return {
                        'success': False,
                        'text': '',
                        'error': f'语音识别服务错误: {str(e)}',
                    }

        except Exception as e:
            logger.error(f"音频文件识别失败: {e}")
            return {
                'success': False,
                'text': '',
                'error': f'音频文件识别失败: {str(e)}',
            }

    def recognize_from_audio_data(
        self,
        audio_data: bytes,
        sample_width: int = 2,
        sample_rate: int = 16000,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.is_available:
            return {
                'success': False,
                'text': '',
                'error': 'SpeechRecognition 未安装或初始化失败',
            }

        try:
            language = language or self.language

            import wave
            import io

            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                tmp_path = tmp.name

            try:
                with wave.open(tmp_path, 'wb') as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(sample_width)
                    wf.setframerate(sample_rate)
                    wf.writeframes(audio_data)

                return self.recognize_from_file(tmp_path, language)

            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        except Exception as e:
            logger.error(f"音频数据识别失败: {e}")
            return {
                'success': False,
                'text': '',
                'error': f'音频数据识别失败: {str(e)}',
            }

    def list_microphones(self) -> list:
        if not self.is_available:
            return []

        try:
            import speech_recognition as sr
            return sr.Microphone.list_microphone_names()
        except Exception as e:
            logger.warning(f"无法获取麦克风列表: {e}")
            return []

    def test_microphone(self, duration: int = 3) -> Dict[str, Any]:
        if not self.is_available:
            return {
                'success': False,
                'text': '',
                'error': 'SpeechRecognition 未安装或初始化失败',
            }

        try:
            with self._sr.Microphone() as source:
                logger.info(f"正在测试麦克风，录音 {duration} 秒...")
                self._recognizer.adjust_for_ambient_noise(source, duration=1)

                audio = self._recognizer.record(source, duration=duration)

                if len(audio.frame_data) > 0:
                    logger.info("麦克风测试成功，检测到音频数据")
                    return {
                        'success': True,
                        'text': '',
                        'error': None,
                        'info': '麦克风正常工作',
                    }
                else:
                    return {
                        'success': False,
                        'text': '',
                        'error': '未检测到音频输入',
                    }

        except Exception as e:
            logger.error(f"麦克风测试失败: {e}")
            return {
                'success': False,
                'text': '',
                'error': f'麦克风测试失败: {str(e)}',
            }


def recognize_from_microphone(
    language: str = 'zh-CN',
    timeout: int = 5,
    phrase_time_limit: int = 10,
) -> Dict[str, Any]:
    recognizer = SpeechRecognizer(
        language=language,
        timeout=timeout,
        phrase_time_limit=phrase_time_limit,
    )
    return recognizer.listen_from_microphone()


def recognize_from_file(
    audio_file: str,
    language: str = 'zh-CN',
) -> Dict[str, Any]:
    recognizer = SpeechRecognizer(language=language)
    return recognizer.recognize_from_file(audio_file, language)
