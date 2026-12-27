# feishu-doc-export

把浏览器里打开的飞书文档下载为 HTML，再将常见正文块转为 Markdown。

1. 打开有权导出的文档，等待加载完成。在开发者工具控制台运行整个 `feishu-download-complete.js`，滚动结束后点击右下角的下载按钮。
2. 安装 Python 3，把下载文件另存为脚本旁的 `文档.html`，在该目录运行以下命令。

```sh
python -m pip install beautifulsoup4 lxml
python feishu_html2md.py 文档.html
```

输出为同目录的 `文档.md`，已有文件会保留。转换依赖飞书页面结构。请核对长文档和表格，Markdown 以文字为主。HTML 会保留原网址，图片可能需要登录。

开发测试需要 Node.js 18+，安装 `npm install --no-save jsdom@26` 和 `python -m pip install pytest` 后运行 `python -m pytest -q`。
