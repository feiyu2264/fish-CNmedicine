# 中药学 App 管理端（Windows exe）

统计安装量、收用户反馈、一键发公告。单个 exe，不依赖 .NET Core，Windows 自带 .NET Framework 4.7 就能跑。

## 编译

```bat
build.bat
```

脚本调用 `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`，产物是 `dist\zhongyao-admin.exe`（约 40 KB）。也可以直接双击已编译好的 `zhongyao-admin.exe`。

## 三个页签

**下载统计**
- 从 GitHub Releases 拉每个版本的 `download_count` 累加，表格按版本列出下载次数、发布时间。
- 如果开了内置服务器（见下），还会显示 `install.json` 里的设备数、今日新增。

**反馈**
- 读本地 `feedback.json`（内置服务器收集的），表格列出时间 / 版本 / 内容 / 联系方式，可按时间正序倒序切换，可标已读。
- 从 GitHub 拉反馈：需要 App 把反馈 POST 到某个服务器，静态 Pages 做不到，见「数据怎么流」。

**公告**
- 标题 + 正文，点「发布公告」→ 通过 GitHub Contents API 写 `data/announcements.json`（仓库里有 GitHub token 权限才能写）。
- App 启动时拉这个文件，第一次进入弹一次，用户点「知道了」后在本地记 `seen` 列表，之后不再弹。
- 表格里能看到历史公告状态（生效中 / 已下线）。

**设置**
- `GitHub Repo`（如 `feiyu2264/fish-CNmedicine`）、`GitHub Token`（只需该仓库 contents 写权限）、`HTTP 端口`（默认 8787）。
- 配置保存在 `%APPDATA%\zhongyao-admin\config.json`，token 不写进 exe，也不上传仓库。

## 内置服务器（可选）

勾上「启动本地服务」，exe 会监听 `http://0.0.0.0:8787`，给 App 用：

| 接口 | 方法 | 作用 |
| --- | --- | --- |
| `/api/ping` | GET `?iid=设备标识&ver=1.5` | 首次安装记一条，重复上报只更新 last 时间 |
| `/api/feedback` | POST `{name, contact, content, ver}` | 存一条反馈，返回 id |
| `/api/announcements` | GET | 返回当前已发布公告 |

App 端只要把 `site.template.html` 里的 `API_BASE` 改成这台机器的地址（例如 `http://192.168.1.10:8787`），重新打包即可。同一局域网内手机能直连；要让外网用户上报，得把 exe 放到有公网 IP 的机器上，或做个端口映射。

## 数据怎么流

- **下载量**：GitHub Releases 的 `download_count`（Pages 直链下载会被 GitHub 统计到）。exe 每次刷新去拉一次。
- **安装人数**：`/api/ping` 上报的 `iid` 去重计数；纯静态 Pages 没有后端，收不到，所以要么开内置服务，要么换成云函数。
- **公告**：exe 写仓库 `data/announcements.json` → Pages 发布 → App 拉取 → 本地 `zy.anno.seen` 记已弹过的 id。
- **反馈**：App POST `/api/feedback` → exe 存 `feedback.json`；exe 表格里按时间排序看。

## 已知限制

- 没有账号体系，谁拿到 exe 都能发公告（靠 token 权限兜底）。
- 反馈接口没有鉴权，公网部署时建议加一层反代和限流。
