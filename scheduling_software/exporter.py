# -*- coding: utf-8 -*-
"""
导出模块
支持导出排班表为Excel和PDF格式
"""

from datetime import date
from typing import Dict, List
import os

from scheduler import ScheduleResult, POSITIONS, ALL_STAFF
from holidays import is_workday, get_holiday_name


def export_to_excel(result: ScheduleResult, filepath: str,
                    start_date: date, end_date: date) -> bool:
    """
    导出排班表为Excel格式
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("需要安装openpyxl库: pip install openpyxl")

    wb = Workbook()
    ws = wb.active
    ws.title = "排班表"

    # 样式定义
    header_font = Font(bold=True, size=12)
    title_font = Font(bold=True, size=14)
    center_align = Alignment(horizontal='center', vertical='center')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    weekend_fill = PatternFill(start_color='FFF0F0', end_color='FFF0F0', fill_type='solid')
    holiday_fill = PatternFill(start_color='FFFFD0', end_color='FFFFD0', fill_type='solid')
    header_fill = PatternFill(start_color='E0E0E0', end_color='E0E0E0', fill_type='solid')

    # 标题
    ws.merge_cells('A1:F1')
    ws['A1'] = f"排班表 ({start_date.strftime('%Y.%m.%d')} - {end_date.strftime('%Y.%m.%d')})"
    ws['A1'].font = title_font
    ws['A1'].alignment = center_align

    # 表头
    headers = ['日期', '星期', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
        cell.fill = header_fill

    # 数据行
    weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    row = 4
    for d in sorted(result.schedule.keys()):
        day_schedule = result.schedule[d]
        weekday = weekdays[d.weekday()]

        # 日期
        ws.cell(row=row, column=1, value=d.strftime('%Y-%m-%d'))
        ws.cell(row=row, column=2, value=weekday)

        # 岗位人员
        for col, pos in enumerate(POSITIONS, 3):
            person = day_schedule.get(pos, "-")
            ws.cell(row=row, column=col, value=person)

        # 应用样式
        is_weekend = d.weekday() >= 5
        holiday_name = get_holiday_name(d)

        for col in range(1, 7):
            cell = ws.cell(row=row, column=col)
            cell.alignment = center_align
            cell.border = thin_border
            if holiday_name:
                cell.fill = holiday_fill
            elif is_weekend:
                cell.fill = weekend_fill

        row += 1

    # 空行
    row += 1

    # 统计信息标题
    ws.merge_cells(f'A{row}:F{row}')
    ws.cell(row=row, column=1, value='统计信息')
    ws.cell(row=row, column=1).font = title_font
    ws.cell(row=row, column=1).alignment = center_align
    row += 1

    # 统计表头
    stat_headers = ['人员', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4', '总计']
    for col, header in enumerate(stat_headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
        cell.fill = header_fill
    row += 1

    # 统计数据
    for person in ALL_STAFF:
        ws.cell(row=row, column=1, value=person)
        person_stats = result.statistics.get(person, {})
        for col, pos in enumerate(POSITIONS, 2):
            count = person_stats.get(pos, 0)
            ws.cell(row=row, column=col, value=count)
        total = result.total_days.get(person, 0)
        ws.cell(row=row, column=6, value=total)

        for col in range(1, 7):
            cell = ws.cell(row=row, column=col)
            cell.alignment = center_align
            cell.border = thin_border
        row += 1

    # 工作日信息
    row += 1
    ws.cell(row=row, column=1, value=f'工作日数量: {result.workday_count}')

    # 调整列宽
    column_widths = [14, 8, 12, 12, 12, 14]
    for col, width in enumerate(column_widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width

    # 保存
    wb.save(filepath)
    return True


def export_to_pdf(result: ScheduleResult, filepath: str,
                  start_date: date, end_date: date) -> bool:
    """
    导出排班表为PDF格式
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch, cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        raise ImportError("需要安装reportlab库: pip install reportlab")

    # 尝试注册中文字体
    chinese_font_registered = False
    font_paths = [
        'C:/Windows/Fonts/simhei.ttf',  # Windows 黑体
        'C:/Windows/Fonts/simsun.ttc',  # Windows 宋体
        'C:/Windows/Fonts/msyh.ttc',    # Windows 微软雅黑
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',  # Linux
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',  # Linux Noto
        '/System/Library/Fonts/PingFang.ttc',  # macOS
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                chinese_font_registered = True
                break
            except Exception:
                continue

    if not chinese_font_registered:
        # 如果没有找到中文字体，使用内置字体（可能显示乱码）
        chinese_font = 'Helvetica'
    else:
        chinese_font = 'ChineseFont'

    # 创建PDF文档
    doc = SimpleDocTemplate(
        filepath,
        pagesize=landscape(A4),
        leftMargin=1*cm,
        rightMargin=1*cm,
        topMargin=1*cm,
        bottomMargin=1*cm
    )

    elements = []

    # 标题
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Title'],
        fontName=chinese_font,
        fontSize=16,
        alignment=1
    )
    title = Paragraph(
        f"排班表 ({start_date.strftime('%Y.%m.%d')} - {end_date.strftime('%Y.%m.%d')})",
        title_style
    )
    elements.append(title)
    elements.append(Spacer(1, 0.5*cm))

    # 排班表数据
    weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    table_data = [['日期', '星期', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4']]

    for d in sorted(result.schedule.keys()):
        day_schedule = result.schedule[d]
        weekday = weekdays[d.weekday()]
        row = [
            d.strftime('%Y-%m-%d'),
            weekday,
            day_schedule.get('选题岗1', '-'),
            day_schedule.get('选题岗2', '-'),
            day_schedule.get('编辑岗3', '-'),
            day_schedule.get('审核机动岗4', '-')
        ]
        table_data.append(row)

    # 创建表格
    table = Table(table_data, colWidths=[3*cm, 2*cm, 2.5*cm, 2.5*cm, 2.5*cm, 3*cm])

    # 表格样式
    table_style = TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), chinese_font),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWHEIGHT', (0, 0), (-1, -1), 0.6*cm),
    ])

    # 周末和节假日背景色
    for i, d in enumerate(sorted(result.schedule.keys()), 1):
        if d.weekday() >= 5:  # 周末
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.Color(1.0, 0.95, 0.95))
        if get_holiday_name(d):  # 节假日
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.Color(1.0, 1.0, 0.85))

    table.setStyle(table_style)
    elements.append(table)

    elements.append(Spacer(1, 1*cm))

    # 统计表
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Heading2'],
        fontName=chinese_font,
        fontSize=12,
        alignment=1
    )
    elements.append(Paragraph("统计信息", subtitle_style))
    elements.append(Spacer(1, 0.3*cm))

    stat_data = [['人员', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4', '总计']]
    for person in ALL_STAFF:
        person_stats = result.statistics.get(person, {})
        row = [
            person,
            str(person_stats.get('选题岗1', 0)),
            str(person_stats.get('选题岗2', 0)),
            str(person_stats.get('编辑岗3', 0)),
            str(person_stats.get('审核机动岗4', 0)),
            str(result.total_days.get(person, 0))
        ]
        stat_data.append(row)

    stat_table = Table(stat_data, colWidths=[2.5*cm, 2*cm, 2*cm, 2*cm, 3*cm, 2*cm])
    stat_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), chinese_font),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWHEIGHT', (0, 0), (-1, -1), 0.5*cm),
    ]))
    elements.append(stat_table)

    elements.append(Spacer(1, 0.5*cm))

    # 工作日信息
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontName=chinese_font,
        fontSize=10
    )
    elements.append(Paragraph(f"工作日数量: {result.workday_count}", info_style))

    # 生成PDF
    doc.build(elements)
    return True


if __name__ == "__main__":
    # 测试导出功能
    from scheduler import Scheduler, format_schedule_table
    from datetime import date

    scheduler = Scheduler(date(2026, 1, 26), date(2026, 2, 1))

    # 添加约束
    scheduler.add_unavailable_date("黄婧蕾", date(2026, 1, 28))
    scheduler.add_unavailable_date("黄婧蕾", date(2026, 2, 1))
    scheduler.add_unavailable_date("郑兰茜", date(2026, 2, 1))

    all_dates = [date(2026, 1, 26), date(2026, 1, 27), date(2026, 1, 28),
                 date(2026, 1, 29), date(2026, 1, 30), date(2026, 1, 31), date(2026, 2, 1)]
    linwenhui_dates = {date(2026, 1, 26), date(2026, 1, 29), date(2026, 1, 30), date(2026, 2, 1)}

    for d in all_dates:
        if d not in linwenhui_dates:
            scheduler.add_unavailable_date("林文慧", d)

    result = scheduler.generate_schedule_with_retry(20)

    if result.success:
        print("导出Excel...")
        export_to_excel(result, "test_schedule.xlsx", date(2026, 1, 26), date(2026, 2, 1))
        print("Excel导出成功!")

        print("导出PDF...")
        try:
            export_to_pdf(result, "test_schedule.pdf", date(2026, 1, 26), date(2026, 2, 1))
            print("PDF导出成功!")
        except ImportError as e:
            print(f"PDF导出失败: {e}")
