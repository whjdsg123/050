from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    success: bool = False
    error: str = Field(..., description="错误信息")


class HerbInfo(BaseModel):
    name: str = Field(..., description="药材名称")
    pinyin: Optional[str] = Field(None, description="拼音")
    alias: Optional[str] = Field(None, description="别名")
    taste: Optional[str] = Field(None, description="味")
    nature: Optional[str] = Field(None, description="性")
    meridian: Optional[str] = Field(None, description="归经")
    functions: Optional[str] = Field(None, description="功效")
    indications: Optional[str] = Field(None, description="主治")
    usage_dosage: Optional[str] = Field(None, description="用法用量")
    contraindications: Optional[str] = Field(None, description="禁忌")


class ImagePredictionRequest(BaseModel):
    top_k: int = Field(default=5, description="返回前K个预测结果", ge=1, le=20)


class PredictionItem(BaseModel):
    class_name: Optional[str] = Field(None, description="类别名称")
    class_index: int = Field(..., description="类别索引")
    confidence: float = Field(..., description="置信度")


class ImagePredictionResponse(BaseModel):
    success: bool = True
    predictions: List[PredictionItem] = Field(..., description="预测结果列表")
    best_prediction: PredictionItem = Field(..., description="最佳预测结果")
    total_classes: Optional[int] = Field(None, description="总类别数")


class QARequest(BaseModel):
    question: str = Field(..., description="用户问题", min_length=1, max_length=500)


class QAResponse(BaseModel):
    success: bool = True
    answer: str = Field(..., description="回答内容")
    intent: str = Field(..., description="识别的意图")
    confidence: float = Field(..., description="意图置信度")
    entities: Dict[str, Any] = Field(default_factory=dict, description="提取的实体")
    graph_data: Optional[Dict[str, Any]] = Field(None, description="图谱关系数据")


class ComparisonRequest(BaseModel):
    herb_names: List[str] = Field(..., description="要对比的药材名称列表", min_length=2)


class ComparisonRow(BaseModel):
    field: str = Field(..., description="字段键名")
    label: str = Field(..., description="字段标签")
    category: str = Field(..., description="所属分类")
    values: List[Dict[str, Any]] = Field(..., description="各药材的属性值")
    is_same: bool = Field(..., description="是否所有药材该属性值相同")


class ComparisonResponse(BaseModel):
    success: bool = True
    herbs: List[Dict[str, Any]] = Field(..., description="药材基本信息")
    comparison_table: List[ComparisonRow] = Field(..., description="对比表数据")
    similarities: List[str] = Field(..., description="相同点列表")
    differences: List[str] = Field(..., description="不同点列表")


class SpeechRecognitionRequest(BaseModel):
    timeout: int = Field(default=5, description="录音超时时间(秒)", ge=1, le=30)
    phrase_time_limit: int = Field(default=10, description="最长录音时间(秒)", ge=1, le=60)


class SpeechRecognitionResponse(BaseModel):
    success: bool = True
    text: str = Field(..., description="识别的文字内容")
