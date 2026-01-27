# -*- coding: utf-8 -*-
"""
排班软件 - 主程序入口
Windows桌面排班软件，支持自定义时间段、人员约束、导出Excel/PDF

作者：AI Assistant
版本：1.0
"""

import sys
import os

# 确保当前目录在路径中
if getattr(sys, 'frozen', False):
    # 打包后的exe
    application_path = os.path.dirname(sys.executable)
else:
    # 开发环境
    application_path = os.path.dirname(os.path.abspath(__file__))

os.chdir(application_path)
sys.path.insert(0, application_path)


def main():
    """主函数"""
    print("=" * 50)
    print("排班软件 v1.0")
    print("=" * 50)

    # 检查依赖
    missing_deps = []

    try:
        import PyQt5
    except ImportError:
        missing_deps.append("PyQt5")

    try:
        import openpyxl
    except ImportError:
        missing_deps.append("openpyxl")

    if missing_deps:
        print("\n缺少以下依赖库，请先安装：")
        for dep in missing_deps:
            print(f"  - {dep}")
        print("\n安装命令：")
        print(f"  pip install {' '.join(missing_deps)}")
        print("\n可选依赖（PDF导出）：")
        print("  pip install reportlab")
        input("\n按回车键退出...")
        return

    # 启动GUI
    from gui import run_gui
    run_gui()


if __name__ == "__main__":
    main()
