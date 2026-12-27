from mcp.types import CallToolResult, ImageContent, TextContent
from src.mcp_client import handle_list_reports_result
import pytest

IMAGE = ImageContent(type="image", data="dGVzdA==", mimeType="image/png")
TEXT = TextContent(type="text", text="this is a test reason")

@pytest.mark.parametrize(
    "content",
    [
        pytest.param([IMAGE, TEXT], id="image_first"),
        pytest.param([TEXT, IMAGE], id="text_first"),
    ],
)
def test_handle_list_reports_result(capsys, content):
    call_result = CallToolResult(content=content, isError=True, structuredContent=None)
    handle_list_reports_result(call_result)
    captured = capsys.readouterr()
    assert "call tool failed, error message is" in captured.out
    assert "this is a test reason" in captured.out
    assert "there is no result in structured content" not in captured.out


def test_handle_list_reports_result2(capsys):
    content = [
        TextContent(type="text", text="this is a test reason"),
        ImageContent(
            type="image",
            data="dGVzdA==",
            mimeType="image/png",
        ),
    ]

    call_result = CallToolResult(content=content, isError=True, structuredContent=None)

    handle_list_reports_result(call_result)
    captured = capsys.readouterr()
    assert "call tool failed, error message is" in captured.out
    assert "this is a test reason" in captured.out
    assert "there is no result in structured content" not in captured.out
