import pytest
from src.classifier import classify_clues
from types import SimpleNamespace
import json
import openai
import httpx2

ALLOWED_CATEGORIES = ("餐饮美食", "交通出行", "医疗健康", "生活服务")

class FakeCompletions:
    def __init__(self, content=None, error=None):
        self.content = content
        self.error = error
        self.last_kwargs = None  # 顺手记录收到的参数，方便测试断言
        
    def create(self, **kwargs):
        self.last_kwargs = kwargs
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=self.content)
                )
            ]
        )

class FakeClient:
    def __init__(self, content=None, error=None):
        self.completions = FakeCompletions(content=content, error=error)
        self.chat = SimpleNamespace(completions=self.completions)
        
        
def test_normal():
    content = json.dumps({"咖啡": "餐饮美食"}, ensure_ascii=False)
    fake_client = FakeClient(content=content)
    classification_result = classify_clues(["咖啡"], ALLOWED_CATEGORIES, client=fake_client)
    
    assert classification_result.clean_suggestions == {"咖啡": "餐饮美食"}
    assert classification_result.error is None
    assert classification_result.raw_text == content
    assert classification_result.violations == []
    
def test_invalid_json():
    content = '{"咖啡",["餐饮美食"]}'
    fake_client = FakeClient(content=content)
    classification_result = classify_clues(["咖啡"], ALLOWED_CATEGORIES, client=fake_client)
    
    assert classification_result.clean_suggestions == {}
    assert classification_result.error == "invalid_json"
    assert classification_result.raw_text == content
    assert classification_result.violations == [{"reason": "invalid_json"}]
    
def test_api_status_error():
    
    request = httpx2.Request(
        "POST", "https://api.deepseek.com/chat/completions"
    )
    response = httpx2.Response(500, request=request)

    error = openai.APIStatusError(
        "模拟服务器错误",
        response=response,
        body=None,
    )
    
    fake_client = FakeClient(error=error)
    classification_result = classify_clues(["咖啡"], ALLOWED_CATEGORIES, client=fake_client)
    
    assert classification_result.clean_suggestions == {}
    assert "HTTP 500" in classification_result.error
    assert classification_result.raw_text is None
    assert classification_result.violations == []
    