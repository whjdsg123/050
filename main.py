import os
import sys
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from PIL import Image
import io

from config import config
from backend.api.schemas import (
    ImagePredictionResponse,
    PredictionItem,
    QARequest,
    QAResponse,
    ComparisonRequest,
    ComparisonResponse,
    ComparisonRow,
    SpeechRecognitionResponse,
    ErrorResponse,
)
from backend.api.dependencies import (
    get_qa_system,
    get_graph_query,
    get_image_predictor,
    get_speech_recognizer,
    get_herb_comparison,
)

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

app = FastAPI(
    title="中药材识别与知识图谱问答系统",
    description="基于深度学习和知识图谱的中药材智能识别与问答系统",
    version="1.0.0",
    contact={
        "name": "中药材识别系统",
        "url": "https://github.com/050",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["系统"])
async def root():
    return {
        "name": "中药材识别与知识图谱问答系统",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "图像识别": {
                "POST /api/v1/predict": "上传图片识别药材",
            },
            "问答系统": {
                "POST /api/v1/qa": "自然语言问答",
            },
            "知识图谱": {
                "GET /api/v1/herbs": "获取所有药材列表",
                "GET /api/v1/herbs/{name}": "获取药材详细信息",
                "GET /api/v1/diseases": "获取所有病症列表",
                "GET /api/v1/recipes": "获取所有方剂列表",
                "GET /api/v1/graph/stats": "获取图谱统计信息",
            },
            "药材对比": {
                "POST /api/v1/compare": "对比多种药材属性",
            },
            "语音输入": {
                "POST /api/v1/speech/recognize": "语音转文字",
            },
        },
    }


@app.get("/health", tags=["系统"])
async def health_check():
    return {"status": "healthy"}


@app.post(
    "/api/v1/predict",
    response_model=ImagePredictionResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["图像识别"],
    summary="上传图片识别药材",
    description="上传中药材图片，系统返回识别出的药材名称和置信度",
)
async def predict_image(
    file: UploadFile = File(..., description="图片文件"),
    top_k: int = Form(5, description="返回前K个预测结果"),
):
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="未上传文件")

        allowed_extensions = config.api.allowed_extensions
        file_ext = Path(file.filename).suffix.lower().lstrip('.')
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式，支持: {', '.join(allowed_extensions)}"
            )

        contents = await file.read()

        try:
            image = Image.open(io.BytesIO(contents)).convert('RGB')
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"无法解析图片: {str(e)}")

        predictor = get_image_predictor()
        result = predictor.predict(image, top_k=top_k)

        predictions = []
        for pred in result['predictions']:
            predictions.append(PredictionItem(
                class_name=pred.get('class_name'),
                class_index=pred['class_index'],
                confidence=pred['confidence'],
            ))

        best = result['best_prediction']
        best_prediction = PredictionItem(
            class_name=best.get('class_name'),
            class_index=best['class_index'],
            confidence=best['confidence'],
        )

        return ImagePredictionResponse(
            predictions=predictions,
            best_prediction=best_prediction,
            total_classes=result.get('total_classes'),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预测出错: {e}")
        raise HTTPException(status_code=500, detail=f"预测出错: {str(e)}")


@app.post(
    "/api/v1/qa",
    response_model=QAResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["问答系统"],
    summary="自然语言问答",
    description="输入自然语言问题（如'当归有什么功效？'），系统从知识图谱中获取答案",
)
async def answer_question(request: QARequest):
    try:
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="问题不能为空")

        qa_system = get_qa_system()
        result = qa_system.answer(request.question)

        return QAResponse(
            success=result.success,
            answer=result.answer,
            intent=result.intent,
            confidence=result.confidence,
            entities=result.entities,
            graph_data=result.graph_data,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"问答出错: {e}")
        raise HTTPException(status_code=500, detail=f"问答出错: {str(e)}")


@app.post(
    "/api/v1/compare",
    response_model=ComparisonResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["药材对比"],
    summary="对比多种药材属性",
    description="对比两种或多种药材的属性，返回对比表、相同点和不同点",
)
async def compare_herbs(request: ComparisonRequest):
    try:
        if len(request.herb_names) < 2:
            raise HTTPException(status_code=400, detail="至少需要对比两种药材")

        comparison = get_herb_comparison()
        result = comparison.compare(request.herb_names)

        if not result.success:
            raise HTTPException(
                status_code=400,
                detail=f"对比失败: 未找到足够的药材信息"
            )

        table_rows = []
        for row in result.comparison_table:
            table_rows.append(ComparisonRow(
                field=row['field'],
                label=row['label'],
                category=row['category'],
                values=row['values'],
                is_same=row['is_same'],
            ))

        herbs_info = []
        for herb in result.herbs:
            herbs_info.append({
                'name': herb.get('name', ''),
                'pinyin': herb.get('pinyin', ''),
                'alias': herb.get('alias', ''),
                'taste': herb.get('taste', ''),
                'nature': herb.get('nature', ''),
                'meridian': herb.get('meridian', ''),
            })

        return ComparisonResponse(
            success=result.success,
            herbs=herbs_info,
            comparison_table=table_rows,
            similarities=result.similarities,
            differences=result.differences,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"对比出错: {e}")
        raise HTTPException(status_code=500, detail=f"对比出错: {str(e)}")


@app.get(
    "/api/v1/herbs",
    tags=["知识图谱"],
    summary="获取药材列表",
    description="获取知识图谱中所有药材的基本信息列表",
)
async def get_herbs(limit: int = 100, offset: int = 0):
    try:
        graph_query = get_graph_query()
        herbs = graph_query.get_all_herbs(limit=limit)

        result = []
        for herb in herbs:
            result.append({
                'name': herb.get('name', ''),
                'pinyin': herb.get('pinyin', ''),
                'alias': herb.get('alias', ''),
                'taste': herb.get('taste', ''),
                'nature': herb.get('nature', ''),
                'meridian': herb.get('meridian', ''),
                'functions': herb.get('functions', ''),
            })

        return {
            'success': True,
            'total': len(result),
            'herbs': result,
        }

    except Exception as e:
        logger.error(f"获取药材列表出错: {e}")
        raise HTTPException(status_code=500, detail=f"获取药材列表出错: {str(e)}")


@app.get(
    "/api/v1/herbs/{name}",
    tags=["知识图谱"],
    summary="获取药材详细信息",
    description="根据药材名称获取详细信息",
)
async def get_herb_detail(name: str):
    try:
        graph_query = get_graph_query()
        herb = graph_query.get_herb_by_name(name)

        if not herb:
            herbs_fuzzy = graph_query.get_herb_by_name_fuzzy(name, limit=5)
            if herbs_fuzzy:
                suggestions = [h.get('name', '') for h in herbs_fuzzy]
                return {
                    'success': False,
                    'message': f'未找到药材「{name}」',
                    'suggestions': suggestions,
                }
            raise HTTPException(status_code=404, detail=f"未找到药材「{name}」")

        relationships = graph_query.get_herb_relationships(name, depth=2)

        return {
            'success': True,
            'herb': herb,
            'relationships': relationships,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取药材详情出错: {e}")
        raise HTTPException(status_code=500, detail=f"获取药材详情出错: {str(e)}")


@app.get(
    "/api/v1/diseases",
    tags=["知识图谱"],
    summary="获取病症列表",
    description="获取知识图谱中所有病症的基本信息列表",
)
async def get_diseases(limit: int = 100):
    try:
        graph_query = get_graph_query()
        diseases = graph_query.get_all_diseases(limit=limit)

        result = []
        for disease in diseases:
            result.append({
                'name': disease.get('name', ''),
                'alias': disease.get('alias', ''),
                'description': disease.get('description', ''),
                'symptoms': disease.get('symptoms', ''),
            })

        return {
            'success': True,
            'total': len(result),
            'diseases': result,
        }

    except Exception as e:
        logger.error(f"获取病症列表出错: {e}")
        raise HTTPException(status_code=500, detail=f"获取病症列表出错: {str(e)}")


@app.get(
    "/api/v1/recipes",
    tags=["知识图谱"],
    summary="获取方剂列表",
    description="获取知识图谱中所有方剂的基本信息列表",
)
async def get_recipes(limit: int = 100):
    try:
        graph_query = get_graph_query()
        recipes = graph_query.get_all_recipes(limit=limit)

        result = []
        for recipe in recipes:
            result.append({
                'name': recipe.get('name', ''),
                'alias': recipe.get('alias', ''),
                'composition': recipe.get('composition', ''),
                'functions': recipe.get('functions', ''),
                'indications': recipe.get('indications', ''),
            })

        return {
            'success': True,
            'total': len(result),
            'recipes': result,
        }

    except Exception as e:
        logger.error(f"获取方剂列表出错: {e}")
        raise HTTPException(status_code=500, detail=f"获取方剂列表出错: {str(e)}")


@app.get(
    "/api/v1/graph/stats",
    tags=["知识图谱"],
    summary="获取图谱统计信息",
    description="获取知识图谱的节点数、关系数等统计信息",
)
async def get_graph_stats():
    try:
        from backend.knowledge_graph import GraphBuilder
        builder = GraphBuilder()
        stats = builder.get_graph_stats()

        return {
            'success': True,
            'stats': stats,
        }

    except Exception as e:
        logger.error(f"获取图谱统计出错: {e}")
        raise HTTPException(status_code=500, detail=f"获取图谱统计出错: {str(e)}")


@app.post(
    "/api/v1/speech/recognize",
    response_model=SpeechRecognitionResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["语音输入"],
    summary="语音转文字",
    description="从麦克风录音并转换为文字",
)
async def recognize_speech(
    timeout: int = 5,
    phrase_time_limit: int = 10,
):
    try:
        recognizer = get_speech_recognizer()

        if not recognizer.is_available:
            raise HTTPException(
                status_code=503,
                detail="语音识别服务不可用，请检查 SpeechRecognition 库是否安装"
            )

        result = recognizer.listen_from_microphone(
            timeout=timeout,
            phrase_time_limit=phrase_time_limit,
        )

        if not result['success']:
            raise HTTPException(status_code=400, detail=result['error'])

        return SpeechRecognitionResponse(
            success=result['success'],
            text=result['text'],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"语音识别出错: {e}")
        raise HTTPException(status_code=500, detail=f"语音识别出错: {str(e)}")


@app.post(
    "/api/v1/speech/recognize-file",
    response_model=SpeechRecognitionResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["语音输入"],
    summary="从音频文件识别",
    description="上传音频文件并转换为文字",
)
async def recognize_speech_from_file(
    file: UploadFile = File(..., description="音频文件"),
):
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="未上传文件")

        recognizer = get_speech_recognizer()

        if not recognizer.is_available:
            raise HTTPException(
                status_code=503,
                detail="语音识别服务不可用"
            )

        contents = await file.read()

        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            result = recognizer.recognize_from_file(tmp_path)

            if not result['success']:
                raise HTTPException(status_code=400, detail=result['error'])

            return SpeechRecognitionResponse(
                success=result['success'],
                text=result['text'],
            )

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"音频文件识别出错: {e}")
        raise HTTPException(status_code=500, detail=f"音频文件识别出错: {str(e)}")


@app.post(
    "/api/v1/init-example-data",
    tags=["系统"],
    summary="初始化示例数据",
    description="向知识图谱中添加示例药材数据（当归、黄芪、人参等）",
)
async def init_example_data():
    try:
        from backend.knowledge_graph import create_example_data

        result = create_example_data()

        return {
            'success': True,
            'message': '示例数据初始化成功',
            'data': result,
        }

    except Exception as e:
        logger.error(f"初始化示例数据出错: {e}")
        raise HTTPException(status_code=500, detail=f"初始化示例数据出错: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.debug,
    )
