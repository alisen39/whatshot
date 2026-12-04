<div align="center">

# 🔥 WhatsHot · 什么火了

**把 400+ 个网站的热搜、快讯与金价，整理成同一种格式。**

支持 **网页直看 · 免登录 RSS · AI 助手（MCP） · 终端 CLI · JSON API · 本地历史存档**

[在线体验 whatshot.top](https://whatshot.top) · [免登录 RSS & 开发者页](https://whatshot.top/developers) · [30 秒接 AI（MCP）](https://github.com/alisen39/whatshot-mcp) · [1 分钟本地运行](#1-分钟本地跑起来) · [数据源列表](#支持的数据源)

[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![Routes](https://img.shields.io/badge/routes-414-orange)](#支持的数据源)
[![MCP](https://img.shields.io/badge/MCP-whatshot--mcp-purple)](https://github.com/alisen39/whatshot-mcp)
[![Live](https://img.shields.io/badge/live-whatshot.top-0e979d)](https://whatshot.top)

<a href="https://whatshot.top/">
  <img src="docs/images/whatshot-web.png" alt="WhatsHot 网页版首页：覆盖 300+ 平台、近 2,000 个榜单、快讯来源与 AI 模型发布" width="880">
</a>

<br>

<table>
  <tr>
    <td align="center" width="50%">
      <a href="https://whatshot.top/events">
        <img src="docs/images/whatshot-events.png" alt="WhatsHot 热点事件综合榜：跨平台聚合热搜与报道，展示 24 小时热度曲线" width="430">
      </a>
      <br><sub><b>跨平台热点事件</b> · 聚合多平台热搜与报道、24 小时热度曲线</sub>
    </td>
    <td align="center" width="50%">
      <a href="https://whatshot.top/ai-timeline">
        <img src="docs/images/whatshot-ai-timeline.png" alt="WhatsHot AI 模型发布时间线：区分官方确认、媒体报道与传言" width="430">
      </a>
      <br><sub><b>AI 模型发布时间线</b> · 区分官方确认、媒体报道与未证实传言</sub>
    </td>
  </tr>
</table>

<sub>以上页面均基于本项目采集能力构建：<a href="https://whatshot.top">whatshot.top</a></sub>

</div>

---

## 先说你能直接拿来干什么（不用先装环境）

如果你只是想看热点或订阅信息，**不需要克隆代码**：

1. **直接看网页**：打开 **[whatshot.top](https://whatshot.top)**，实时热榜、跨平台热点事件、AI 模型时间线、品牌金价均免登录直看。
2. **零登录订阅 RSS**：任何榜单都能直接丢进 Folo / Inoreader / NetNewsWire / Feedly：
   - 微博实时热搜：`https://api.whatshot.top/api/v1/rss/weibo?boardKey=hot`
   - 东方财富重要快讯：`https://api.whatshot.top/api/v1/rss/eastmoney?boardKey=type%3Dimportant`
   - 更多榜单地址见 [whatshot.top/developers#rss](https://whatshot.top/developers#rss)
3. **让 Claude / Cursor 替你盯全网热点（MCP）**：
   配套开源服务 **[whatshot-mcp](https://github.com/alisen39/whatshot-mcp)** 已上架官方 MCP Registry，托管端点 `https://mcp.whatshot.top/mcp` 30 秒配好即用（也支持连你本地部署的 WhatsHot）。

---

## 为什么值得 Star / 自托管？

日常看热点常遇到四个麻烦：**来源太散**、**格式各异**、**看不了历史**、**AI 拿不到实时榜单**。WhatsHot 把 414 个采集路由收拢成一套统一接口：

| 你想做的事 | WhatsHot 怎么解决 |
| --- | --- |
| **终端一秒扫热榜** | `uv run whatshot weibo` 直接看，支持 `plain` / `json` / `markdown` / `csv` |
| **自建 RSS 订阅源** | 启动本地 HTTP 服务后，任意路由加 `?rss=true` 即输出标准 RSS |
| **接进 AI 工作流** | 配合 [whatshot-mcp](https://github.com/alisen39/whatshot-mcp)，让 AI 助手查实时热榜、追事件、看走势 |
| **留存历史热搜与趋势** | 启动内置 **DuckDB 后台守护进程**，零外部数据库依赖即可按日存档与关键词检索 |
| **对比品牌金店克价** | 内置周大福、周生生、老凤祥、六福、中国黄金等金价路由，统一克价字段 |
| **做看板 / 机器人 / 日报** | 标准 FastAPI HTTP JSON 接口，双层缓存（无 Redis 自动降级内存缓存），MIT 可自由集成 |

---

## 1 分钟本地跑起来

### 第 1 步：准备环境与代码

安装 [uv](https://docs.astral.sh/uv/)（会自动管理 Python 3.12+，无需手配虚拟环境）：

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

克隆并安装依赖：

```bash
git clone https://github.com/alisen39/whatshot.git
cd whatshot
uv sync
```

### 第 2 步：在终端里直接查榜单

```bash
uv run whatshot weibo --limit 5 -f plain   # 微博实时热搜
uv run whatshot zhihu --limit 5 -f plain   # 知乎热榜
uv run whatshot cls --limit 5 -f plain     # 财联社电报
uv run whatshot github --limit 5 -f json   # 输出标准 JSON（另支持 markdown / csv）
uv run whatshot --help                     # 查看全部 400+ 可用路由
```

返回的 JSON 结构在所有 414 个路由间保持一致，包含 `title`、`url`、`hot`、`timestamp` 等统一字段：

```json
{
  "code": 200,
  "name": "weibo",
  "title": "微博",
  "type": "热搜榜",
  "updateTime": "2026-12-04T15:30:00Z",
  "total": 50,
  "data": [
    {
      "id": "...",
      "title": "MiniMax发布旗舰模型M4并在国产芯片实现推理部署",
      "hot": 780420,
      "url": "https://s.weibo.com/weibo?q=..."
    }
  ]
}
```

### 第 3 步：启动 HTTP API 与自托管 RSS（可选）

```bash
uv run python -m whats_hot_api
```

默认监听 `http://127.0.0.1:6688`：

| 地址 | 说明 |
| --- | --- |
| `http://127.0.0.1:6688/all` | 查看全部可用路由与参数 |
| `http://127.0.0.1:6688/weibo` | 查看微博支持的所有子榜单 |
| `http://127.0.0.1:6688/weibo/hot` | 微博实时热搜（JSON） |
| `http://127.0.0.1:6688/weibo/hot?rss=true` | 同一榜单的标准 RSS 订阅源 |

### 第 4 步：开启本地定时采集与历史检索（可选）

想保存历史榜单、按关键词回溯话题走势，或给本地 `whatshot-mcp` 提供历史能力：

```bash
uv sync --extra daemon
uv run whatshot daemon --config ./config.toml
```

守护进程使用单文件 **DuckDB**，无需安装 PostgreSQL / MySQL。详细配置见 [docs/daemon.md](docs/daemon.md)。

---

## 支持的数据源

当前内置 **414 个路由**（涵盖 **400+ 网站、2,000+ 细分榜单**），分为 **热榜 / 快讯 / 金价** 三类：

| 分类 | 代表平台 |
| --- | --- |
| **综合热搜** | 微博、知乎、百度、抖音、快手、今日头条、百度贴吧、豆瓣、虎扑、Google Trends |
| **科技与开发** | GitHub、Hacker News、Product Hunt、Stack Overflow、V2EX、稀土掘金、36氪、虎嗅、少数派、IT之家 |
| **AI 与科研** | OpenAI、Anthropic、Google DeepMind、Hugging Face、arXiv、Nature、Science |
| **财经与快讯** | 财联社、华尔街见闻、金十数据、东方财富、同花顺、第一财经、雪球 |
| **新闻资讯** | 澎湃新闻、新华网、人民网、央视网、腾讯新闻、联合早报、BBC、Reuters、纽约时报 |
| **视频与音乐** | 哔哩哔哩、AcFun、腾讯视频、爱奇艺、猫眼电影、网易云音乐、QQ 音乐、YouTube、TikTok、Spotify |
| **游戏与 ACG** | Steam、NGA、米游社、原神、崩坏：星穹铁道、英雄联盟、游研社 |
| **生活与阅读** | 什么值得买、微信读书、豆瓣读书、喜马拉雅、懂球帝、中央气象台 |
| **品牌金价** | 周大福、周生生、老凤祥、六福珠宝、中国黄金、菜百首饰、周六福 |

运行 `uv run whatshot --help` 或访问本地 `/all` 获取完整清单。

---

## 开源 Core 与在线站 `whatshot.top` 的关系

为了避免误解，把两者的边界直接说清楚：

| 能力 | 开源本仓库（`alisen39/whatshot`） | 在线站（`whatshot.top`） |
| --- | --- | --- |
| 400+ 网站实时热榜 / 快讯 / 金价采集 | ✅ 全部开源（MIT） | ✅ 免登录直看 |
| 任意榜单 JSON API & RSS 输出 | ✅ 无调用次数限制 | ✅ RSS 免登录；托管 API 每天 50 次 |
| 本地定时采集、历史检索与趋势（DuckDB） | ✅ 内置 `daemon` | ✅ 登录后站内回看历史 |
| AI 助手接入（MCP） | ✅ 配合开源 [whatshot-mcp](https://github.com/alisen39/whatshot-mcp) 自托管 | ✅ 托管端点 `mcp.whatshot.top/mcp` |
| 跨平台热点事件聚合 & AI 模型发布时间线 | —（在线站扩展能力） | ✅ `/events`、`/ai-timeline` 免费浏览 |

---

## 常见问题

<details>
<summary><b>需要注册账号、申请 API Key 或安装 Redis / 数据库吗？</b></summary>

都不需要。直接 `uv sync` 即可运行：数据来自各站点公开页面与接口；未配置 Redis 时自动使用内存缓存；只有启用定时历史存档时才会自动生成本地 DuckDB 文件。

</details>

<details>
<summary><b>数据多久更新一次？如何强制拉取最新数据？</b></summary>

按请求实时抓取并缓存以控制上游频率（热榜默认 30 分钟、快讯默认 5 分钟）。需要立即刷新时，HTTP 地址后加 `?cache=false`，或在 CLI 加 `--cache refresh`。

</details>

<details>
<summary><b>海外网站（GitHub / NYT / BBC 等）拉不到怎么办？</b></summary>

可在 `.env` 中通过 `ROUTE_PROXY` 按域名配置代理，仅让需要的海外源走代理。详细配置见 [docs/api.md](docs/api.md#配置)。

</details>

<details>
<summary><b>某个网站改版失效了，或者想加新数据源？</b></summary>

网站改版很常见，欢迎直接提 Issue 反馈，或提 PR 修复。新增一个数据源通常只需在 `whats_hot_api/routes/` 下新增一个路由模块，步骤见 [docs/development.md](docs/development.md#新增路由)。

</details>

<details>
<summary><b>代码和数据可以商用吗？</b></summary>

本项目代码采用 MIT 协议可自由使用；抓取到的内容版权归原来源网站所有，请遵守来源网站的服务条款并合理控制抓取频率。

</details>

---

## 开发者文档

- [HTTP API 与配置](docs/api.md)：接口响应格式、查询参数、金价字段、缓存与 `ROUTE_PROXY` 代理配置、CLI 详解
- [定时采集与历史数据](docs/daemon.md)：DuckDB `daemon`、Backend Contract v1 与本地 MCP 对接
- [开发与扩展](docs/development.md)：新增路由、快讯回溯声明、作为 Python 库嵌入、运行测试
- [whatshot-mcp](https://github.com/alisen39/whatshot-mcp)：配套开源 Streamable HTTP MCP 服务器

## License

[MIT](LICENSE) · 第三方代码授权声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
