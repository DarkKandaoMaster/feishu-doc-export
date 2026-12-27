# feishu-doc-export

在浏览器中采集已打开的飞书文档正文，保存为 HTML，再将常用正文块转为 Markdown。

1. 下载仓库。导出 HTML 需要支持开发者工具的现代浏览器。转换 Markdown 需要 Python 3，执行 `python -m pip install beautifulsoup4 lxml`。
2. 打开有权导出的文档，等待正文加载完成。在开发者工具的控制台中执行 `feishu-download-complete.js` 的完整内容。等待自动滚动结束，点击右下角的下载按钮。
3. 运行 `python feishu_html2md.py 文档.html [输出.md]`。省略输出路径时在原目录生成同名 Markdown。

支持标题、段落、列表、代码、分隔线、引用和表格。HTML 中的图片可能仍依赖原链接和登录状态。Markdown 转换以文本为主。
