# -*- coding: utf-8 -*-
"""
GUI界面模块
使用PyQt5实现排班软件的图形界面
"""

import sys
import os
from datetime import date, timedelta
from typing import Dict, List, Set

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QDateEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QGroupBox, QGridLayout, QCheckBox, QMessageBox, QFileDialog,
    QComboBox, QScrollArea, QFrame, QSplitter, QTextEdit, QHeaderView,
    QCalendarWidget, QDialog, QDialogButtonBox, QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor, QBrush

from scheduler import Scheduler, ScheduleResult, POSITIONS, ALL_STAFF, format_schedule_table
from exporter import export_to_excel, export_to_pdf
from holidays import is_workday, get_holiday_name, count_workdays


class DateSelectionDialog(QDialog):
    """日期选择对话框"""

    def __init__(self, parent, person: str, start_date: date, end_date: date,
                 current_unavailable: Set[date], current_required: Set[date]):
        super().__init__(parent)
        self.person = person
        self.start_date = start_date
        self.end_date = end_date
        self.unavailable_dates = set(current_unavailable)
        self.required_dates = set(current_required)

        self.setWindowTitle(f"设置 {person} 的特殊日期")
        self.setMinimumSize(500, 400)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 说明
        info_label = QLabel(
            f"为 {self.person} 设置特殊日期：\n"
            "- 勾选"不排班"表示该日期不安排此人\n"
            "- 勾选"必须排班"表示该日期必须安排此人"
        )
        info_label.setStyleSheet("color: #666; margin-bottom: 10px;")
        layout.addWidget(info_label)

        # 日期列表
        self.date_list = QTableWidget()
        self.date_list.setColumnCount(4)
        self.date_list.setHorizontalHeaderLabels(['日期', '星期', '不排班', '必须排班'])
        self.date_list.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # 填充日期
        current = self.start_date
        dates = []
        while current <= self.end_date:
            dates.append(current)
            current += timedelta(days=1)

        self.date_list.setRowCount(len(dates))
        weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

        self.unavailable_checkboxes = {}
        self.required_checkboxes = {}

        for row, d in enumerate(dates):
            # 日期
            date_item = QTableWidgetItem(d.strftime('%Y-%m-%d'))
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
            self.date_list.setItem(row, 0, date_item)

            # 星期
            weekday_item = QTableWidgetItem(weekdays[d.weekday()])
            weekday_item.setFlags(weekday_item.flags() & ~Qt.ItemIsEditable)
            if d.weekday() >= 5:
                weekday_item.setBackground(QBrush(QColor(255, 240, 240)))
            self.date_list.setItem(row, 1, weekday_item)

            # 不排班复选框
            unavailable_widget = QWidget()
            unavailable_layout = QHBoxLayout(unavailable_widget)
            unavailable_layout.setAlignment(Qt.AlignCenter)
            unavailable_layout.setContentsMargins(0, 0, 0, 0)
            unavailable_cb = QCheckBox()
            unavailable_cb.setChecked(d in self.unavailable_dates)
            unavailable_cb.stateChanged.connect(
                lambda state, date=d: self.on_unavailable_changed(date, state)
            )
            unavailable_layout.addWidget(unavailable_cb)
            self.date_list.setCellWidget(row, 2, unavailable_widget)
            self.unavailable_checkboxes[d] = unavailable_cb

            # 必须排班复选框
            required_widget = QWidget()
            required_layout = QHBoxLayout(required_widget)
            required_layout.setAlignment(Qt.AlignCenter)
            required_layout.setContentsMargins(0, 0, 0, 0)
            required_cb = QCheckBox()
            required_cb.setChecked(d in self.required_dates)
            required_cb.stateChanged.connect(
                lambda state, date=d: self.on_required_changed(date, state)
            )
            required_layout.addWidget(required_cb)
            self.date_list.setCellWidget(row, 3, required_widget)
            self.required_checkboxes[d] = required_cb

        layout.addWidget(self.date_list)

        # 按钮
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def on_unavailable_changed(self, d: date, state: int):
        if state == Qt.Checked:
            self.unavailable_dates.add(d)
            # 取消"必须排班"
            if d in self.required_dates:
                self.required_dates.discard(d)
                self.required_checkboxes[d].setChecked(False)
        else:
            self.unavailable_dates.discard(d)

    def on_required_changed(self, d: date, state: int):
        if state == Qt.Checked:
            self.required_dates.add(d)
            # 取消"不排班"
            if d in self.unavailable_dates:
                self.unavailable_dates.discard(d)
                self.unavailable_checkboxes[d].setChecked(False)
        else:
            self.required_dates.discard(d)


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("排班软件 v1.0")
        self.setMinimumSize(1000, 700)

        # 数据
        self.schedule_result: ScheduleResult = None
        self.unavailable_dates: Dict[str, Set[date]] = {p: set() for p in ALL_STAFF}
        self.required_dates: Dict[str, Set[date]] = {p: set() for p in ALL_STAFF}

        self.init_ui()

    def init_ui(self):
        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QHBoxLayout(central_widget)

        # 左侧面板 - 设置
        left_panel = QWidget()
        left_panel.setMaximumWidth(350)
        left_layout = QVBoxLayout(left_panel)

        # 日期设置组
        date_group = QGroupBox("排班日期")
        date_layout = QGridLayout(date_group)

        date_layout.addWidget(QLabel("开始日期:"), 0, 0)
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        self.start_date_edit.dateChanged.connect(self.on_date_changed)
        date_layout.addWidget(self.start_date_edit, 0, 1)

        date_layout.addWidget(QLabel("结束日期:"), 1, 0)
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate().addDays(6))
        self.end_date_edit.dateChanged.connect(self.on_date_changed)
        date_layout.addWidget(self.end_date_edit, 1, 1)

        # 快速选择
        date_layout.addWidget(QLabel("快速选择:"), 2, 0)
        quick_combo = QComboBox()
        quick_combo.addItems(["自定义", "1周", "2周", "3周", "1个月"])
        quick_combo.currentIndexChanged.connect(self.on_quick_select)
        date_layout.addWidget(quick_combo, 2, 1)

        # 工作日信息
        self.workday_label = QLabel("工作日: 计算中...")
        date_layout.addWidget(self.workday_label, 3, 0, 1, 2)

        left_layout.addWidget(date_group)

        # 人员特殊需求组
        staff_group = QGroupBox("人员特殊需求")
        staff_layout = QVBoxLayout(staff_group)

        staff_info = QLabel(
            "点击人员名字设置特殊日期\n"
            "• 林文慧只能排审核机动岗4\n"
            "• 审核机动岗4仅限林文慧/黄婧蕾/郑兰茜"
        )
        staff_info.setStyleSheet("color: #666; font-size: 10px; margin-bottom: 5px;")
        staff_layout.addWidget(staff_info)

        self.staff_buttons = {}
        for person in ALL_STAFF:
            btn = QPushButton(person)
            btn.clicked.connect(lambda checked, p=person: self.open_date_dialog(p))
            staff_layout.addWidget(btn)
            self.staff_buttons[person] = btn

        left_layout.addWidget(staff_group)

        # 操作按钮组
        action_group = QGroupBox("操作")
        action_layout = QVBoxLayout(action_group)

        generate_btn = QPushButton("生成排班表")
        generate_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; "
            "font-weight: bold; padding: 10px; }"
            "QPushButton:hover { background-color: #45a049; }"
        )
        generate_btn.clicked.connect(self.generate_schedule)
        action_layout.addWidget(generate_btn)

        export_layout = QHBoxLayout()
        export_excel_btn = QPushButton("导出Excel")
        export_excel_btn.clicked.connect(self.export_excel)
        export_layout.addWidget(export_excel_btn)

        export_pdf_btn = QPushButton("导出PDF")
        export_pdf_btn.clicked.connect(self.export_pdf)
        export_layout.addWidget(export_pdf_btn)

        action_layout.addLayout(export_layout)

        clear_btn = QPushButton("清除特殊需求")
        clear_btn.clicked.connect(self.clear_constraints)
        action_layout.addWidget(clear_btn)

        left_layout.addWidget(action_group)

        left_layout.addStretch()
        main_layout.addWidget(left_panel)

        # 右侧面板 - 结果显示
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # 排班表
        schedule_group = QGroupBox("排班表")
        schedule_layout = QVBoxLayout(schedule_group)

        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(6)
        self.schedule_table.setHorizontalHeaderLabels(
            ['日期', '星期', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4']
        )
        self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        schedule_layout.addWidget(self.schedule_table)

        right_layout.addWidget(schedule_group)

        # 统计信息
        stats_group = QGroupBox("统计信息")
        stats_layout = QVBoxLayout(stats_group)

        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(6)
        self.stats_table.setHorizontalHeaderLabels(
            ['人员', '选题岗1', '选题岗2', '编辑岗3', '审核机动岗4', '总计']
        )
        self.stats_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.stats_table.setMaximumHeight(200)
        stats_layout.addWidget(self.stats_table)

        right_layout.addWidget(stats_group)

        # 消息
        self.message_label = QLabel("")
        self.message_label.setStyleSheet("color: #666; padding: 5px;")
        right_layout.addWidget(self.message_label)

        main_layout.addWidget(right_panel)

        # 更新工作日显示
        self.update_workday_info()

    def on_date_changed(self):
        """日期改变时更新工作日信息"""
        self.update_workday_info()

    def update_workday_info(self):
        """更新工作日信息显示"""
        start = self.get_start_date()
        end = self.get_end_date()
        if start and end and start <= end:
            workdays = count_workdays(start, end)
            total_days = (end - start).days + 1
            self.workday_label.setText(f"工作日: {workdays} 天 (共 {total_days} 天)")
        else:
            self.workday_label.setText("工作日: 请选择有效日期")

    def on_quick_select(self, index: int):
        """快速选择日期范围"""
        if index == 0:  # 自定义
            return

        start = self.get_start_date()
        if index == 1:  # 1周
            end = start + timedelta(days=6)
        elif index == 2:  # 2周
            end = start + timedelta(days=13)
        elif index == 3:  # 3周
            end = start + timedelta(days=20)
        elif index == 4:  # 1个月
            end = start + timedelta(days=29)

        self.end_date_edit.setDate(QDate(end.year, end.month, end.day))

    def get_start_date(self) -> date:
        """获取开始日期"""
        qdate = self.start_date_edit.date()
        return date(qdate.year(), qdate.month(), qdate.day())

    def get_end_date(self) -> date:
        """获取结束日期"""
        qdate = self.end_date_edit.date()
        return date(qdate.year(), qdate.month(), qdate.day())

    def open_date_dialog(self, person: str):
        """打开日期选择对话框"""
        start = self.get_start_date()
        end = self.get_end_date()

        if start > end:
            QMessageBox.warning(self, "错误", "开始日期不能大于结束日期")
            return

        dialog = DateSelectionDialog(
            self, person, start, end,
            self.unavailable_dates[person],
            self.required_dates[person]
        )

        if dialog.exec_() == QDialog.Accepted:
            self.unavailable_dates[person] = dialog.unavailable_dates
            self.required_dates[person] = dialog.required_dates
            self.update_staff_button(person)

    def update_staff_button(self, person: str):
        """更新人员按钮显示"""
        unavail_count = len(self.unavailable_dates[person])
        req_count = len(self.required_dates[person])

        text = person
        if unavail_count > 0 or req_count > 0:
            text += f" (不排{unavail_count}, 必排{req_count})"

        self.staff_buttons[person].setText(text)

    def clear_constraints(self):
        """清除所有特殊需求"""
        for person in ALL_STAFF:
            self.unavailable_dates[person] = set()
            self.required_dates[person] = set()
            self.staff_buttons[person].setText(person)

        QMessageBox.information(self, "提示", "已清除所有特殊需求")

    def generate_schedule(self):
        """生成排班表"""
        start = self.get_start_date()
        end = self.get_end_date()

        if start > end:
            QMessageBox.warning(self, "错误", "开始日期不能大于结束日期")
            return

        # 创建排班器
        scheduler = Scheduler(start, end)

        # 添加约束
        for person in ALL_STAFF:
            for d in self.unavailable_dates[person]:
                scheduler.add_unavailable_date(person, d)
            for d in self.required_dates[person]:
                scheduler.add_required_date(person, d)

        # 生成排班
        self.schedule_result = scheduler.generate_schedule_with_retry(30)

        if self.schedule_result.success:
            self.display_schedule()
            self.message_label.setText(self.schedule_result.message)
            self.message_label.setStyleSheet("color: green; padding: 5px;")
        else:
            QMessageBox.warning(self, "排班失败", self.schedule_result.message)
            self.message_label.setText(self.schedule_result.message)
            self.message_label.setStyleSheet("color: red; padding: 5px;")

    def display_schedule(self):
        """显示排班结果"""
        if not self.schedule_result or not self.schedule_result.success:
            return

        result = self.schedule_result
        weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

        # 排班表
        dates = sorted(result.schedule.keys())
        self.schedule_table.setRowCount(len(dates))

        for row, d in enumerate(dates):
            day_schedule = result.schedule[d]

            # 日期
            date_item = QTableWidgetItem(d.strftime('%Y-%m-%d'))
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
            self.schedule_table.setItem(row, 0, date_item)

            # 星期
            weekday_item = QTableWidgetItem(weekdays[d.weekday()])
            weekday_item.setFlags(weekday_item.flags() & ~Qt.ItemIsEditable)
            self.schedule_table.setItem(row, 1, weekday_item)

            # 岗位人员
            for col, pos in enumerate(POSITIONS, 2):
                person = day_schedule.get(pos, "-")
                item = QTableWidgetItem(person)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(Qt.AlignCenter)
                self.schedule_table.setItem(row, col, item)

            # 背景色
            is_weekend = d.weekday() >= 5
            holiday = get_holiday_name(d)

            for col in range(6):
                item = self.schedule_table.item(row, col)
                if item:
                    if holiday:
                        item.setBackground(QBrush(QColor(255, 255, 208)))  # 淡黄色
                    elif is_weekend:
                        item.setBackground(QBrush(QColor(255, 240, 240)))  # 淡红色

        # 统计表
        self.stats_table.setRowCount(len(ALL_STAFF))

        for row, person in enumerate(ALL_STAFF):
            person_stats = result.statistics.get(person, {})

            # 人员名
            name_item = QTableWidgetItem(person)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.stats_table.setItem(row, 0, name_item)

            # 各岗位次数
            for col, pos in enumerate(POSITIONS, 1):
                count = person_stats.get(pos, 0)
                item = QTableWidgetItem(str(count))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(Qt.AlignCenter)
                self.stats_table.setItem(row, col, item)

            # 总计
            total = result.total_days.get(person, 0)
            total_item = QTableWidgetItem(str(total))
            total_item.setFlags(total_item.flags() & ~Qt.ItemIsEditable)
            total_item.setTextAlignment(Qt.AlignCenter)
            self.stats_table.setItem(row, 5, total_item)

    def export_excel(self):
        """导出Excel"""
        if not self.schedule_result or not self.schedule_result.success:
            QMessageBox.warning(self, "提示", "请先生成排班表")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "保存Excel文件",
            f"排班表_{self.get_start_date().strftime('%Y%m%d')}_{self.get_end_date().strftime('%Y%m%d')}.xlsx",
            "Excel文件 (*.xlsx)"
        )

        if filepath:
            try:
                export_to_excel(
                    self.schedule_result, filepath,
                    self.get_start_date(), self.get_end_date()
                )
                QMessageBox.information(self, "成功", f"Excel文件已保存到:\n{filepath}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")

    def export_pdf(self):
        """导出PDF"""
        if not self.schedule_result or not self.schedule_result.success:
            QMessageBox.warning(self, "提示", "请先生成排班表")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "保存PDF文件",
            f"排班表_{self.get_start_date().strftime('%Y%m%d')}_{self.get_end_date().strftime('%Y%m%d')}.pdf",
            "PDF文件 (*.pdf)"
        )

        if filepath:
            try:
                export_to_pdf(
                    self.schedule_result, filepath,
                    self.get_start_date(), self.get_end_date()
                )
                QMessageBox.information(self, "成功", f"PDF文件已保存到:\n{filepath}")
            except ImportError:
                QMessageBox.critical(
                    self, "错误",
                    "PDF导出需要安装reportlab库\n请运行: pip install reportlab"
                )
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")


def run_gui():
    """运行GUI"""
    app = QApplication(sys.argv)

    # 设置应用程序样式
    app.setStyle('Fusion')

    # 设置字体
    font = QFont("Microsoft YaHei", 9)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    run_gui()
