"""
Generate a PDF for a generic short article to exercise the ingestion pipeline.

This fixture intentionally uses neutral, non-technical placeholder content so
that the test can validate the full PDF -> Markdown -> Chunk -> Embedding
pipeline on a short, non-technical document. The text is purely synthetic
and does not reference any real person, product, or service.
"""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image,
)
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
import os


def register_chinese_font():
    """Register a Chinese font for PDF generation."""
    # Try to find a Chinese font on the system
    font_paths = [
        # Windows fonts
        "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
        "C:/Windows/Fonts/simsun.ttc",  # 宋体
        "C:/Windows/Fonts/simhei.ttf",  # 黑体
        # Mac fonts
        "/System/Library/Fonts/PingFang.ttc",
        # Linux fonts
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                return 'ChineseFont'
            except Exception:
                continue

    # Fallback to Helvetica if no Chinese font found
    return 'Helvetica'


def get_image_paths():
    """Get paths for the external images (optional)."""
    script_dir = Path(__file__).parent
    sample_docs_dir = script_dir / "sample_documents"

    return {
        'figure_a': sample_docs_dir / "design_thinking.png",
        'figure_b': sample_docs_dir / "project_intro.png",
    }


def generate_blogger_intro_pdf(output_path):
    """Generate a PDF document with a short, generic short-article layout."""

    # Register Chinese font
    chinese_font = register_chinese_font()

    # Create the PDF document
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=30,
    )

    # Container for the 'Flowable' objects
    elements = []

    # Define styles
    styles = getSampleStyleSheet()

    # Custom styles with Chinese font
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontName=chinese_font,
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=TA_CENTER,
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontName=chinese_font,
        fontSize=16,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        spaceBefore=20,
    )

    subheading_style = ParagraphStyle(
        'CustomSubHeading',
        parent=styles['Heading3'],
        fontName=chinese_font,
        fontSize=13,
        textColor=colors.HexColor('#34495e'),
        spaceAfter=8,
        spaceBefore=12,
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontName=chinese_font,
        fontSize=11,
        leading=16,
        alignment=TA_JUSTIFY,
        spaceAfter=8,
    )

    list_style = ParagraphStyle(
        'ListStyle',
        parent=styles['BodyText'],
        fontName=chinese_font,
        fontSize=11,
        leftIndent=20,
        spaceAfter=8,
        leading=16,
    )

    # ==================== 封面页 ====================
    elements.append(Spacer(1, 1.5 * inch))
    elements.append(Paragraph("示例短文：内容管理系统介绍", title_style))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph("项目说明与字段概览", heading_style))
    elements.append(Spacer(1, 0.5 * inch))

    # 封面信息表格
    cover_data = [
        ['文档类型:', '示例短文（非技术内容）'],
        ['用途:', '摄取管线测试用例'],
        ['领域:', '内容管理'],
        ['文档版本:', 'v1'],
    ]
    cover_table = Table(cover_data, colWidths=[1.5 * inch, 3.5 * inch])
    cover_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), chinese_font),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
    ]))
    elements.append(cover_table)
    elements.append(PageBreak())

    # ==================== 第一部分：背景 ====================
    elements.append(Paragraph("1. 背景介绍", heading_style))

    intro_text = """
    内容管理系统（CMS）是一类用于创建、编辑、组织与发布数字内容的软件。
    它被广泛应用于企业内部知识库、媒体发布、电子商务以及产品文档等场景。
    """
    elements.append(Paragraph(intro_text.strip(), body_style))

    achievement_text = """
    在典型的 CMS 工作流中，作者负责撰写内容，编辑负责审校与排版，运营负责
    分类与发布，读者则通过门户或检索接口获取信息。
    """
    elements.append(Paragraph(achievement_text.strip(), body_style))

    elements.append(Spacer(1, 0.3 * inch))

    # ==================== 第二部分：内容概览 ====================
    elements.append(Paragraph("2. 内容概览", heading_style))

    notes_intro = """
    本示例文档用于演示非技术类短文档在摄取管线中的处理方式。文本被设计为
    较短的段落，便于验证分块策略对短文档的兼容情况。
    """
    elements.append(Paragraph(notes_intro.strip(), body_style))

    design_concept = """
    示例内容采用<b>通俗易懂的描述</b>，避免引入特定技术术语。这样可以验证
    摄取管线在面对自然语言段落时的稳健性，例如分块边界、标题识别等。
    """
    elements.append(Paragraph(design_concept.strip(), body_style))

    elements.append(Spacer(1, 0.2 * inch))

    # ==================== 内容详解 ====================
    elements.append(Paragraph("内容包括：", subheading_style))

    # 2.1 段落一
    elements.append(Paragraph("<b>2.1 段落示例一</b>", body_style))
    section1 = """
    第一段示例文字用于验证段落级别的分块行为。它包含若干完整的句子，
    长度适中，可被分块器正确识别为单个 Chunk。
    """
    elements.append(Paragraph(section1.strip(), list_style))

    # 2.2 段落二
    elements.append(Paragraph("<b>2.2 段落示例二</b>", body_style))
    section2 = """
    第二段示例文字用于验证列表与并列结构。它由若干并列要点组成，
    检查分块器对短句列表的切分结果。
    """
    elements.append(Paragraph(section2.strip(), list_style))

    # 2.3 段落三
    elements.append(Paragraph("<b>2.3 段落示例三</b>", body_style))
    section3 = """
    第三段示例文字用于验证多段之间的语义连贯性。它模拟真实文档中
    多段并列的结构，并验证检索时能否基于关键词命中相关段落。
    """
    elements.append(Paragraph(section3.strip(), list_style))

    # 2.4 段落四
    elements.append(Paragraph("<b>2.4 段落示例四</b>", body_style))
    section4 = """
    第四段示例文字用于验证收束段落的处理。文档结尾通常包含总结性
    描述或联系方式占位，示例中也以一段简短文字代替。
    """
    elements.append(Paragraph(section4.strip(), list_style))

    # 2.5 段落五
    elements.append(Paragraph("<b>2.5 段落示例五</b>", body_style))
    section5 = """
    第五段示例文字用于进一步增加文档长度，使分块数量大于 1，
    验证分块器在文档稍长情况下的行为。
    """
    elements.append(Paragraph(section5.strip(), list_style))

    elements.append(Spacer(1, 0.2 * inch))

    elements.append(PageBreak())

    # ==================== 图片1：示意图 ====================
    elements.append(Paragraph("图片1：示意图", heading_style))

    # Get image paths
    image_paths = get_image_paths()

    # Add first image (use external image)
    figure_a_path = image_paths['figure_a']
    if figure_a_path.exists():
        img_flowable1 = Image(str(figure_a_path), width=5 * inch, height=3 * inch)
        elements.append(img_flowable1)
    else:
        elements.append(Paragraph(f"[图片未找到: {figure_a_path}]", body_style))

    elements.append(PageBreak())

    # ==================== 图片2：示意图 ====================
    elements.append(Paragraph("图片2：示意图", heading_style))

    # Add second image (use external image)
    figure_b_path = image_paths['figure_b']
    if figure_b_path.exists():
        img_flowable2 = Image(str(figure_b_path), width=5 * inch, height=3 * inch)
        elements.append(img_flowable2)
    else:
        elements.append(Paragraph(f"[图片未找到: {figure_b_path}]", body_style))

    # Build the PDF
    doc.build(elements)
    print(f"PDF generated successfully: {output_path}")


def main():
    """Main function to generate the fixture PDF."""
    # Get the output path
    output_dir = Path(__file__).parent / "sample_documents"
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "blogger_intro.pdf"

    # Generate the PDF
    generate_blogger_intro_pdf(output_path)


if __name__ == "__main__":
    main()
