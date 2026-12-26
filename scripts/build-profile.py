"""Rebuild local pixel assets and the banner: python scripts/build-profile.py.

Pixel font and original glyphs: Celio Junior, retro-profile-readme (MIT).
"""
from pathlib import Path
import html
import hashlib
import json
import re
import textwrap
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / 'scripts/pixel-glyphs.json').read_text())
FONT = GLYPHS['font_5x7']
FONT[':'] = ['.', '#', '.', '.', '#', '.', '.']
PAPER, INK, BLUE, LIGHT_BLUE = '#fbfaf6', '#1d1c1a', '#1846b8', '#9cc3f5'
MINT, LILAC, PEACH = '#7fd1ae', '#c3aef0', '#f9bd8f'
SECTION_COLORS = {'stack': MINT, 'projects': LILAC, 'social': PEACH}


def rect(x, y, w, h, color):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{color}"/>'


def pixels(rows, x, y, scale=1, colors=None):
    if colors is None:
        colors = {'#': INK, '*': BLUE, 'o': LIGHT_BLUE}
    return ''.join(rect(x + col * scale, y + row * scale, scale, scale, colors[c])
                   for row, line in enumerate(rows) for col, c in enumerate(line) if c in colors)


def text_width(value):
    return sum(len(FONT[c][0]) + 1 for c in value.upper()) - 1


def text(value, x, y, scale=1, color=INK):
    result = ''
    for c in value.upper():
        assert c in FONT, f'Unsupported pixel character: {c}'
        result += ''.join(rect(x + col * scale, y + row * scale, scale, scale, color)
                          for row, line in enumerate(FONT[c]) for col, p in enumerate(line) if p == '#')
        x += (len(FONT[c][0]) + 1) * scale
    return result


def svg(w, h, body, title, description=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges" role="img" '
            f'aria-labelledby="title desc"><title id="title">{html.escape(title)}</title>'
            f'<desc id="desc">{html.escape(description or title)}</desc>{body}</svg>\n')


def card(x, y, w, h):
    return (rect(x + 1, y, w - 2, h, INK) + rect(x, y + 1, w, h - 2, INK)
            + rect(x + 1, y + 1, w - 2, h - 2, PAPER)
            + rect(x + 1, y + 1, w - 2, 1, '#ffffff')
            + rect(x + w - 2, y + 1, 1, h - 2, '#b9b5aa')
            + rect(x + 1, y + h - 2, w - 2, 1, '#b9b5aa'))


def heading(title, color, number=None, scale=3):
    x = 21 if number else 6
    w = x + text_width(title) + 3
    body = card(0, 0, w, 16) + rect(1, 16, w, 1, INK) + rect(w, 1, 1, 16, INK)
    body += rect(x - 1, 8, text_width(title) + 2, 4, color) + text(title, x, 4)
    if number:
        body += text(number, 6, 4, color=BLUE)
    label = f'{number} {title}' if number else title
    return svg((w + 1) * scale, 17 * scale, f'<g transform="scale({scale})">{body}</g>', label)


def project_card(project, rows, w=440):
    lines = textwrap.wrap(project['description'], width=34)
    lang_y = 62 + rows * 22  # same row count for every card so grid rows line up
    h = lang_y + 34
    body = rect(6, 6, w - 6, h - 6, INK) + card(0, 0, w - 6, h - 6)
    body += rect(12, 12, w - 30, 28, SECTION_COLORS['projects']) + text(project['name'], 22, 19, 2)
    for i, line in enumerate(lines):
        assert text_width(line) * 1.8 <= w - 50, f'Project line too wide: {line}'
        body += text(line, 22, 54 + i * 22, 1.8)
    body += rect(22, lang_y, 12, 12, project.get('color', BLUE)) + text(project['language'], 42, lang_y, 1.8)
    return svg(w, h, body, project['name'], project['description'])


def resume_icon(label, lang):
    page = ['..###########.....', '..#ooooooooo##....', '..#o*******o#o#...',
            '..#ooooooooo####..'] + ['..#oooooooooooo#..'] * 5 + ['..#************#..'] * 8 + ['..##############..']
    page[5] = '..#o**********o#..'
    body = f'<g transform="scale(3)">{card(2, 2, 16, 16)}</g>'
    body += pixels(page, 12, 12, 2, {'#': INK, '*': BLUE, 'o': SECTION_COLORS['social']}) + text(lang, 19, 31, 2, color=PAPER)
    return svg(60, 60, body, label)


def banner(cfg, w, wrap, name, art, role_y, window_y):
    console = [
        '.############.', '.#oooooooooo#.', '.#o########o#.',
        '.#o#******#o#.', '.#o#*#**#*#o#.', '.#o#******#o#.',
        '.#o########o#.', '.#oooooooooo#.', '.#oo#ooooo*o#.',
        '.#o###oo*ooo#.', '.#oo#ooooooo#.', '.#oooo##oooo#.',
        '.############.',
    ]
    lines = []
    for paragraph in cfg['window']['paragraphs']:
        lines += textwrap.wrap(' '.join(paragraph), width=wrap) + ['']
    if not lines[-1]:
        lines.pop()
    body_y = window_y + 40
    height = body_y + len(lines) * 23 + 72
    body = rect(6, 6, w - 6, height - 6, INK) + card(0, 0, w - 6, height - 6)
    body += rect(18, 18, w - 42, 30, LIGHT_BLUE) + text('GABRZB / PROFILE', 30, 27, 2)
    body += text(cfg['name'], *name) + pixels(console, *art)
    body += text('FULL STACK DEVELOPER / BRAZIL', 38, role_y, 2)
    body += rect(18, window_y, w - 42, height - window_y - 24, INK)
    body += rect(21, window_y + 3, w - 48, height - window_y - 30, PAPER)
    body += rect(21, window_y + 3, w - 48, 25, '#e6e2d8') + text('ABOUT.TXT', 36, window_y + 11, 1.5)
    for x, color in [(w - 80, BLUE), (w - 62, LIGHT_BLUE), (w - 44, INK)]:
        body += rect(x, window_y + 11, 9, 9, color)
    for i, line in enumerate(lines):
        assert text_width(line) * 1.8 <= w - 90, 'Banner line exceeds window'
        body += text(line, 38, body_y + i * 23, 1.8)
    description = ' '.join(' '.join(p) for p in cfg['window']['paragraphs'])
    return svg(w, height, body, 'Gabriel Zaniqueli Beltrame - Full Stack Developer', description)


def build():
    cfg = json.loads((ROOT / 'profile.json').read_text(encoding='utf-8'))
    logos = json.loads((ROOT / 'scripts/logo-pixels.json').read_text(encoding='utf-8'))
    for item in cfg['stack']:
        logo = logos[item['id']]
        body = f'<g transform="scale(3)">{card(2, 2, 16, 16)}</g>'
        body += pixels(logo['rows'], 12, 12, scale=2, colors=logo['palette'])
        image = svg(60, 60, body, item['label'])
        path = f'imgs/icons/lang-{item["id"]}.svg'
        (ROOT / path).write_text(image, encoding='utf-8')

    images = {f'imgs/icons/resume-{lang.lower()}.svg': resume_icon(f'Resume ({lang})', lang)
              for lang in ('EN', 'PT')}
    for i, (key, title) in enumerate(cfg['sections'].items(), 1):
        images[f'imgs/headings/{key}.svg'] = heading(title, SECTION_COLORS[key], f'{i:02d}')
    for group in cfg['stack_groups']:
        images[f'imgs/headings/{group.lower().replace(" ", "-")}.svg'] = heading(group, SECTION_COLORS['stack'], scale=2)
    rows = max(len(textwrap.wrap(p['description'], width=34)) for p in cfg['projects'])
    for project in cfg['projects']:
        images[f'imgs/projects/{project["name"]}.svg'] = project_card(project, rows)
    for path, image in images.items():
        (ROOT / path).parent.mkdir(exist_ok=True)
        (ROOT / path).write_text(image, encoding='utf-8')

    (ROOT / 'imgs/banner.svg').write_text(
        banner(cfg, 900, 68, (36, 78, 7), (744, 66, 8), 148, 196), encoding='utf-8')
    (ROOT / 'imgs/banner-mobile.svg').write_text(
        banner(cfg, 440, 32, (36, 84, 5), (320, 64, 6), 156, 188), encoding='utf-8')
    description = ' '.join(' '.join(p) for p in cfg['window']['paragraphs'])
    md_path = ROOT / 'README.md'
    md = md_path.read_text(encoding='utf-8')
    banner_html = ('<p align="center">\n  <picture>\n    <source media="(max-width: 600px)" srcset="./imgs/banner-mobile.svg">\n    <img src="./imgs/banner.svg" '
              f'alt="{html.escape(description, quote=True)}" width="900">\n  </picture>\n</p>')
    if md.startswith('```text'):
        md = re.sub(r'\A```text\n.*?\n```', lambda _: banner_html, md, count=1, flags=re.S)
    else:
        md, count = re.subn(r'\A<p align="center">.*?</p>', lambda _: banner_html, md, count=1, flags=re.S)
        assert count == 1, 'Expected profile banner at the start of README'
    def versioned(match):
        attr, path = match.groups()
        assert (ROOT / path).is_file(), f'Missing image: {path}'
        if path.endswith('.svg'):
            ET.parse(ROOT / path)
        return f'{attr}="./{path}?v={hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]}"'
    md = re.sub(r'(src|srcset)="\./([^"?]+)(?:\?v=[a-f0-9]+)?"', versioned, md)
    md_path.write_text(md, encoding='utf-8')
    print('Built banner, icons, headings and project cards; SVGs and image references verified.')


if __name__ == '__main__':
    build()
