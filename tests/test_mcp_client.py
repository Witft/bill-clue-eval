import pytest
from mcp.types import CallToolResult, ImageContent, TextContent

from src.mcp_client import handle_list_reports_result

IMAGE = ImageContent(type="image", data="dGVzdA==", mimeType="image/png")
TEXT = TextContent(type="text", text="this is a test reason")
EMPTY = TextContent(type="text", text="")
BLANK = TextContent(type="text", text=" \t\n")


@pytest.mark.parametrize(
    "content",
    [
        pytest.param([IMAGE, TEXT], id="image_first"),
        pytest.param([TEXT, IMAGE], id="text_first"),
        pytest.param([EMPTY, TEXT], id="empty_text_first"),
        pytest.param([BLANK, TEXT], id="whitespace_first"),
    ],
)
def test_handle_list_reports_result(capsys, content):
    call_result = CallToolResult(content=content, isError=True, structuredContent=None)
    handle_list_reports_result(call_result)
    captured = capsys.readouterr()
    assert "call tool failed, error message is" in captured.out
    assert "this is a test reason" in captured.out
    assert "there is no result in structured content" not in captured.out


@pytest.mark.parametrize(
    "content",
    [
        pytest.param([IMAGE], id="image_only"),
        pytest.param([EMPTY, BLANK], id="no_nonblank_text"),
    ],
)
def test_handle_list_reports_error_without_reason(capsys, content):
    call_result = CallToolResult(
        content=content, isError=True, structuredContent={"result": []}
    )
    handle_list_reports_result(call_result)
    captured = capsys.readouterr()
    assert captured.out == "call tool failed, but there is no error message\n"
