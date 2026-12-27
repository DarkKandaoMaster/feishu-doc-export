# -*- coding: utf-8 -*-
"""
飞书导出 HTML -> Markdown

用法: python feishu_html2md.py <in.html> [out.md]
依赖: beautifulsoup4 + lxml
支持块: heading1-3 / text / bullet / ordered / code / divider / callout / table
"""
import argparse
import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag

ZERO = '​'
LANG_FIX = {'plain text': 'text', 'plaintext': 'text', '': ''}


def is_bold(el):
    while isinstance(el, Tag):
        if 'font-weight:bold' in (el.get('style') or '').replace(' ', ''):
            return True
        el = el.parent
    return False


def backticks(text, minimum):
    longest = max((len(m) for m in re.findall(r'`+', text)), default=0)
    return '`' * max(minimum, longest + 1)


def inline(node):
    """把一个 ace-line 渲染成 markdown 行"""
    out = []
    for sp in node.find_all('span', attrs={'data-leaf': 'true'}):
        if sp.get('data-enter') == 'true' or sp.find_parent('span', attrs={'data-leaf': 'true'}):
            continue
        code = sp.find('span', class_='inline-code')
        if code:
            t = code.get_text().replace(ZERO, '')
            if t.strip():
                fence = backticks(t, 1)
                if t.startswith('`') or t.endswith('`') or (t.startswith(' ') and t.endswith(' ')):
                    t = ' ' + t + ' '
                out.append(f'{fence}{t}{fence}')
            continue
        t = sp.get_text().replace(ZERO, '')
        if not t:
            continue
        if is_bold(sp) and t.strip():
            lead = t[:len(t) - len(t.lstrip())]
            trail = t[len(t.rstrip()):]
            t = '%s**%s**%s' % (lead, t.strip(), trail)
        out.append(t)
    return ''.join(out).rstrip()


def lines(block, sep='\n'):
    zone = block.select_one('.zone-container')
    if zone is None:
        return ''
    return sep.join(inline(line) for line in zone.select('.ace-line'))


def depth_of(block):
    """嵌套层级 = 祖先中 .list-children 的个数"""
    return len(block.find_parents(class_='list-children'))


def cell_md(td):
    parts = [lines(b, sep='<br>') for b in td.select('[data-block-type="text"]')]
    text = '<br>'.join(p for p in parts if p) or td.get_text(' ', strip=True).replace(ZERO, '')
    return text.replace('|', chr(92) + '|')


def table_md(tbl):
    rows = [[cell_md(td) for td in tr.find_all(['th', 'td'], recursive=False)] for tr in tbl.find_all('tr')]
    if not rows:
        return ''
    ncol = max(len(r) for r in rows)
    rows = [r + [''] * (ncol - len(r)) for r in rows]
    md = ['| ' + ' | '.join(rows[0]) + ' |',
          '| ' + ' | '.join(['---'] * ncol) + ' |']
    md += ['| ' + ' | '.join(r) + ' |' for r in rows[1:]]
    return '\n'.join(md)


def code_md(block):
    btn = block.select_one('.code-block-header-btn span')
    lang = btn.get_text().strip().lower() if btn else ''
    lang = LANG_FIX.get(lang, lang)
    content = block.select_one('.code-block-content')
    body = '\n'.join(line.get_text().replace(ZERO, '') for line in content.select('.ace-line')) if content else ''
    fence = backticks(body, 3)
    return f'{fence}{lang}\n{body}\n{fence}'


def blocks_to_md(soup):
    out = []
    h1 = soup.body.find('h1', recursive=False)
    if h1:
        out.append('# ' + ' '.join(h1.get_text().split()))
    for el in soup.body.select('[data-block-type]'):
        bt = el.get('data-block-type')
        if bt == 'table_cell':
            continue
        # 表格单元格 / 代码块内部的子块由所属块自己渲染
        if any(p.get('data-block-type') in ('table', 'code', 'callout') for p in el.find_parents(attrs={'data-block-type': True})):
            continue
        pad = '  ' * depth_of(el)
        if bt in ('heading1', 'heading2', 'heading3'):
            out.append('#' * int(bt[-1]) + ' ' + lines(el, sep=' '))
        elif bt == 'text':
            t = lines(el)
            if t.strip():
                out.append('\n'.join(pad + line for line in t.split('\n')))
        elif bt == 'bullet':
            out.append(pad + '- ' + lines(el, sep=' '))
        elif bt == 'ordered':
            mark = el.select_one('.order')
            out.append(pad + (mark.get_text().strip() if mark else '1.') + ' ' + lines(el, sep=' '))
        elif bt == 'code':
            out.append(code_md(el))
        elif bt == 'divider':
            out.append('---')
        elif bt == 'callout':
            out.append('\n'.join('> ' + inline(line) for line in el.select('.zone-container .ace-line')))
        elif bt == 'table':
            out.append(table_md(el))
    if not any(out[1:] if h1 else out):
        raise ValueError('未识别出可转换的飞书正文块，请检查导出的 HTML')
    return out


def convert(path):
    soup = BeautifulSoup(Path(path).read_text(encoding='utf-8-sig'), 'lxml')
    if soup.body is None:
        raise ValueError('HTML 中没有正文')
    chunks = blocks_to_md(soup)
    pieces = []
    previous_item = False
    for chunk in chunks:
        item = bool(re.match(r'^\s*(-|\d+\.)\s', chunk))
        if pieces:
            pieces.append('\n' if previous_item and item else '\n\n')
        pieces.append(chunk)
        previous_item = item
    return ''.join(pieces).strip() + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='将飞书正文 HTML 转为 Markdown')
    parser.add_argument('src', type=Path)
    parser.add_argument('dst', nargs='?', type=Path)
    args = parser.parse_args()
    dst = args.dst or args.src.with_suffix('.md')
    try:
        if dst.exists() and args.src.samefile(dst):
            parser.error('输出路径与输入文件相同')
        md = convert(args.src)
        with dst.open('x', encoding='utf-8', newline='\n') as output:
            output.write(md)
    except UnicodeDecodeError:
        parser.error('请将输入文件保存为 UTF-8 编码')
    except FileExistsError:
        parser.error(f'输出已存在，请另选路径：{dst}')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print('->', dst)
