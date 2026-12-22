# HealthLens 线上实测核实结论（2026-11-23）

> 核实方式：本地只读诊断（git 状态、pyproject、前端源码、vite 配置）+ 线上 HTTP 实测（curl 状态码/Content-Type、Playwright 浏览器渲染、console 捕获）。
> 未改动任何项目代码、未启动任何服务、未做任何远程写操作。

## 核心反转：白屏当前无法复现

验证记录称「打开 healthlens.cc 首页白屏 rootLen=0」。**实测无法复现**：

- 线上 SPA `/app/` 实际可运行：浏览器加载后被路由守卫重定向至 `/app/login`，登录页完整渲染（导航栏 15 个入口、语言切换、验证码/验证器登录、手机号输入、用户协议），Console **0 errors**，i18n 中文文案全部正常。
- JS asset `/app/assets/index-Dyo1FQCI.js` HTTP 200、`content-type: application/javascript`，加载正常。
- 根路径 `/` 返回内容型 GEO 首页（内联样式：修复方案、今日推荐·人参五味养生粥、AI 方案生成），非白屏。

推断：验证记录所述白屏为**历史或瞬时状态**（如旧部署结构、部署窗口、CDN 缓存），当前线上已通过「根路径保留内容型首页 + SPA 移入 /app/ 子路径」的结构调整解决。**白屏不是当前问题，修 i18n 的建议无据可依。**

## 核实项明细

| 核实项 | 状态 | 证据 |
|---|---|---|
| 线上 SPA /app/ 可用性 | ✅ 已确认 | /app/login 完整渲染，Console 0 errors |
| JS asset 加载 | ✅ 已确认 | index-Dyo1FQCI.js HTTP 200 application/javascript |
| 根路径 / 内容型首页 | ✅ 已确认 | 内联 GEO 首页（人参五味养生粥/修复方案） |
| 白屏 rootLen=0 | ❌ 无法复现 | 与验证记录矛盾，当前线上正常 |
| i18n 白屏根因 | ❌ 不支持 | react-i18next v17 内联资源，线上中文文案正常 |
| 本地版本领先 | ✅ 已确认 | 本地 pyproject 0.40.0，git origin/main..HEAD 共 7 未推 commit |
| 测试规模 | ✅ 已确认 | 107 个 test_*.py 文件（未实际运行 pytest，仅文件级统计） |
| 线上后端 API | ❌ 同域无真实后端 | /api/v1/health、/api/v1/bio/cadd/capabilities 均返回 200 + text/html；POST /api/v1/connections/upload 返回 000 连接失败 |

## 结论与建议

1. **不修 i18n、不改任何代码**——白屏不存在，无据改动反而引入风险。
2. **线上同域无真实后端 API**——前端默认 `API_BASE='/api/v1'`（client.js 第 3 行），但线上 `/api/v1/health`、`/api/v1/bio/cadd/capabilities`（前端真实调用的 GET 端点）均返回 200 + text/html（Cloudflare Pages 对未命中路径的 fallback），POST `/api/v1/connections/upload` 返回 000 连接失败。**前端所有 `/api/v1/*` 调用在线上都会失败**：SPA 能渲染，但登录/注册/八轴评估/报告等实际功能不可用。后端可能未部署到该域、未配置 Pages Function/Worker，或需独立后端地址（未发现 `VITE_API_BASE` 环境变量，仅 client.js 默认值）。
3. **7 个未推 commit 属正常开发领先**（本地 0.40.0），不代表线上损坏；是否推送由用户决定，本核实未做任何远程写操作。
4. **测试规模**：107 个 test_*.py 文件与验证记录「2063 测试通过」规模吻合，但本次未实际运行 pytest，属文件级统计。

## 诚实边界

- 白屏无法复现，但不能 100% 断言验证记录「错误」——可能验证时确为瞬时/历史状态。**当前线上可用的结论仅代表 2026-11-23 实测时点。**
- 「线上同域无真实后端」基于 HTTP 状态/Content-Type 推断：GET 端点返回 HTML fallback、POST 端点连接失败。未排除后端在独立子域/不同端口或需认证前缀的可能；未发现 `VITE_API_BASE` 环境变量，仅有 client.js 默认值 `/api/v1`。
- 线上后端版本（验证记录称 0.37.0）无法核实：同域无后端 JSON 端点暴露。
- 白屏验证仅覆盖根路径 `/` 与 `/app/login`；未逐页点击其余路由（八轴稳态、健康报告等），其 API 依赖在无后端时必然失败。
- 本次未执行 pytest、未查生产库（测试账号存在性未核实，也不应擅查）。
