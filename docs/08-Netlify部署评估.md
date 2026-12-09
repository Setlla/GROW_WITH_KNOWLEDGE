# Netlify部署评估

核查日期：2026-12-09。针对当前0.3.0代码，不表示已经部署或获得公网访问控制。

## 结论

网页前端可以部署到Netlify；完整项目不能按原样仅部署到Netlify。当前推荐保留本地运行；需要上线时，优先把完整Python应用部署到支持持续进程和持久磁盘的平台，再处理账号与访问控制。

| 当前组件 | Netlify适配情况 | 原因与需要的改动 |
| --- | --- | --- |
| `web/` HTML、CSS、JavaScript、SVG | 支持静态托管 | 但页面启动需要同源`/api/*`，只上传`web/`会加载失败 |
| `server.py` Python HTTP服务 | 不能直接作为Netlify网站运行 | 构建环境能运行Python不代表网站运行时会持续运行这个进程；当前Functions文档提供JS/TS处理器，不能直接把此服务当作Function |
| `data/learning.db` SQLite | 不能依赖Functions本地文件持久保存 | Functions为临时运行环境；需改为外部持久数据库及事务/迁移方案 |
| 教材下载后台线程与任务队列 | 不能直接沿用 | 当前队列在进程内，下载写入本地目录；需独立工作进程、持久任务状态与对象存储 |
| PyMuPDF逐页渲染、PDF Range响应 | 需另行实现或外置 | 依赖Python包、本地PDF与缓存；静态站点或现成JS函数不能直接运行当前实现 |
| 学习记录、家长观察、题组呈现与去重 | 需要后端 | 不能仅用静态JSON替代，否则记录与跨设备行为失效 |

## 可选部署方式

1. **完整后端平台部署（改动较少）**：选择支持Python持续服务和持久磁盘的主机/容器平台。前端继续由同一服务提供，避免跨域和代理改写。数据库、教材和页面缓存必须挂载持久存储并安排备份；不能放在每次发布会重置的目录中。
2. **Netlify前端＋独立Python后端**：Netlify发布目录设为`web`，无需Node构建；通过同源代理把`/api/*`和教材文件请求转发到公开HTTPS后端。后端仍需持续进程与持久磁盘。当前POST会校验Origin和Host，必须按可信代理部署方式适配并验证，不能只加一条重定向就宣称全功能可用。
3. **完全迁移到Netlify生态（改动较大）**：重写API为JS/TS Functions，迁移SQLite到外部数据库，教材与预览转对象存储，下载队列与PDF处理单独安排。需重新验收事务、题组首次呈现、重试去重、草稿、版本、Range与导出，不属于直接部署。

Netlify控制台导入本GitHub仓库并不会自动得到可用的完整应用。当前未加入会造成“页面发布成功但全部API失败”的默认Netlify配置，也未创建Netlify站点。

## 上线前仍缺少的条件

当前程序是可信家庭局域网应用：无登录、无多家庭隔离。部署成公开网站前，需要明确孩子/家庭身份、保护家长接口及学习记录，决定持久化位置和备份方式。原教材仅供本地参考，仓库公开不能视为原教材的公开分发授权。

本仓库排除`data/`、数据库备份、原教材PDF、页面缓存、教材全文提取与本地测试结果。首次在其他电脑运行，安装依赖后执行`python tools/download_textbooks.py`准备教材；正常学习功能仍通过`python server.py --host 0.0.0.0 --port 8765`启动。

## 官方依据

- [Netlify Functions overview](https://docs.netlify.com/build/functions/overview/)：函数由事件触发，在临时运行环境执行。
- [Get started with Functions](https://docs.netlify.com/build/functions/get-started/)：当前指南的JavaScript/TypeScript处理器和Functions目录。
- [Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/)：构建与发布配置；构建时环境不同于持续后端托管。

这份结论来自当前代码与官方文档核查；未进行Netlify账号操作、付费资源创建或线上部署验证。
