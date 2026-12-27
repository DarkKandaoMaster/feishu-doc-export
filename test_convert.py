import subprocess
import sys
from pathlib import Path

import pytest


def convert(tmp_path, html, *args):
    src = tmp_path / "文档 甲.html"
    src.write_bytes(html if isinstance(html, bytes) else html.encode("utf-8-sig"))
    return subprocess.run([sys.executable, "-X", "utf8", Path(__file__).with_name("feishu_html2md.py"),
                           src, *args], encoding="utf-8", capture_output=True)


def block(kind, text):
    return (f'<div data-block-type="{kind}"><div class="zone-container">'
            f'<div class="ace-line"><span data-leaf="true">{text}</span></div></div></div>')


def test_blocks(tmp_path):
    html = "<h1>文档</h1>" + block("heading2", "标题") + block("text", "内容")
    html += block("bullet", "项目") + block("ordered", "编号")
    html += '<table data-block-type="table"><tr><td>' + block("text", "甲|乙") + "</td></tr></table>"
    result = convert(tmp_path, html)
    assert result.returncode == 0, result.stderr
    md = (tmp_path / "文档 甲.md").read_text(encoding="utf-8")
    assert md == "# 文档\n\n## 标题\n\n内容\n\n- 项目\n1. 编号\n\n| 甲\\|乙 |\n| --- |\n"


def test_keep_output(tmp_path):
    dst = tmp_path / "文档 甲.md"
    dst.write_bytes(b"original")
    result = convert(tmp_path, block("text", "内容"))
    assert result.returncode != 0 and dst.read_bytes() == b"original"


@pytest.mark.parametrize("html", ["<h1>标题</h1><p>普通网页</p>", "<html></html>",
                                  block("text", "中文").encode("gbk"), "非网页"])
def test_invalid_input(tmp_path, html):
    result = convert(tmp_path, html)
    assert result.returncode != 0 and "Traceback" not in result.stderr
    assert "正文" in result.stderr or "UTF-8" in result.stderr
    assert not (tmp_path / "文档 甲.md").exists()


def test_code_fence(tmp_path):
    lines = ["示例", "", "", "```", "  缩进  "]
    body = "".join(f'<div class="ace-line">{s}</div>' for s in lines)
    html = f'<div data-block-type="code"><div class="code-block-content">{body}</div></div>'
    result = convert(tmp_path, html)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "文档 甲.md").read_text(encoding="utf-8") == (
        "````\n" + "\n".join(lines) + "\n````\n")


def test_multiple_callout_paragraphs(tmp_path):
    html = '<div data-block-type="callout">' + block("text", "第一行") + block("text", "第二行") + "</div>"
    result = convert(tmp_path, html)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "文档 甲.md").read_text(encoding="utf-8") == "> 第一行\n> 第二行\n"


def test_scroll_export(tmp_path):
    result = subprocess.run(["node", "collect_fixture.cjs"], cwd=Path(__file__).parent,
                            encoding="utf-8", capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr
    exported = result.stdout[result.stdout.index("<!doctype html>"):]
    assert convert(tmp_path, exported).returncode == 0
    assert (tmp_path / "文档 甲.md").read_text(encoding="utf-8") == (
        "# 测试 记录\n\n动态正文\n\n| 甲 |\n| --- |\n")


def test_inline_code_backticks(tmp_path):
    html = block("text", '<span class="inline-code">a`b</span>')
    result = convert(tmp_path, html)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "文档 甲.md").read_text(encoding="utf-8") == "``a`b``\n"
