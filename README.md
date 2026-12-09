# 知芽 · 教材驱动的家庭学习平台

当前版本0.3.0（2026-12-09）：一年级语数英上下册主题配套初稿，共275课、834道基础选择题，另有84道换情境题和616项人工观察任务。语文125课、数学81课、英语69课。课程初稿与结构检查不等于专业教学审核或真实学习效果验收。

响应式Web支持平板触控和电脑鼠标。儿童端呈现重新编写的短讲解、原创矢量图卡、操作和练习；家长侧管理原教材、目标覆盖、书写口述等逐项观察及近7天证据报告。详见[验收记录](docs/06-实现进展与验收.md)与[交付和试用说明](docs/07-交付与家庭试用清单.md)。

## 启动

代码仓库：[Setlla/GROW_WITH_KNOWLEDGE](https://github.com/Setlla/GROW_WITH_KNOWLEDGE)。Netlify可托管前端，但不能直接运行当前Python＋SQLite完整后端，详见[部署评估](docs/08-Netlify部署评估.md)。仓库不包含原教材、家庭数据、缓存和测试产物；首次运行请按下列步骤下载教材。

需要Python 3.10或更高版本。项目不依赖Node构建。

```powershell
python -m pip install -r requirements.txt
python tools/download_textbooks.py
python server.py --host 0.0.0.0 --port 8765
```

电脑打开 http://localhost:8765 。iPad或安卓平板与电脑连接同一家庭网络，用Safari或Chrome访问 `http://电脑的局域网IP:8765`。电脑需保持运行；防火墙需允许该端口的家庭网络连接。只在本机使用时省略`--host`参数。

Windows也可在依赖准备完成后后台启动：`powershell -ExecutionPolicy Bypass -File .\start.ps1`；停止：`powershell -ExecutionPolicy Bypass -File .\stop.ps1`。启动日志在`data/server.log`和`data/server-error.log`。

同一服务地址共享一个家庭档案。不是云服务，也尚无独立账号、登录保护或多家庭隔离，不应直接暴露到公网。跨设备语音合成取决于设备声音库；当前没有录音上传、自动语音评分和原教材配套音频。

## 教材在哪里

- `resources/textbooks/`：6本完整原始PDF，文件名按学科和上下册编号。
- `resources/catalog.json`：来源链接、仓库路径、文件大小、页数、SHA256、版次核查状态。
- `resources/previews/`：封面和逐页阅读缓存。
- `resources/extracted/`：全文文字提取；原页面中的图片和排版仍以PDF为准。
- `resources/download-report.json`：最近下载结果。

语文选统编版，数学选人教版，英语选人教版一年级起点。仓库：[TapXWorld/ChinaTextbook](https://github.com/TapXWorld/ChinaTextbook)。数学上册核实为2022年8月第2版，其余版次待核；不能视为当前学校最新版本。下载只作为本地家庭学习参考，教材版权归原权利人，未取得对外再发布授权。

后续可重复执行下载命令，已有文件复用并重新校验。也可分科分册：

```powershell
python tools/download_textbooks.py --subjects english --terms 上 下
```

现已从仓库真实目录登记小学1—6年级语数英指定版本共36本，已下载一年级6本。家长端“添加后续教材”可以按年级、科目下载到电脑；通过下载队列查看状态、失败重试。支持服务器允许Range时续传`.part`文件；服务器不支持时从头下载，校验后入库，不把未完成文件显示为可用教材。其他科目、版本和学段仍待登记。

```powershell
python tools/index_textbooks.py
python tools/download_textbooks.py --subjects math --grades 2 --terms 上
```

## 已有功能

1. 儿童端首页、分科课程、复习入口；家长侧有资源管理、教材原书、教研覆盖和每课指导。
2. 六本已下载教材的来源查看、PDF下载、逐页阅读和页码跳转、自动阅读书签；原书只留在家长/教研侧。
3. 语文识字/拼音/课文/园地/口语交际、数学上下册主题、英语Starter及上下册12个单元和4次综合复习；逐课记录来源，并保留原曲、原录音等缺口。
4. 儿童短讲解、原创矢量图卡、字卡点读、点数配对、文具听辨、跨主题听词找图、可开关语音伴读；选择题验证、求助与未测记录。听词找图属于教学练习，不自动当作独立测评。
5. 服务端判分，SQLite持久保存；独立与提示后分开，未测不认定整组掌握。
6. 隔天建议复习，同日重复不算跨日保持；首版跨日门槛20小时是可调整产品规则，不是科学诊断标准。
7. 家长逐项勾选观察标准、记录独立或提示后表现；未满足全部标准不能标为独立完成。最近状态、观察历史与原标准快照均可导出；不由选择题替代书写、口述、背诵、听说或实物操作。
8. 课堂位置、题组和答案自动保存，刷新可恢复；只在最新内容真正写入后显示已保存。课程更新时拒绝旧草稿与旧测评提交，旧证据保留但不推断新版本掌握。三科分别推荐下一课。
9. 14节起步课有各2组额外情境题（共84题）。服务端优先分配较少呈现题组，打开即记录呈现，提交重试不重复计数；已见题、首次呈现题组与人工迁移证据分别显示。其余课程仍使用原题复测并辅以人工换材料观察，不冒称每课都有未见题库。
10. 家长近7天报告分科显示当前版本题组独立完成、首次呈现、使用帮助和最近人工观察；不合成为能力分。

## 数据和内容

- 课程：`content/chinese.json`、`content/math.json`、`content/english.json`。
- 服务：`server.py`；界面：`web/`；学习数据库：`data/learning.db`。
- 教材覆盖：`content/coverage/`；36本源资源：`resources/sources.json`；矢量学习材料：`web/materials.js`。
- 额外题组：`content/assessments/opening.json`；新英语图卡：`web/word-pictures.js`；数学与词汇材料：`web/year-materials.js`。
- 家长报告区分“本组选择题独立完成”与整体能力，英语有中文/图文支架的题不能代表独立听力或口语。
- 原始教材与儿童改编课分开。每课`source`记录已核实的纸面页与PDF页，不通过一个单元的统一页码推测所有课。`childText/childTitle/childPrompt`面向孩子，`text/prompt`保留家长指导。

## 验证

```powershell
python tools/verify_curriculum.py
python tools/verify_platform.py
python tools/verify_resources.py
```

验证使用临时数据库和本地生成的测试PDF，不污染家庭学习记录、不下载额外真实教材。先`python -m pip install -r requirements-dev.txt`，浏览器可用本机Chrome；若没有Chrome，执行`python -m playwright install chromium`。报告与截图在`test-results/`。`python tools/check_live.py`可只读检查已启动服务；首页加载失败时先核对`/api/health`版本并重启服务，Windows启动脚本会识别旧版本。

## 后续建设

仍需专业逐课教学审核、标准发音/原配音频资源、实体iPad/安卓和孩子试用；额外题组目前只覆盖14节起步课。录音上传、自动口语评分、独立账号、多孩子、云同步、完整离线及二年级以上课程尚未实现。长期全科目标按[综合计划](docs/00-综合计划与目标.md)推进，不能把本地一年级初稿视为所有学段已经完成。

详细方案见[综合计划](docs/00-综合计划与目标.md)、[产品设计](docs/05-全科平台产品设计.md)。
