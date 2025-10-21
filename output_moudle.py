import json
import csv
import os
from datetime import datetime 

from reportlab.lib.pagesizes import landscape, A4
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


    
def convert_to_csv(json_data):

    # 1. 检查数据是否为空或不是列表
    if not json_data or not isinstance(json_data, list):
        print("❌ JSON 单词数据为空或格式不正确（应为列表）！")
        return
    # 2. 检查列表是否为空
    if not json_data:
        print("❌ JSON 列表为空，没有单词可转换！")
        return
    
    # 创建CSV输出目录
    csv_dir = "csv_output"
    if not os.path.exists(csv_dir):
        os.makedirs(csv_dir)
        
    headers = list(json_data[0].keys())
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d_%H-%M")
    csv_filename = os.path.join(csv_dir, f'words_list_{timestamp_str}.csv')
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as f_csv:
            writer = csv.DictWriter(f_csv, fieldnames=headers)
            writer.writeheader()

            # 遍历 JSON 数据的每一行，并写入 CSV
            for row in json_data:
                writer.writerow(row)

            # 在最后一行添加产品信息
            product_info = {}
            # 填充空值到所有列，只在最后两列添加信息
            for i, header in enumerate(headers):
                if i == len(headers) - 2:  # 倒数第二列
                    product_info[header] = "product by 17s11"
                elif i == len(headers) - 1:  # 最后一列
                    product_info[header] = "https://github.com/17s11"
                else:
                    product_info[header] = ""
            writer.writerow(product_info)

        print(f"✅ 成功！ 单词表名为： {csv_filename}！")

    except IOError as e:
        print(f"❌ 单词写入 CSV 文件时出错: {e}")
    except Exception as e:
        print(f"❌ 发生未知错误: {e}")



def generate_vocabulary_pdf(
    json_data,
    output_path=None,
    title="Youdao_Crawler_Wordlist",
    subtitle=f"生成于{datetime.now().strftime("%Y-%m-%d_%H-%M")}",
    author_name="product by 17s11",
    github_url="https://github.com/17s11"
):
    """
    生成 A4 横向 PDF 词汇表，解决 Windows 中文黑条问题，使用系统微软雅黑字体。
    行距紧凑，主标题右下角带副标题。
    """
    
    # 创建PDF输出目录
    pdf_dir = "pdf_output"
    if not os.path.exists(pdf_dir):
        os.makedirs(pdf_dir)
    
    # 如果未提供输出路径，则生成默认路径
    if output_path is None:
        output_path = os.path.join(pdf_dir, f"words_list_{datetime.now().strftime("%Y-%m-%d_%H-%M")}.pdf")
    else:
        output_path = os.path.join(pdf_dir, os.path.basename(output_path))

    # === 字体注册：优先尝试微软雅黑（Windows），否则回退 ===
    font_name = "MicrosoftYaHei"
    font_path = "C:/Windows/Fonts/msyh.ttc"

    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
            pdfmetrics.registerFont(TTFont("MicrosoftYaHei-Bold", "C:/Windows/Fonts/msyhbd.ttc"))
            base_font = font_name
            wide_font = "MicrosoftYaHei-Bold"
            print("✅ 已加载系统字体：微软雅黑")
        except Exception as e:
            print(f"⚠️ 字体加载失败: {e}")
            base_font = "Helvetica"
    else:
        print("⚠️ 未找到微软雅黑字体，尝试使用默认字体（中文可能显示异常）")
        base_font = "Helvetica"

    PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)
    MARGIN = 0.4 * inch
    usable_width = PAGE_WIDTH - 2 * MARGIN

    def add_footer(canvas, doc):
        canvas.saveState()
        footer_text = f"{author_name} | {github_url}"
        canvas.setFont("Helvetica", 7)  # 页脚用英文无问题
        canvas.setFillColor(colors.grey)
        canvas.drawString(MARGIN, 0.25 * inch, footer_text)
        canvas.restoreState()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=0.6 * inch,
        bottomMargin=0.5 * inch
    )

    # 样式：紧凑 + 使用中文字体
    title_style = ParagraphStyle(
        'Title',
        fontName=wide_font,
        fontSize=16,
        leading=18,
        spaceAfter=4,
        alignment=1
    )
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontName=base_font,
        fontSize=9,
        leading=10,
        spaceBefore=-12,
        alignment=2
    )
    word_style = ParagraphStyle(
        'WordStyle',
        fontName=wide_font,
        fontSize=10,
        leading=12,
        spaceAfter=3,
    )
    def_style = ParagraphStyle(
        'DefStyle',
        fontName=base_font,
        fontSize=9,
        leading=12,
        spaceAfter=5,
    )

    story = []
    story.append(Paragraph(title, title_style))
    story.append(Paragraph(subtitle, subtitle_style))
    story.append(Spacer(1, 5))

    table_data = [["Word", "Definition"]]
    for item in json_data:
        word_para = Paragraph(item["word"], word_style)
        def_para = Paragraph(item["definition"].replace("\n", "<br/>"), def_style)
        table_data.append([word_para, def_para])

    col_widths = [usable_width * 0.3, usable_width * 0.7]
    table = Table(table_data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.93, 0.93, 0.93)),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), base_font),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    story.append(table)
    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)

    print(f"✅ PDF 已生成：{output_path}")





