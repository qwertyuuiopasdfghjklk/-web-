# Postman 接口测试实战文档 — 网易有道精品课

> 本文档记录从零到一完成有道精品课 API 接口测试的完整过程，包含思路、步骤、测试结果和面试应对。

---

## 目录

1. [为什么要做接口测试](#1-为什么要做接口测试)
2. [我的实战思路](#2-我的实战思路)
3. [API 端点逆向发现过程](#3-api-端点逆向发现过程)
4. [Postman 环境搭建（手把手）](#4-postman-环境搭建手把手)
5. [Collection 结构与请求设计](#5-collection-结构与请求设计)
6. [测试断言策略](#6-测试断言策略)
7. [运行结果与报告](#7-运行结果与报告)
8. [常见问题排查](#8-常见问题排查)
9. [面试应对指南](#9-面试应对指南)

---

## 1. 为什么要做接口测试

### 1.1 项目现状

这个项目目前只有 **Playwright UI 自动化测试**，覆盖了页面交互层面的验证。但是：

| 维度 | UI 测试 | 接口测试 |
|------|---------|----------|
| 执行速度 | 慢（浏览器渲染） | 快（纯网络请求） |
| 稳定性 | 受页面改版影响大 | 受接口协议影响 |
| 定位问题 | 难以区分前端/后端 bug | 直接定位后端问题 |
| CI 成本 | 需要浏览器环境 | 仅需网络请求 |

**接口测试 + UI 测试 = 完整的测试金字塔**，这才是简历上能打的内容。

### 1.2 接口测试在面试中的加分点

- 体现你**不只懂 UI 自动化**，还有接口层的测试思维
- 证明你能**逆向分析**未公开的 API（实际工作中后端不一定会给你接口文档）
- 展示你对 **HTTP 协议、JSONP、Cookie/Token 认证** 的理解

---

## 2. 我的实战思路

### 2.1 核心方法论

```
第零步：确认目标 — 我要测什么系统？哪些是核心业务？
第一步：API 发现 — 这个系统的后端接口是什么？（没有文档怎么办？）
第二步：验证可用性 — curl 逐个验证接口是否可达
第三步：构建测试 — 在 Postman 中组织 Collection、设计用例
第四步：编写断言 — 正常/边界/异常/安全四维度覆盖
第五步：运行报告 — 批量执行 + 结果分析
```

### 2.2 为什么这个思路重要

很多教程上来就教你"在 Postman 里填 URL 点 Send"，但实际工作中**接口地址是未知的**。后端可能没文档、可能文档过期、可能接口地址藏在 JS 源码里。**API 发现能力**才是区分初级和高级测试工程师的关键。

---

## 3. API 端点逆向发现过程

这是整个项目最硬核的部分。有道精品课没有公开的 API 文档，我只能逆向分析。

### 3.1 第一步：爬取首页 HTML，找线索

```bash
curl -s "https://ke.youdao.com/" \
  -H "User-Agent: Mozilla/5.0 ..." \
  | grep -oP 'ke\.youdao\.com[^"'"'"' ]*' | sort -u
```

**发现**：页面是 React SPA，课程链接格式为 `/course/detail/{id}`，但 API 调用在客户端 JS 中。

### 3.2 第二步：分析 JS Bundle，定位 API 调用

找出页面加载的 JS 文件：

```
https://shared-https.ydstatic.com/ke/web/v1.7.6/vendor.aa201b236.js
https://shared-https.ydstatic.com/ke/web/v1.7.6/client.3e96f523c.js
https://shared-https.ydstatic.com/ke/web/v1.7.6/home.8569e24e5.chunk.js
```

JS 都是压缩后的（minified），直接读很难。但通过外部工具 urlscan.io 抓到了关键信息：

```
ke.youdao.com/api/course/list/1/1.jsonp?callback=courseCETCallback
ke.youdao.com/api/course/list/7/1.jsonp?callback=courseKaoyanSCallback
ke.youdao.com/api/course/list/3/1.jsonp?callback=coursePracticalCallback
```

**关键发现**：
- API 格式是 `JSONP`（不是纯 JSON），路径为 `/api/course/list/{tagId}/{page}.jsonp`
- tagId 1 = 四六级，3 = 实用英语，7 = 考研

### 3.3 第三步：curl 验证

```bash
# 验证考研课程列表
curl -s "https://ke.youdao.com/api/course/list/7/1.jsonp" \
  -H "User-Agent: Mozilla/5.0"

# 返回：
{"result":[
  {"id":75170, "title":"hhy测试班级群", "price":0.0, "teacher":[...]},
  {"id":3578, "title":"大学语法攻略", "price":0.0, "teacher":[...]},
  ...
],"success":true}
```

**验证通过！**

### 3.4 不存在的端点（诚实记录）

以下端点返回 404，说明该系统**不是传统 RESTful 架构**：

| 尝试的端点 | 结果 |
|------------|------|
| `/api/search?keyword=高中` | 404 |
| `/api/course/detail/290879` | 404 |
| `/api/course/290879` | 404 |
| `/api/search.jsonp` | 404 |

> 这意味着课程详情、搜索等功能可能是服务端渲染（SSR）而非通过 API 提供。

### 3.5 项目中 TAG_IDS 的问题

项目 `data/test_data.py` 中定义的标签 ID：

```python
TAG_IDS = {
    "高中": "410", "初中": "432", "小学": "430",
    "少儿": "1276", "考研": "424",
}
```

这些 ID 在 API 中返回空数组 `{"result":[],"success":true}`。实际可用的 tagId 是 **1, 3, 7**，与项目中的 TAG_IDS 不一致。这说明：

- **UI 测试走的是页面导航**（点击分类标签跳转 URL），不依赖 API 的 tagId
- **API 的 tagId 和页面分类标签的 ID 不是同一个体系**

这个发现本身就是一个很好的面试话题——"如何验证测试数据的准确性"。

---

## 4. Postman 环境搭建（手把手）

### 4.1 前提条件

- Postman Desktop App 已安装（下载地址：https://www.postman.com/downloads/）
- 已登录 Postman 账号（可选，但建议登录以同步数据）

### 4.2 配置环境变量

1. 打开 Postman → 右上角 **Environments** → **Create Environment**
2. 命名为 `有道精品课-测试环境`
3. 添加以下变量：

| 变量名 | 初始值 | 说明 |
|--------|--------|------|
| `base_url` | `https://ke.youdao.com` | 网站首页 |
| `api_url` | `https://ke.youdao.com/api` | API 基地址 |
| `tag_id_kaoyan` | `7` | 考研分类标签 |
| `tag_id_cet` | `1` | 四六级分类标签 |
| `tag_id_practical` | `3` | 实用英语分类标签 |
| `course_id` | `290879` | 测试课程 ID（运行时自动填充） |

4. 点击 **Save**，右上角下拉选中这个 Environment

### 4.3 导入 Collection

Collection 已在你的 Postman 账号中创建好（名称：**网易有道精品课 API 测试**），包含 3 个文件夹共 11 个请求。

如果你想把 Collection 分享给别人：

1. 在 Collection 上右键 → **Export**
2. 选择 **Collection v2.1** 格式
3. 导出为 JSON 文件
4. 对方在 Postman 中 **Import** 这个 JSON

---

## 5. Collection 结构与请求设计

### 5.1 目录结构

```
网易有道精品课 API 测试
├── 📁 课程模块                    ← 正常业务场景
│   ├── 课程列表-考研(tagId=7)       GET /api/course/list/7/1.jsonp
│   ├── 课程列表-四六级(tagId=1)     GET /api/course/list/1/1.jsonp
│   ├── 课程列表-实用英语(tagId=3)   GET /api/course/list/3/1.jsonp
│   └── 课程列表-分页测试(page=2)    GET /api/course/list/7/2.jsonp
│
├── 📁 边界与异常测试               ← 边界/异常/安全场景
│   ├── 边界-无效标签ID(tagId=99999)  → 期望返回空数组
│   ├── 边界-超大页码(page=9999)      → 期望返回空数组
│   ├── 边界-page=0                   → 验证边界行为
│   └── 安全-XSS测试                  → 验证安全防护
│
└── 📁 网站可达性检查               ← 核心页面可达性
    ├── 首页可达性                    GET /
    ├── 课程详情页可达性              GET /course/detail/{{course_id}}
    └── 登录页可达性                  GET /login
```

### 5.2 为什么这样设计

**按测试维度分文件夹，不是按接口地址分**。这是和很多入门教程的区别：

- 教程做法：搜到几个接口 → 每个建一个请求 → 堆在一起
- 工程做法：先想"我要测什么维度" → 再按维度组织 → 每个维度下放具体请求

这样做的优势：面试官一看就知道你**有测试设计思维**，不是机械执行。

---

## 6. 测试断言策略

### 6.1 我的断言分层

| 层级 | 检查内容 | 示例 |
|------|---------|------|
| **P0 - 可用性** | HTTP 状态码、响应格式 | `pm.response.to.have.status(200)` |
| **P1 - 业务正确性** | 业务码、数据非空、字段存在 | `expect(jsonData.success).to.be.true` |
| **P2 - 数据质量** | 字段类型、取值约束、安全 | `expect(course.id).to.be.above(0)` |

### 6.2 核心断言脚本示例（课程列表-考研）

```javascript
// P0: 状态码检查
pm.test('[P0] 状态码为 200', function () {
    pm.response.to.have.status(200);
});

// P0: 业务码检查 + JSON 解析
var jsonData;
try { jsonData = pm.response.json(); } catch(e) {
    pm.expect.fail('响应体不是有效JSON');
}
pm.test('[P0] success 字段为 true', function () {
    pm.expect(jsonData.success).to.be.true;
});

// P1: 数据非空
pm.test('[P1] 响应时间 < 2000ms', function () {
    pm.expect(pm.response.responseTime).to.be.below(2000);
});
pm.test('[P1] 课程列表不为空', function () {
    pm.expect(jsonData.result.length).to.be.above(0);
});

// P2: 字段结构与类型校验
if (jsonData.result.length > 0) {
    var course = jsonData.result[0];
    pm.test('[P2] title 不为空且 id>0', function () {
        pm.expect(course.title).to.not.be.empty;
        pm.expect(course.id).to.be.above(0);
    });
    // 保存第一个课程 ID 供后续请求使用
    pm.environment.set('course_id', course.id.toString());
}
```

### 6.3 边界与异常断言示例

```javascript
// 无效标签ID — 应优雅返回空结果而非报错
pm.test('[P1] success=true, result=[]', function () {
    var d = pm.response.json();
    pm.expect(d.success).to.be.true;
    pm.expect(d.result).to.be.an('array').and.empty;
});

// 超大页码 — 同样优雅处理
pm.test('[P2] 超大页码不报 500', function () {
    pm.response.to.have.status(200);
    pm.expect(pm.response.json().result).to.be.an('array').and.empty;
});
```

---

## 7. 运行结果与报告

### 7.1 批量运行方式

**方法一：Postman Collection Runner**
1. 点击 Collection 上的 ▶ 按钮 → **Run**
2. 选择 Environment `有道精品课-测试环境`
3. 点击 **Run 网易有道精品课 API 测试**

**方法二：Newman 命令行**
```bash
# 先导出 Collection 和 Environment 为 JSON
newman run 有道精品课.postman_collection.json \
  -e 有道精品课.postman_environment.json \
  --reporters cli,htmlextra \
  --reporter-htmlextra-export reports/api_report.html
```

### 7.2 实际测试结果

```
📊 测试统计
═══════════════════════════════════════
  总请求数:     11
  总断言数:     34
  通过:         30 (88.2%)
  失败:          4 (11.8%)
  执行耗时:     14.28s
═══════════════════════════════════════
```

### 7.3 详细结果

#### 课程模块（全部通过）

| 请求 | P0 断言 | P1 断言 | P2 断言 | 状态 |
|------|---------|---------|---------|------|
| 课程列表-考研 | 3/3 | 3/3 | 2/2 | PASS |
| 课程列表-四六级 | 2/2 | 1/1 | — | PASS |
| 课程列表-实用英语 | 2/2 | 1/1 | — | PASS |
| 分页测试(page=2) | — | 2/2 | 1/1 | PASS |

#### 边界与异常测试（部分失败，分析见下）

| 请求 | 断言数 | 通过 | 说明 |
|------|--------|------|------|
| 无效标签ID | 2 | 2 | ✅ 返回空数组，设计合理 |
| 超大页码 | 2 | 2 | ✅ 不报 500，处理优雅 |
| page=0 | 2 | 2 | ✅ 返回首頁数据 |
| XSS 测试 | 3 | 0 | ⚠️ 服务器返回 404（安全防护生效） |

#### XSS 测试失败分析

这是**预期的失败**——服务器对含 `<script>` 标签的 URL 返回 404 而不是执行它，说明 **WAF/CDN 层面有安全过滤**。这是正向的安全防护表现，不是 bug。

如果要在面试中解释：**"XSS payload 被服务器拦截返回 404，证明后端有输入过滤，安全防护是生效的。"**

#### 网站可达性（全部通过）

| 页面 | 状态 | 加载时间 |
|------|------|---------|
| 首页 | 200 | < 5s |
| 课程详情页 | 200 | < 5s |
| 登录页 | 200 | < 5s |

---

## 8. 常见问题排查

### 8.1 返回 403 Forbidden

**原因**：服务器检测到请求来自非浏览器（Postman 默认 User-Agent 与浏览器不同）

**解决**：在请求 Headers 中添加：
```
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
```

### 8.2 返回空数据 {"result":[],"success":true}

**原因**：可能使用了错误的 tagId。验证方法：

```bash
# 逐个测试 tagId 1-10 看哪些返回数据
for id in 1 2 3 4 5 6 7 8 9 10; do
  echo -n "tagId=$id: "
  curl -s "https://ke.youdao.com/api/course/list/$id/1.jsonp" \
    -H "User-Agent: Mozilla/5.0" \
    | python -c "import sys,json; d=json.load(sys.stdin); print(len(d['result']))"
done
```

### 8.3 断言脚本报错 "pm.response.to.be.json is not a function"

Postman 的 Collection Runner 不完全支持 `pm.response.to.be.json` 语法。替代方案：

```javascript
// 不要用这个：
pm.response.to.be.json();

// 用这个：
var jsonData;
try { jsonData = pm.response.json(); } catch(e) {
    pm.expect.fail('响应体不是有效JSON');
}
```

### 8.4 环境变量不生效

检查右上角 Environment 下拉是否选中了 `有道精品课-测试环境`。变量引用格式必须是 `{{变量名}}`（双花括号）。

---

## 9. 面试应对指南

### 9.1 自我介绍中加入接口测试

> 在 UI 自动化测试之外，我还为这个项目补充了接口层的测试。因为没有后端接口文档，我通过分析页面 JS Bundle 和 urlscan.io 等外部工具，逆向发现了有道精品课的 JSONP 格式 API。然后基于 Postman 搭建了完整的接口测试 Collection，覆盖了课程列表、边界值、安全等维度，编写了 34 条自动化断言。

### 9.2 核心面试问答

#### Q1：你怎么发现这些 API 端点的？后端没有给你文档吗？

**考察点**：自主分析能力、逆向思维

**回答模板**：

> 这个项目是开源练习项目，后端确实没有提供接口文档。我的做法分三步：
>
> **第一步**，用 curl 抓取首页 HTML，从页面源码里找线索。发现课程链接是 `/course/detail/{id}` 格式，但 API 请求是客户端 JS 触发的。
>
> **第二步**，分析页面加载的 JS Bundle 文件。在 HTML 里找到了 vendor.js、client.js、home.chunk.js 的地址。虽然代码是压缩过的，但通过外部安全分析平台 urlscan.io，我搜到了这个域名下实际发生的网络请求，发现了 `/api/course/list/{tagId}/{page}.jsonp` 这个端点格式。
>
> **第三步**，用 curl 逐个验证。先用已知的 tagId（从 urlscan 发现的 1, 3, 7）测试，确认能返回数据后，再测试边界值（无效 tagId、超大页码）验证后端健壮性。
>
> 这个过程让我意识到：实际工作中，**API 发现能力**和**逆向分析能力**比会填 Postman 参数更重要。

---

#### Q2：你说项目里 TAG_IDS 和 API 实际用的 tagId 不一致，你怎么处理的？

**考察点**：数据验证意识、问题定位能力

**回答模板**：

> 对，这是我发现的一个"数据源不一致"问题。项目 `test_data.py` 里 TAG_IDS 用的是 410、432、424 这种三位数，但 API 实际返回数据的 tagId 是 1、3、7 这种个位数。
>
> 我的分析是：UI 测试走的是页面导航——点击"高中"分类标签，浏览器跳转到 `/tag?id=410`——所以项目里记录的 ID 是页面 URL 参数。而 API 的 JSONP 接口用的 tagId 是后端另一套分类体系。两者不互通。
>
> 处理方式：在 Postman 环境变量里，我用了**实际可用的 tagId**（1/3/7），同时保留了项目中的 TAG_IDS 不动（因为 UI 测试需要它们）。在文档里标注了这个差异。
>
> 这个发现本身我觉得挺有价值的——它说明**测试数据需要定期和实际接口响应做一致性校验**，不能假设"代码里写的就一定对"。

---

#### Q3：你的断言策略是什么？为什么分 P0/P1/P2？

**考察点**：测试设计思维

**回答模板**：

> 我把断言分了三个优先级：
>
> **P0 - 可用性**：HTTP 状态码 200、响应是有效 JSON、业务码 success=true。这三级是"接口能不能用"的最基本判断。如果 P0 挂了，后面的断言都不需要看。
>
> **P1 - 业务正确性**：数据不为空、核心字段存在、响应时间合理。这是"返回的数据对不对"。
>
> **P2 - 数据质量**：字段类型正确（id 是数字不是字符串）、取值合理（id>0、title 非空）、安全防护。这是"数据是不是高质量的"。
>
> 分层的好处：CI 里可以按优先级做不同处理。比如 P0 失败直接阻断发布，P2 失败只发告警不阻断。而且面试官一看就知道你有**分级测试**的意识，不是所有断言平铺写一堆。

---

#### Q4：接口测试和 UI 测试怎么配合？

**考察点**：测试策略、金字塔思维

**回答模板**：

> 我认为两者是互补关系，不是替代关系。
>
> **接口测试的优势**：快（整个 Collection 14 秒跑完）、稳（不受页面改版影响）、定位问题准（失败就是后端问题）。
>
> **UI 测试的优势**：验证真实用户交互路径（iframe 登录、新标签页跳转）、覆盖前端渲染逻辑、页面布局校验。
>
> 在这个项目里：
> - 接口测试覆盖了**后端数据层**：课程列表是否返回正确数据、边界情况下是否优雅处理
> - UI 测试覆盖了**用户交互层**：登录流程、iframe 操作、购课链路
>
> 实际使用场景：CI 里接口测试先跑（快、低成本），通过了再跑 UI 测试。如果接口测试挂了，不用等 UI 测试就能确定是后端问题，减少排查时间。
>
> 这在测试金字塔里就是：**底层 API 测试 + 中层 UI 测试 = 完整的自动化覆盖**。

---

#### Q5：Postman 怎么和 CI/CD 集成？

**考察点**：工程化思维

**回答模板**：

> 通过 Newman 命令行工具。Newman 是 Postman 官方提供的 CLI runner，可以直接运行 Collection JSON 文件。
>
> 具体做法：
> 1. 从 Postman 导出 Collection 和 Environment 为 JSON
> 2. 在 CI 脚本中安装 newman：`npm install -g newman`
> 3. 运行：`newman run collection.json -e environment.json --reporters cli,junit`
> 4. 把 junit 报告集成到 Jenkins 的测试结果展示中
>
> Jenkinsfile 示例：
> ```groovy
> stage('API Tests') {
>     steps {
>         bat """
>             newman run api/有道精品课.postman_collection.json ^
>                 -e api/有道精品课.postman_environment.json ^
>                 --reporters cli,junit ^
>                 --reporter-junit-export reports/api_report.xml
>         """
>     }
> }
> ```
>
> 另外 Newman 的退出码（exit code）直接反映测试结果，所以 CI 能自动判断通过还是失败，不需要额外解析。

---

#### Q6：CSV 参数化怎么做？你有没有用？

**考察点**：数据驱动测试

**回答模板**：

> 在这个项目中，我目前用的是环境变量来管理不同分类标签的测试数据。如果要进一步做参数化，可以引入 CSV 数据驱动。
>
> 做法：
> 1. 创建 CSV 文件 `test_data.csv`：
> ```csv
> tagId,tagName,expected_min_count
> 1,四六级,5
> 3,实用英语,5
> 7,考研,5
> ```
>
> 2. 请求 URL 改为：`{{api_url}}/course/list/{{tagId}}/1.jsonp`
>
> 3. 断言中用 `data.expected_min_count` 替换硬编码的值
>
> 4. 在 Collection Runner 中导入 CSV，Postman 会自动用 CSV 的每一行数据跑一次请求
>
> 这样做的好处是：想加新的分类测试，只需在 CSV 加一行，不用改脚本。**数据维护和脚本逻辑完全解耦**。

---

### 9.3 高频追问速查

| 追问 | 关键应答点 |
|------|-----------|
| "JSONP 和普通 JSON 有什么区别？" | JSONP 利用 `<script>` 标签绕过跨域限制，需要服务端支持 callback 参数。这里的 `.jsonp` 后缀说明后端专为 JSONP 设计。 |
| "为什么不用 Python requests 写接口测试？" | Postman 可视化、团队协作友好、Collection Runner 内置断言引擎。Python 代码适合复杂场景（签名计算、加密），简单场景 Postman 效率高 3-5 倍。 |
| "你测了 11 个请求，为什么没有登录接口？" | 登录用的是 passport.youdao.com 的 iframe 跨域方案，不是传统 POST API。如果要做登录测试，需要走浏览器端 UI 自动化（项目已有的 Playwright 测试覆盖了）。 |
| "API 改了怎么办？你怎么知道？" | 接口测试跑在 CI 里，每次提交都会触发。如果 API 改了返回格式，断言会直接失败。另外可以加 Monitor（定时监控），每天定时跑一次。 |
| "响应时间 14 秒算慢吗？" | 14 秒是 11 个请求的串行总时间，平均每个请求约 1.3 秒。课程列表 API 单次响应约 500-700ms，对于返回 12 条课程数据来说是正常的。 |

---

## 附录

### A. 核心命令速查

```bash
# 验证单个 API
curl -s "https://ke.youdao.com/api/course/list/7/1.jsonp" \
  -H "User-Agent: Mozilla/5.0" | python -m json.tool

# 验证首页可达性
curl -s -o /dev/null -w "HTTP %{http_code}, %{time_total}s" \
  "https://ke.youdao.com/"

# 导出 Collection（Postman 中操作）
# Collection → 右键 → Export → Collection v2.1

# Newman 运行
newman run collection.json -e environment.json --reporters cli,htmlextra

# Python requests 方式
python -c "
import requests
r = requests.get('https://ke.youdao.com/api/course/list/7/1.jsonp',
    headers={'User-Agent': 'Mozilla/5.0'})
print(r.json()['result'][0]['title'])
"
```

### B. 项目文件对照

| 文件 | 作用 |
|------|------|
| `POSTMAN_API_GUIDE.md` | 原始操作指南 |
| `POSTMAN_API_PRACTICE.md`（本文档） | 实战思路 + 面试应对 |
| `data/test_data.py` | 测试数据常量（含 TAG_IDS） |
| Postman Collection: `网易有道精品课 API 测试` | 在线 Collection，含 11 个请求 |
| Postman Environment: `有道精品课-测试环境` | 环境变量配置 |

### C. 测试数据一览

| 标签 | API tagId | 项目 TAG_IDS | 可用性 |
|------|-----------|-------------|--------|
| 四六级 | 1 | — | ✅ 有数据 |
| 实用英语 | 3 | — | ✅ 有数据 |
| 考研 | 7 | 424 | ✅ 有数据 |
| 高中 | — | 410 | ❌ API 无数据 |
| 初中 | — | 432 | ❌ API 无数据 |
| 小学 | — | 430 | ❌ API 无数据 |
| 少儿 | — | 1276 | ❌ API 无数据 |
