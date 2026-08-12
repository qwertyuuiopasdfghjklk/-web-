# Jenkins CI/CD 集成指南

本指南覆盖从 Jenkins 安装到 Pipeline 构建跑通的完整流程，基于 Windows 环境。

---

## 一、Jenkins 安装与初始配置

### 1.1 安装 Jenkins

```powershell
# 方式一：通过 Chocolatey（推荐）
choco install jenkins

# 方式二：手动下载
# 访问 https://www.jenkins.io/download/ 下载 Windows MSI 安装包
# 安装时选择端口号（默认 8080），安装路径默认 C:\Program Files\Jenkins
```

安装完成后 Jenkins 会作为 Windows 服务自动启动，浏览器访问 `http://localhost:8080`。

### 1.2 初始解锁

```
# 获取初始管理员密码
type "C:\Program Files\Jenkins\secrets\initialAdminPassword"
```

在页面输入密码 → 选择 **Install suggested plugins** → 创建管理员账号。

### 1.3 安装必要插件

进入 `Manage Jenkins → Plugins → Available plugins`，搜索并安装：

| 插件 | 用途 |
| --- | --- |
| **Pipeline** | 支持 Jenkinsfile（Declarative Pipeline） |
| **Git** | 从 Git 仓库拉取代码 |
| **JUnit** | 解析 `junit_report.xml`，生成测试趋势图 |
| **HTML Publisher** | 在 Jenkins 页面直接查看 HTML 测试报告（可选） |

---

## 二、Jenkins Agent 环境准备

Jenkins 运行在 Windows 节点上，需要确保以下环境已安装：

```powershell
# 检查 Python
python --version          # 需要 3.13+ 或 3.14+

# 检查 Git
git --version             # 拉代码必须

# 检查 Playwright 浏览器（会在 Pipeline 中自动安装，此步可选验证）
python -m playwright install chromium
```

> **注意**：如果 Jenkins 以 Windows 服务运行，服务账号可能缺少交互式桌面权限。
> Playwright 无头模式（headless）不需要桌面，所以 `--ci` 模式在服务环境下也能正常运行。

---

## 三、项目代码托管到 Git

### 3.1 初始化 Git 仓库（如果还没有）

```bash
cd "D:\测试手册\网易有道精品课web端\playwright版"
git init
git add .
git commit -m "Initial commit: Playwright automation project"
```

### 3.2 推送到远程仓库

```bash
# 选项 A：推到 GitHub
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main

# 选项 B：推到内部 GitLab / Gitee 等
git remote add origin https://<你的内部Git地址>/<仓库名>.git
git push -u origin main
```

> **建议**：把 `venv/` 和 `reports/` 加入 `.gitignore`，避免提交大文件。

---

## 四、创建 Jenkins Pipeline 任务

### 4.1 创建任务

1. Jenkins 首页 → **New Item**
2. 输入任务名（如 `youdao-ke-web-tests`）
3. 选择 **Pipeline** → 点击 OK

### 4.2 配置 Pipeline

进入任务配置页，找到 **Pipeline** 区域：

**方式 A：从 Git 仓库读取 Jenkinsfile（推荐）**

| 配置项 | 值 |
| --- | --- |
| Definition | Pipeline script from SCM |
| SCM | Git |
| Repository URL | `https://github.com/<你的用户名>/<仓库名>.git` |
| Credentials | 如需认证则添加，公开仓库可选 None |
| Branch | `*/main` |
| Script Path | `Jenkinsfile`（项目根目录下的文件） |

**方式 B：直接粘贴 Jenkinsfile（快速测试）**

- Definition → `Pipeline script`
- 将 `Jenkinsfile` 内容粘贴到 Script 文本框

### 4.3 配置环境变量（可选）

如果项目不在 workspace 根目录（比如在子目录里），在 `Manage Jenkins → Configure System` 或任务配置的 `Environment` 区域设置：

```
PROJECT_DIR = playwright版
```

---

## 五、首次构建

1. 点击任务页的 **Build with Parameters**
2. 选择 `TEST_MODE` = `all`
3. 点击 **Build**

Jenkins 将按 Jenkinsfile 的三个阶段执行：

```
Setup Environment   → 创建 venv + 安装依赖 + 安装 Chromium 浏览器
Run Tests           → 执行 pytest（--ci 模式，无头 Chromium）
Post (always)       → 收集 JUnit XML + 归档 HTML 报告 + 截图
```

---

## 六、查看测试结果

### 6.1 测试趋势图

构建完成后，任务首页会出现 **Test Result** 趋势图（来自 `junit_report.xml`），显示每次构建的 pass/fail/skip 数量变化。

### 6.2 HTML 报告下载

点击具体构建号 → **Build Artifacts** → 下载 `reports/test_report.html`。

### 6.3 在 Jenkins 内直接查看 HTML（可选）

如果安装了 **HTML Publisher** 插件，可在 Jenkinsfile 的 `post` 区增加：

```groovy
publishHTML target: [
    allowMissing: true,
    alwaysLinkToLastBuild: true,
    keepAll: true,
    reportDir: "${PROJECT_DIR}/reports",
    reportFiles: 'test_report.html',
    reportName: 'Test Report'
]
```

> **注意**：Jenkins 默认会过滤 HTML 中的 CSS/JS（CSP 安全策略），导致报告样式丢失。
> 解决方案：`Manage Jenkins → Security → Content Security Policy` 改为空或宽松策略。

---

## 七、定时构建 / Git 触发构建

### 7.1 定时构建（每晚跑一次）

在 Jenkinsfile 的 `triggers` 区添加：

```groovy
triggers {
    cron('H 22 * * *')   // 每天 22:00（北京时间）跑全量
}
```

### 7.2 Git Push 触发构建

1. Jenkins 任务配置 → **Build Triggers** →勾选 **Poll SCM** 或使用 **Generic Webhook Trigger**
2. Schedule 填 `H/5 * * * *`（每 5 分钟检查一次 Git 变更）
3. 或在 Git 仓库配置 Webhook 通知 Jenkins

---

## 八、常见问题排查

| 问题 | 原因 | 解决 |
| --- | --- | --- |
| `python -m venv venv` 失败 | Jenkins agent 上 Python 未安装或 PATH 未配置 | 在 Jenkins `Manage Jenkins → Tools → Python` 添加 Python 安装路径 |
| Playwright 浏览器下载慢 | CDN 在国外，网络不通 | 设置环境变量 `PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright` 使用国内镜像 |
| `--browser-channel=chrome` 失败 | Jenkins agent 没有 Google Chrome | 使用 `--ci` 模式（走 Playwright 内置 Chromium） |
| HTML 报告样式丢失 | Jenkins CSP 安全策略过滤 CSS/JS | `Manage Jenkins → Security → Content Security Policy` 设为空 |
| 中文路径报错 | Jenkins workspace 在含中文/空格的路径 | 将项目 clone 到纯 ASCII 路径的 workspace |

---

## 九、项目文件清单（Jenkins 相关）

```
Jenkinsfile          # Pipeline 定义（已修复为 workspace 相对路径 + --ci 模式）
run_tests.py         # 测试入口（新增 --ci 标志 + JUnit XML 输出）
requirements.txt     # 依赖清单（venv 创建后 pip install -r requirements.txt）
reports/
  junit_report.xml   # JUnit XML（Jenkins 测试趋势图数据源）
  test_report.html   # HTML 报告（归档产物）
```