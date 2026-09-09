#!/usr/bin/env python3
"""Render the revised manuscript and supplementary report into one local PDF."""
from pathlib import Path
from html import escape
import re

from bs4 import BeautifulSoup, NavigableString
import markdown
import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                               SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / 'paper'
OUT = PAPER / 'risk-calibrated-semantic-navigation.pdf'


def inline(tag):
    if isinstance(tag, NavigableString):
        return escape(str(tag))
    children = ''.join(inline(c) for c in tag.children)
    if tag.name in ['strong', 'b']:
        return f'<b>{children}</b>'
    if tag.name in ['em', 'i']:
        return f'<i>{children}</i>'
    if tag.name == 'code':
        return f'<font face="Mono" size="8">{children}</font>'
    if tag.name == 'a':
        href = tag.get('href', '')
        return f'<a href="{escape(href, quote=True)}" color="#147D92">{children}</a>'
    if tag.name == 'br':
        return '<br/>'
    return children


def main():
    font_root = Path('/usr/share/fonts/truetype/dejavu')
    for name, filename in [('Body', 'DejaVuSans'), ('BodyBold', 'DejaVuSans-Bold'),
                           ('BodyItalic', 'DejaVuSans-Oblique'), ('Mono', 'DejaVuSansMono')]:
        pdfmetrics.registerFont(TTFont(name, str(font_root / f'{filename}.ttf')))
    pdfmetrics.registerFontFamily('Body', normal='Body', bold='BodyBold', italic='BodyItalic', boldItalic='BodyBold')
    body = ParagraphStyle('Body', fontName='Body', fontSize=9.5, leading=14, spaceAfter=8,
                          textColor=colors.HexColor('#102A43'), splitLongWords=True)
    headings = {n: ParagraphStyle(n, parent=body, fontName='BodyBold',
                    fontSize=size, leading=size+5, spaceBefore=14, spaceAfter=8, keepWithNext=True)
                for n, size in [('h1', 16), ('h2', 12), ('h3', 10)]}
    caption = ParagraphStyle('Caption', parent=body, fontSize=8, leading=11, textColor=colors.HexColor('#486581'))
    cell_style = ParagraphStyle('Cell', parent=body, fontSize=7.3, leading=10, spaceAfter=0)
    width = A4[0]-96
    story = []

    def add_markdown(text, base):
        soup = BeautifulSoup(markdown.markdown(text, extensions=['tables', 'fenced_code']), 'html.parser')
        for element in soup.children:
            if isinstance(element, NavigableString):
                continue
            if element.name in headings:
                story.append(Paragraph(inline(element), headings[element.name]))
            elif element.name == 'p' and element.find('img'):
                image = element.find('img')
                path = (base / image['src']).resolve()
                im = Image(str(path))
                scale = min(width/im.imageWidth, 340/im.imageHeight)
                im.drawWidth, im.drawHeight = im.imageWidth*scale, im.imageHeight*scale
                story.append(KeepTogether([im, Spacer(1, 5), Paragraph(escape(image.get('alt', '')), caption), Spacer(1, 9)]))
            elif element.name in ['p', 'blockquote']:
                story.append(Paragraph(inline(element), body))
            elif element.name in ['ul', 'ol']:
                for i, item in enumerate(element.find_all('li', recursive=False)):
                    prefix = f'{i+1}. ' if element.name == 'ol' else '• '
                    story.append(Paragraph(prefix+inline(item), body))
            elif element.name == 'table':
                rows = [[Paragraph(inline(c), cell_style) for c in row.find_all(['th','td'])]
                        for row in element.find_all('tr')]
                table = Table(rows, colWidths=[width/len(rows[0])]*len(rows[0]), repeatRows=1)
                table.setStyle(TableStyle([
                    ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6EEF3')),
                    ('VALIGN',(0,0),(-1,-1),'TOP'), ('BOTTOMPADDING',(0,0),(-1,-1),6),
                    ('TOPPADDING',(0,0),(-1,-1),6),
                    ('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#9FB3C8'))]))
                story.extend([table, Spacer(1, 12)])
            elif element.name == 'pre':
                story.append(Paragraph(escape(element.get_text()).replace('\n','<br/>'), cell_style))

    raw = (PAPER/'manuscript.md').read_text()
    _, front, content = raw.split('---', 2)
    meta = yaml.safe_load(front)
    title = ParagraphStyle('Title', parent=body, fontName='BodyBold', fontSize=21, leading=27, spaceAfter=16)
    story.extend([Paragraph(escape(meta['title']), title),
                  Paragraph(escape(meta['author']), body), Paragraph(escape(meta['date']), caption), Spacer(1, 18)])
    add_markdown(content, PAPER)
    for name in ['supplementary-review.md', 'posterior-clock-validation.md',
                 'limitations-resolution.md', 'reviewer-revision.md']:
        supplement = PAPER/name
        if supplement.exists():
            story.append(PageBreak())
            if name in ['supplementary-review.md', 'posterior-clock-validation.md']:
                story.append(Paragraph(
                    'Historical supplement, preserved from 8 September 2026. Statements about '
                    'unfinished sampling or future experiments describe that stage. The completed '
                    'independent sampler and 48-map study appear in sections 4.8-4.9 and the prospective supplement.',
                    caption))
            add_markdown(supplement.read_text(), PAPER)

    def footer(canvas, doc):
        canvas.setFont('Body', 7)
        canvas.setFillColor(colors.HexColor('#627D98'))
        canvas.drawString(48, 26, 'Risk-calibrated navigation | Reviewer-response revision, 9 September 2026')
        canvas.drawRightString(A4[0]-48, 26, str(doc.page))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=48, rightMargin=48,
                            topMargin=44, bottomMargin=44, title=meta['title'], author=meta['author'])
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUT)


if __name__ == '__main__':
    main()
