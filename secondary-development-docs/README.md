# DB-GPT 二次开发入门手册

这份文档是给第一次接触这个项目的开发者看的。目标不是让你一次读懂所有代码，而是让你知道：

- 这个项目大概由哪些部分组成。
- 第一次上手应该从哪些文件开始看。
- 修改一个功能时，该从前端、接口、服务还是配置入手。
- 哪些目录是源码，哪些目录是构建产物，不应该手改。

如果你只记住一句话：**先从启动入口和一条完整功能链路看起，不要从全仓库开始读。**

---

## 1. 先建立一个整体印象

这个项目是一个 **Python 后端 + Next.js 前端** 的 AI 数据应用平台。

后端负责：

- 提供 Web API。
- 管理模型、数据源、知识库、Agent、Flow、文件、评测等能力。
- 连接数据库、向量库、LLM 服务。
- 启动 FastAPI Web 服务。

前端负责：

- 提供浏览器里的管理界面和聊天界面。
- 调用后端 API。
- 展示模型、数据源、知识库、Agent、Flow 等页面。

部署时：

- 后端默认监听 `5670`。
- 前端会被构建成静态文件，由后端一起托管。
- 生产环境通常用 Docker Compose + Nginx。

---

## 2. 第一天应该从哪些文件开始看

不要一上来读所有目录。建议按这个顺序看。

### 第 1 个文件：后端启动入口

先看：

```text
packages/dbgpt-app/src/dbgpt_app/dbgpt_server.py
```

重点看这些函数：

- `mount_routers(app)`
- `mount_static_files(app, param)`
- `initialize_app(param, args=None)`
- `run_uvicorn(param)`
- `run_webserver(config_file)`

你需要理解的不是每行代码，而是这几个问题：

- Web 服务是在哪里创建的？
- API 路由是在哪里挂载的？
- 前端静态文件是在哪里挂载的？
- 配置文件是怎么传进来的？
- 服务最后是怎么启动到 `5670` 端口的？

这个文件是整个 Web 应用的入口地图。

---

### 第 2 个文件：运行配置

再看：

```text
configs/dbgpt-proxy-siliconflow-mysql.toml
```

重点看：

```toml
[service.web]
host = "0.0.0.0"
port = 5670

[service.web.database]
type = "mysql"

[models]
```

你需要理解：

- 后端服务监听哪个端口。
- 元数据数据库用什么。
- 默认模型、Embedding、Reranker 怎么配置。
- API Key 通常通过环境变量传入。

以后你接模型供应商、换数据库、调服务端口，大概率先从 `configs/*.toml` 开始。

---

### 第 3 个文件：前端配置

看：

```text
web/next.config.js
```

重点看：

```js
const BASE_PATH = process.env.BASE_PATH || "";
basePath: BASE_PATH,
assetPrefix: BASE_PATH,
```

你需要理解：

- `BASE_PATH` 决定前端是否部署在子路径，比如 `/db-gpt`。
- `assetPrefix` 决定 JS/CSS 等静态资源从哪里加载。
- 子路径部署时，前端必须用正确环境变量重新构建。

---

### 第 4 个文件：前端 API 封装

看：

```text
web/client/api/index.ts
web/utils/ctx-axios.ts
```

你需要理解：

- 前端请求后端时使用 `API_BASE_URL`。
- 大多数接口最终通过 axios 调用。
- 改接口地址、统一请求头、超时时间、错误处理，通常从这里找。

---

## 3. 主要目录说明

### 后端核心目录

```text
packages/dbgpt-app
```

应用装配层。你可以理解为“把各个模块拼起来启动”的地方。

适合改：

- 启动流程。
- FastAPI 路由挂载。
- 初始化逻辑。
- 静态前端托管。
- 全局中间件。

不建议一上来在这里写具体业务逻辑。

---

```text
packages/dbgpt-serve
```

主要业务服务层。大部分二次开发功能应该优先从这里找。

常见子目录：

```text
agent          Agent 和应用相关能力
conversation   会话相关能力
datasource     数据源管理
dbgpts         DB-GPT 应用/插件相关
evaluate       模型评测
feedback       反馈
file           文件服务
flow           Flow / AWEL 工作流
model          模型管理
prompt         Prompt 管理
rag            知识库/RAG 服务
```

如果你要加一个新的业务接口，通常应该先判断它属于这些模块里的哪一个。

---

```text
packages/dbgpt-core
```

底层框架能力。这里是共享内核。

包括：

- Agent 框架。
- RAG 抽象。
- 模型接口。
- 存储抽象。
- CLI。
- 配置和工具函数。

新手二开时尽量少动这里。这里一改，影响范围很大。

---

```text
packages/dbgpt-ext
```

扩展实现层。

适合改：

- 新增数据源适配。
- 新增向量数据库适配。
- 新增模型供应商适配。
- 调整 RAG 具体实现。

---

### 前端目录

```text
web
```

前端源码目录。

常见位置：

```text
web/pages              页面
web/components         旧组件/通用组件
web/new-components     新组件
web/client/api         API 请求封装
web/hooks              React hooks
web/utils              工具函数
web/locales            国际化
```

前端二开只应该改 `web` 下面的源码。

不要手改：

```text
web/.next
web/out
packages/dbgpt-app/src/dbgpt_app/static
```

这些是构建产物。

---

## 4. 一条功能链路应该怎么看

二次开发时，不要问“我要读哪个模块”，而是问：

> 用户在页面上点了什么？这个动作调用了哪个 API？API 后端路由在哪里？服务逻辑在哪里？

一般链路是：

```text
前端页面/组件
  -> web/client/api 或 web/utils/ctx-axios
  -> 后端 FastAPI router
  -> service
  -> dao/model/storage
  -> 数据库、模型、向量库、文件系统或外部 API
```

举例：如果你要改“数据源管理”。

先搜前端：

```bash
rg "datasource|datasources" web
```

再看 API：

```text
web/client/api/request.ts
```

你会看到类似：

```ts
GET('/api/v2/serve/datasources')
POST('/api/v2/serve/datasources')
```

然后搜后端：

```bash
rg "serve/datasources|datasources" packages/dbgpt-serve packages/dbgpt-app
```

再进入对应的 router、service、model。

这个方法比从目录树硬读有效得多。

---

## 5. 常见开发任务应该从哪里开始

### 我要改一个前端页面

从这里开始：

```text
web/pages
web/components
web/new-components
```

然后顺着 API 调用去：

```text
web/client/api
web/utils
```

改完后本地前端开发：

```bash
cd web
yarn dev
```

---

### 我要改一个后端接口

先找接口路径：

```bash
rg "/api/v1/xxx|/api/v2/xxx" packages
```

通常落在：

```text
packages/dbgpt-serve/src/dbgpt_serve
packages/dbgpt-app/src/dbgpt_app/openapi
```

如果是新业务能力，优先放在 `dbgpt-serve` 的对应模块里。

---

### 我要新增模型供应商

优先看：

```text
configs
packages/dbgpt-ext
packages/dbgpt-core/src/dbgpt/model
```

不要一开始就改 `dbgpt-app`。

---

### 我要新增数据源类型

优先看：

```text
packages/dbgpt-serve/src/dbgpt_serve/datasource
packages/dbgpt-ext/src/dbgpt_ext/datasource
web/components/database
web/client/api
```

一般会同时涉及：

- 后端数据源类型定义。
- 连接测试。
- 前端表单。
- 配置参数展示。

---

### 我要改知识库/RAG

优先看：

```text
packages/dbgpt-serve/src/dbgpt_serve/rag
packages/dbgpt-ext/src/dbgpt_ext/rag
packages/dbgpt-core/src/dbgpt/rag
```

理解顺序：

1. API 层。
2. Service 层。
3. Retriever / Assembler / Storage。
4. Embedding / Vector store。

---

### 我要改 Agent

优先看：

```text
packages/dbgpt-serve/src/dbgpt_serve/agent
packages/dbgpt-core/src/dbgpt/agent
```

一般业务 Agent 在 `dbgpt-serve`，底层抽象在 `dbgpt-core`。

---

### 我要改部署方式

优先看：

```text
docker-compose.yml
configs/*.toml
nginx/
web/next.config.js
```

如果部署到 `/db-gpt/` 子路径，前端构建要用：

```bash
cd web
BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile
```

---

## 6. 哪些文件不要随便改

### 不建议新手直接改

```text
packages/dbgpt-core
```

这是共享内核，改动影响范围大。

---

### 不要手改构建产物

```text
web/.next
web/out
packages/dbgpt-app/src/dbgpt_app/static
```

正确做法：

1. 改 `web` 源码。
2. 重新构建。
3. 让构建脚本生成静态文件。

---

### 不要把环境信息写死进源码

不要在 Python 或 TypeScript 里硬编码：

- API Key。
- 数据库密码。
- 服务器 IP。
- 模型服务地址。
- Nginx 子路径。

这些应该放在：

```text
configs/*.toml
.env
docker-compose.yml
Nginx 配置
```

---

## 7. 本地运行方式

### 后端依赖

项目使用 `uv` 管理 Python workspace。

常用同步命令：

```bash
uv sync --all-packages \
  --extra base \
  --extra proxy_openai \
  --extra rag \
  --extra storage_chromadb \
  --extra dbgpts
```

### 启动后端

示例：

```bash
uv run dbgpt start webserver --config configs/dbgpt-proxy-siliconflow-mysql.toml
```

默认访问：

```text
http://localhost:5670
```

### 前端开发

```bash
cd web
yarn install
yarn dev
```

### 前端静态构建

普通构建：

```bash
cd web
yarn compile
```

子路径 `/db-gpt` 构建：

```bash
cd web
BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile
```

---

## 8. 推荐的学习路线

### 第 1 天：跑起来

目标：

- 知道服务怎么启动。
- 知道配置文件在哪里。
- 知道前端和后端怎么连接。

看这些文件：

```text
packages/dbgpt-app/src/dbgpt_app/dbgpt_server.py
configs/dbgpt-proxy-siliconflow-mysql.toml
web/next.config.js
web/client/api/index.ts
```

---

### 第 2 天：看一条接口链路

目标：

- 从前端按钮找到 API。
- 从 API 找到后端 router。
- 从 router 找到 service。

练习建议：

```bash
rg "datasources" web packages
```

从数据源管理开始看，因为它比较典型。

---

### 第 3 天：改一个很小的前端文案或字段

目标：

- 熟悉前端页面结构。
- 熟悉 API client。
- 熟悉构建过程。

不要一开始改复杂交互。

---

### 第 4 天：改一个后端返回字段

目标：

- 熟悉 router、schema、service。
- 知道测试应该放在哪里。

只改一个小接口，不要顺手重构。

---

### 第 5 天：开始你的真实二开需求

这时再根据真实需求判断：

- 是前端功能？
- 是后端业务？
- 是模型供应商？
- 是数据源？
- 是 RAG？
- 是部署？

再进入对应模块。

---

## 9. AI Coding 时怎么提需求

为了让 AI 助手更稳定地改这个项目，建议你以后这样描述需求：

### 好的需求描述

```text
我要在数据源列表页新增一个字段，后端接口也返回这个字段。
请先找到前端页面、API client 和后端 datasource service，再做最小修改。
不要改生成的 static 文件。
```

或者：

```text
我要新增一个模型供应商配置，不要动核心框架，优先通过 configs 和 ext 层实现。
```

### 不推荐的需求描述

```text
帮我看看这个项目，然后改一下数据源。
```

这种太大，AI 很容易读太多文件，或者改错边界。

---

## 10. 二次开发时的基本原则

1. 先找入口，再找链路。
2. 先改源码，不手改构建产物。
3. 先小改，不大重构。
4. 配置放配置文件，不写死在代码里。
5. 后端业务优先看 `dbgpt-serve`。
6. 应用启动优先看 `dbgpt-app`。
7. 前端只从 `web` 开始。
8. 改完说明验证方式。

这套原则会让你在一个大项目里不迷路。

