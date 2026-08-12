# run_tests.py
# 测试运行入口脚本，支持按模式选择、headed/debug 选项

import os
import sys
import subprocess
from pathlib import Path


def run_tests():
    # 切换到项目根目录，确保相对路径生效
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)

    # 确保报告目录存在
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    # 解析命令行参数
    test_mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    headed = "--headed" in sys.argv
    debug = "--debug" in sys.argv
    ci = "--ci" in sys.argv

    # 基础 pytest 命令
    base_cmd = [
        sys.executable, "-m", "pytest",
        "-v",
        "--html=reports/test_report.html",
        "--self-contained-html",
        "--junitxml=reports/junit_report.xml",
    ]

    # CI 环境：使用 Playwright 内置 Chromium（不依赖系统 Chrome）
    if ci:
        base_cmd.append("--browser=chromium")
    else:
        # 本地开发：走系统 Chrome 浏览器（更贴近真实用户环境）
        base_cmd.extend(["--browser=chromium", "--browser-channel=chrome"])

    if headed:
        base_cmd.append("--headed")

    if debug:
        base_cmd.append("--debug")

    # 根据运行模式选择测试范围
    if test_mode == "smoke":
        base_cmd.extend(["-m", "smoke"])
    elif test_mode == "api":
        base_cmd.extend(["api_test", "-v"])
    elif test_mode == "login":
        base_cmd.extend(["testcases/test_login.py", "-v"])
    elif test_mode == "purchase":
        base_cmd.extend(["testcases/test_course_purchase.py", "-v"])
    elif test_mode == "all":
        base_cmd.extend(["-v"])
    elif test_mode == "parallel":
        base_cmd.extend(["-n", "auto"])
    else:
        print(f"Unknown mode: {test_mode}")
        print("Usage: python run_tests.py [smoke|api|login|purchase|all|parallel]")
        print("Options:")
        print("  --headed    Run with browser visible")
        print("  --debug     Run in debug mode")
        print("  --ci        CI mode: use Playwright built-in Chromium (no system Chrome)")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"Running tests in mode: {test_mode}")
    print(f"Command: {' '.join(base_cmd)}")
    print(f"{'='*60}\n")

    result = subprocess.run(base_cmd)
    sys.exit(result.returncode)


if __name__ == "__main__":
    run_tests()
