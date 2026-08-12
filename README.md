# 网易有道精品课 - Playwright 自动化测试项目

基于 **Playwright + Pytest + Page Object** 的 UI 自动化测试框架，对 [网易有道精品课](https://ke.youdao.com) 进行端到端测试，覆盖核心业务链路，并使用 JMeter 对核心接口开展性能测试。

## 技术栈

- Python 3.14 + Playwright 1.61
- Pytest + pytest-playwright（测试框架）
- Page Object 设计模式（四层架构）
- Excel 数据驱动（openpyxl 管理 125 条测试用例）
- JMeter 接口性能测试（并发压测 + 聚合报告分析）
- 接口自动化（Python + pytest + Requests）
- Jenkins CI/CD 流水线
- 支持 Chromium/Firefox/WebKit 多浏览器

## 项目结构

```
├── pages/                  # Page Object 层
│   ├── base_page.py        # 基类（导航、等待、截图等公共方法）
│   ├── home_page.py        # 首页（搜索、课程卡片、分类导航）
│   ├── login_page.py       # 登录页（密码登录、iframe 处理）
│   ├── course_detail_page.py   # 课程详情
│   ├── cart_page.py        # 购物车
│   ├── order_page.py       # 订单提交
│   └── performance.py      # 前端性能测量辅助工具（Performance API）
├── testcases/              # 测试用例
│   ├── conftest.py         # fixture 定义
│   ├── test_login.py       # 登录模块测试
│   ├── test_course_purchase.py  # 购课流程测试
│   └── test_excel_cases.py # Excel 数据驱动 + 性能测试
├── api_test/               # 接口自动化测试（Requests）
│   ├── config.py           # 接口配置（真实接口路径、超时、基线）
│   ├── api_client.py       # requests 封装（Session、业务码校验）
│   ├── conftest.py         # session 级 api_client fixture
│   ├── data/               # 参数化数据（search_keywords.csv）
│   └── test_search.py      # 搜索接口测试（14 条用例）
├── data/                   # 数据层
│   ├── test_data.py        # 测试数据常量
│   ├── test_cases.xlsx     # 125 条 Excel 测试用例
│   └── excel_reader.py     # Excel 读取模块
├── scripts/                # 辅助脚本
│   └── generate_excel_cases.py  # Excel 用例生成器
├── run_tests.py            # 运行入口
├── Jenkinsfile             # CI/CD 流水线
└── requirements.txt        # 依赖清单
```

## Excel 测试用例管理

`data/test_cases.xlsx` 包含 **125 条测试用例**，覆盖 10 大模块：

| 模块 | 用例数 | 覆盖内容 |
| --- | --- | --- |
| 登录 | 20 | 页面加载、密码登录、社交登录、异常场景、iframe 交互 |
| 搜索 | 10 | 关键词搜索、空/无效搜索、搜索结果校验 |
| 分类导航 | 10 | 高中/初中/小学/少儿/考研分类跳转 |
| 课程详情 | 12 | 标题/价格/介绍、购买操作、新标签页 |
| 购物车 | 10 | 页面加载、增删商品、结算流程 |
| 订单 | 8 | 订单确认、支付提交 |
| 首页 | 10 | 课程卡片、导航栏、首屏加载 |
| 性能 | 6 | 首页加载、登录页加载、搜索/分类/详情响应时间 |
| 异常场景 | 10 | 网络异常、浏览器操作、多标签页、Cookie 隔离 |
| 接口 | 29 | 登录/搜索/详情/加购/验车接口、场景串联、CSV 数据驱动 |

## 接口自动化测试

使用 **Python + pytest + Requests** 搭建接口自动化测试框架（`api_test/` 目录），对应 Excel 接口模块用例：

- **被测接口**：搜索接口 `GET /course3/api/search`（真实接口，Playwright 抓包确认，网传 `/api/search` 为虚构）
- **封装层**：`ApiClient` 统一 Session、JSON 解析、业务码校验（固化"业务成功码为字符串 '0'"的踩坑经验）
- **用例覆盖**：有效/无结果/特殊字符关键词、空参数、分页不重复、CSV 数据驱动（7 组）、提取课程 ID 供上下游引用、响应时间基线
- **数据驱动**：`data/search_keywords.csv` 多组数据，一行一测例

```bash
# 运行接口测试
python run_tests.py api
# 或直接
pytest api_test -v
```

## 性能测试

### JMeter 接口性能测试（主力）

使用 **JMeter** 对登录、搜索、课程详情、购物车等核心接口开展并发性能测试：

- **线程组**：配置并发用户数与 Ramp-Up 时间，模拟真实用户并发访问
- **CSV 参数化**：CSV Data Set Config 驱动多组测试数据（不同账号/关键词）
- **接口关联**：正则/JSON 提取器从响应中提取 Cookie、courseId 供后续接口使用
- **断言**：响应断言校验状态码与业务码、持续时间断言校验响应时间
- **结果分析**：聚合报告（Aggregate Report）查看吞吐量 TPS、平均响应时间、90%/99% 分位耗时、错误率

### 前端性能辅助工具（可选）

项目内置 `pages/performance.py`（PerformanceMetrics 辅助类），可测量前端页面加载耗时：

- **First Paint (FP)** / **First Contentful Paint (FCP)**
- DNS 查询、TCP 连接耗时
- 请求响应、DOM 解析耗时
- 首屏总加载时间

## 覆盖的技术难点

| 难点 | 解决方案 |
| --- | --- |
| iframe 嵌套登录 | `page.frames` 遍历 + `frame.locator()` + `frame.evaluate()` |
| 新标签页切换 | `context.expect_page()` 监听新页 + 自动切换 |
| 元素被遮挡/弹窗 | `close_popups()` 收集 6 类弹窗选择器 + `force=True` |
| CSS 类名频繁变更 | `locator.or_()` 链式匹配多个候选选择器 |
| 测试间状态污染 | `autouse fixture` 自动清 Cookie + 关多余标签页 |

## 快速开始

```bash
# 1. 激活虚拟环境
.\venv\Scripts\activate

# 2. 运行所有测试（无头模式）
python run_tests.py all

# 3. 运行所有测试（显示浏览器）
python run_tests.py all --headed

# 4. 只运行登录测试
python run_tests.py login

# 5. Excel 数据驱动测试
pytest testcases/test_excel_cases.py -v --browser=chromium

# 6. 接口自动化测试
python run_tests.py api

# 7. 前端性能辅助测量（可选）
pytest testcases/test_excel_cases.py::TestExcelDriven::test_excel_homepage_performance -v --browser=chromium
```

## 运行模式

```bash
python run_tests.py all        # 全量测试
python run_tests.py smoke      # 冒烟测试（带 smoke 标记）
python run_tests.py api        # 接口自动化测试
python run_tests.py login      # 仅登录模块
python run_tests.py purchase   # 仅购课模块
python run_tests.py parallel   # 并行执行

python run_tests.py all --headed  # 显示浏览器
python run_tests.py all --ci      # CI 模式（使用内置 Chromium）
```
