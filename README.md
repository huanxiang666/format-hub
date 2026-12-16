# 格式工坊 Format Hub

一台机器部署，整个团队通过浏览器处理文件。文件在部署机器本地转换，支持 Windows、macOS、Linux、Android、iOS 浏览器客户端。

[下载发行包](https://github.com/huanxiang666/format-hub/releases) · [问题反馈](https://github.com/huanxiang666/format-hub/issues) · [引擎来源清单](engine-sources.json)

## 开始使用

**优先下载 Releases 中与你系统匹配的发行包，解压到可写目录。**

- Linux x64：运行 `./format-hub`。完整包包含 Python、FFmpeg、LibreDWG、中文字体和 LibreOffice。
- Windows x64 完整引擎包：双击 `启动格式工坊.cmd`。包内包含 Python、LibreOffice、FFmpeg、LibreDWG和字体，首次启动无需联网下载引擎。
- macOS arm64 / Intel x64：包内含 LibreOffice.app、FFmpeg和应用运行环境，运行包内 `.command` 启动。未随包提供DWG转换器；请使用授权的外部DWG引擎或先从CAD软件另存DXF。以本版Release附件及验收记录为准。
- 完整包体积更大，用一次下载换取离线开箱即用。v1.1.0精简Windows包仍保留，其首次下载行为与完整包不同。

打开 `http://127.0.0.1:8765`；同一局域网的同事打开 `http://部署机器IP:8765`。启动窗口会显示地址。电脑需要保持开机；公网部署请使用 HTTPS 反向代理并设置团队口令。

Linux 完整包当前构建环境为 **Ubuntu 26.04 x64 / glibc 2.43**，转换隔离需要 **Linux 6.7+、Landlock ABI 4+、libseccomp**。其他发行版不承诺二进制兼容；可使用下述源码或 Docker 构建。Windows发行包须以Release附带的CI验收结果为准，不将脚本存在当作实机通过。

## 网页运行设置与 CAD 批量队列（v1.3.0）

页面右上角的「运行设置」可修改任务并发、普通/CAD单任务秒数、媒体编码线程、单任务内存、文件与队列容量、保留时间。修改会保存至数据目录的 `settings.json`，重启后仍有效；已有保存值优先于 `FORMAT_HUB_*` 环境变量，环境变量只作为首次默认值。降低并发会等待现有任务完成，不会为了腾名额停止正在转换的图纸。任务提交时固定自己的资源与超时参数，已排队及运行中的任务保留原参数，后续设置用于之后提交的任务。

CAD 多文件默认每个文件拆为独立任务，分别排队、计时、取消与下载；一份失败不牵连其他文件。普通任务初始上限600秒，CAD初始上限3600秒，可在网页设置为7200秒等更长时间，上限86400秒。任务并发数范围1–32；并发表示同时处理文件数，单张CAD图纸的解析/绘制主要串行，不承诺随并发数成倍加速。媒体线程数单独控制FFmpeg解码与编码，线程和并发过高会增加内存占用。

部署电脑通过回环地址直连、且不经过转发代理时可直接管理；远程或经过代理修改需要独立管理员口令，来源为 `FORMAT_HUB_ADMIN_TOKEN`，未配置则首次生成到数据目录的 `admin-token` 文件（仅部署用户可读）。团队访问口令不授予管理员权限。反向代理不得通过伪造转发地址获得本机管理权限；原生启动器关闭代理头信任。

## v1.4.1：DWG 引擎升级与转换自修复

- **LibreDWG 0.14 → 0.15**：Linux 完整包内置引擎与 Windows 引擎下载清单同步升级到 LibreDWG 0.15（官方归档 SHA256 锁定）。0.15 修复了大量 AC1021 解码崩溃（HATCH 短句柄、bit-reader 溢出、未知自定义类），实测此前在 0.14 下 SIGSEGV 的 AC1021 图纸现已可正常转换。
- **DXF 转换自修复**：DWG→DXF 后自动清理引用缺失块定义的图元（如匿名块 `A$…`），并在图幅变量缺失时按模型内容推算范围；修复动作会以警告形式提示复核受影响区域，不静默通过。
- 真实 AC1021 厂房图端到端验证：DWG 直接上传 → PDF/SVG/PNG/DXF 输出全链路成功（15,545 实体、9,867 矢量路径）。第三方插件自定义对象（如电子签章代理实体）不参与几何渲染，仍需人工复核。

## v1.4.0：CAD PNG、额度提速与DWG兼容提示

- CAD可直接导出PNG点阵预览，也保留可打印/可编辑的PDF与SVG矢量输出。PNG默认DPI 150可处理A0尺度画布，可调72–600；输出上限为6000万像素，超限会提示降低DPI或改用PDF/SVG。
- LibreDWG/DWG子进程现有独立时限并在超时时终止；Linux配额扫描缓存最长2秒，上传请求开始和任务结束仍强制核验；上传字节预留在复制到任务目录后原子交接，CAD字体逐任务复制会在入队前重新计入实际占用。过额发现延迟最多约2秒，Linux单任务文件上限和磁盘剩余空间检查仍独立有效。1000个任务目录的本地合成基准中，20次查询从0.84秒降至0.056秒；这是本机合成数据微基准，不代表所有磁盘和队列规模。
- 首页强化工具区、文件上传区与任务队列的层次，保留原有布局和功能，在375、768、1440像素视口检查横向溢出与关键元素计算样式。

### 本次DWG样本测试说明

## DWG 样本兼容性边界

本次仅对一份 AC1021 DWG 样本执行 LibreDWG 0.14 测试：default、R2010 与 minimal 三种模式均在约 1.7 秒后以 SIGSEGV 退出，日志出现 HATCH short-handle、自定义 class 与 bit-reader overflow；输出 DXF 不完整（缺少 ENDSEC），任务被标为失败且没有可下载结果。**该样本未成功转换；这只能证明此文件在当前 LibreDWG 0.14 路径失败，不能据此判断源图纸已损坏或其他 DWG 也失败。**

如需继续转换，可在经审核的 CAD 工作站将源图另存为 AC1021 DXF，再上传并逐项核对图层、文字、HATCH 及签章对象；DXF 预览未经图纸责任人确认，不得用于设计或施工定版。LibreDWG 0.15 官方包在本机未能下载并通过大小/SHA 校验，未编译或运行。ODA File Converter 文件也未完整取得；其官方 FAQ 对非会员示例工具注明非商业用途，因此当前未用于工厂商业图纸，也未纳入发布包。

**公开信息最小化：**为保护用户图纸隐私，本文不记录文件名、工厂/项目/签章名称、原始路径、文件大小、SHA256 或内部日志。

## 这次完善的交互

- **图片实时预览与裁剪**：鼠标/触屏选区、拖动、数字选区、重置；一寸、二寸、头像预设；尺寸模式、底色、质量档位中文显示。
- **图片输出参数**：像素尺寸、旋转、画布颜色、DPI、JPEG/WebP 文件大小上限。裁剪发生在EXIF方向校正之后，服务端再次检查坐标。
- **PDF合并**：文件选择器一次选多份，也可继续追加，支持上移下移，显示每份PDF页数。
- **PDF拆分**：上传后先读取真实总页数和前6页缩略图，再填写 `1-3,4-6` 等范围；加密文件填写密码后预览。
- **CAD 字体**：自带开源中文字体作为缺失字体替代；可上传本次任务的 TTF/TTC/OTF/SHX，真实字体优先。支持快速、均衡、精细三档曲线质量。
- **相关文件名**：下载结果保留原上传文件名线索；合并结果带首份名称和数量。服务器内部仍用随机任务目录与序号文件名，避免路径穿越和同名覆盖。

图片预览用于确认选区和布局，压缩后的精确字节数以下载结果为准。红蓝白底是画布填色，不包含自动人像抠图；动画文件的首帧/多帧规则会明确提示。

## 工具一览

| 类别 | 功能 |
|---|---|
| 图片 | PNG/JPG/WebP/BMP/TIFF/ICO/GIF/AVIF互转、尺寸/选区裁剪、质量与大小上限、旋转、水印、去EXIF、DPI、多图PDF |
| PDF | 合并、拆分、页码提取重排、旋转、无损整理、文字提取、图片、水印、页码、AES256加密与使用正确密码解密 |
| PDF与Word | 可编辑DOCX、整页图片型DOCX两种模式 |
| Office/ODF | DOC/DOCX/ODT/RTF/TXT、XLS/XLSX/ODS/CSV、PPT/PPTX/ODP各自同类转换及PDF输出 |
| 音视频 | MP4/MKV/MOV/AVI/WebM；MP3/WAV/FLAC/OGG/M4A/AAC/Opus转换与音轨提取 |
| CAD | DWG→DXF/PDF/SVG；DXF→PDF/SVG/规范化DXF；中文字体替代、任务字库和曲线质量 |
| OFD | PDF与图片型OFD双向转换，严格检查不支持对象 |
| SVG | 自包含SVG→PNG/PDF |
| 压缩包 | ZIP/TAR/TAR.GZ安全重打包 |

**能力边界**：扫描PDF没有自动OCR；复杂Office版式/宏/动画/外链需复核；CAD为模型空间二维输出，未实现DXF→DWG或版本互转；OFD只支持图片型，文字/矢量发票与签名等明确报错；无损PDF整理未保证体积缩小；字幕/附件/多音轨不自动保留；暂不支持RAR/7Z。

## 团队、数据与限制

默认单文件200MB、每任务30个文件、2个转换进程、40个等待任务，文件保留24小时并定期清理。任务和结果按浏览器会话隔离，同一浏览器返回可继续下载；清除Cookie或换浏览器不显示原会话记录。本版不含跨设备账户同步和SSO。

源码部署默认数据在项目 `data/`。原生发行包默认使用用户数据目录：

- Windows：`%LOCALAPPDATA%\format-hub\data`
- Linux：`~/.local/share/format-hub/data`（遵循XDG_DATA_HOME）
- macOS源码默认仍为项目data，若打包则为`~/Library/Application Support/format-hub/data`

可用 `--data-dir` 指定独立数据目录。不要把原生发行包数据放进应用程序/引擎目录。Linux任务子进程继承文件与网络隔离、超时、并发及容量约束；字体和PDF预览也在隔离子进程内处理。Windows/macOS原生没有Linux Landlock隔离，公网不可信上传建议放入受限容器。

启用团队口令：设置 `FORMAT_HUB_TOKEN` 环境变量后启动。不要把口令写入URL、源码或提交到GitHub。

## 引擎与国内网络

小型引擎随包提供。完整引擎版将较大的Office引擎也装入包内，不再在用户首次启动时下载。构建时仍使用**固定HTTPS源、固定SHA256、下载/解包预算、原子落盘**准备引擎，不写用户系统Office安装。精简/源码部署保留可选引擎准备命令。源与许可证见 [engine-sources.json](engine-sources.json)。源码安装优先清华PyPI，失败回落官方PyPI。

```bash
# 完整包离线启动，不下载引擎
format-hub --offline
# 精简/源码部署保留固定白名单引擎命令
format-hub --install-engine windows-office
format-hub --install-engine windows-dwg
```

所有下载源都可能受网络环境影响，下载器失败会显示具体源和原因，不把失败标成已安装。GitHub发布页有源码、引擎来源、校验文件和平台验收说明。未把不明镜像设为自动执行来源。

## 源码启动

Python 3.12，Linux/macOS：

```bash
python3 bootstrap.py --source
bash start.sh
```

Windows：安装Python后可使用源码 `start.bat`；普通用户优先下载发行包。源码版Office需可用`soffice`，或使用`SOFFICE`指定引擎。当前Ubuntu的项目内Office组装可用`python3 setup_office.py --download`，该脚本非通用发行版安装器。

```bash
python run.py --host 0.0.0.0 --port 8765 --data-dir /独立数据目录
```

Linux源码启动会编译Office IPC适配库，需要C编译器；完整发行包已经编译好。不能满足Landlock/系统库条件时任务明确失败，不会静默关闭隔离。

## Docker

```bash
docker compose up -d --build
```

镜像包含Office、FFmpeg和字体，DWG引擎需为目标架构配置`DWG2DXF`。宿主内核及容器系统调用策略必须支持Landlock/seccomp；Docker路径仍以实际CI/目标机验证说明为准。

## 主要配置

| 环境变量 | 默认 | 含义 |
|---|---:|---|
| FORMAT_HUB_HOST / PORT | 0.0.0.0 / 8765 | 共享监听地址与端口 |
| FORMAT_HUB_DATA | 见数据目录 | 独立任务数据根目录 |
| FORMAT_HUB_TOKEN | 空 | 团队访问口令 |
| FORMAT_HUB_WORKERS | 2 | 并发1–8 |
| FORMAT_HUB_TIMEOUT | 600 | 单任务秒数上限 |
| FORMAT_HUB_MAX_FILE_MB / MAX_FILES | 200 / 30 | 上传限制 |
| FORMAT_HUB_RETENTION_HOURS | 24 | 文件保留时间 |
| FORMAT_HUB_MEMORY_MB | 2048 | Linux worker虚拟内存上限 |
| FORMAT_HUB_JOB_MB / STORAGE_MB | 1024 / 10240 | 任务/全部文件预算 |
| FORMAT_HUB_MIN_FREE_MB | 512 | 磁盘保留空间 |
| SOFFICE / DWG2DXF / FFMPEG | 自动检测 | 对应引擎可执行路径 |

只启动一个HTTP进程，内部队列管理转换worker，勿配置多个Uvicorn进程。应用层容量预算有运行采样和完成检查，不等于文件系统硬配额。

## 开发和验证

```bash
python -m pytest tests -q
python -m unittest discover -s packaging -p test_bootstrap.py -v
node --check app/static/app.js
node --check app/static/editor.js
```

`GET /api/catalog`给出实际能力；`POST /api/inspect`读取PDF页数与预览；`POST /api/jobs`上传转换，`fonts`为可选CAD字体文件；`GET /api/jobs`仅返回本会话。完整契约在`/openapi.json`。

发布前验证真实文件、错误/边界、并发/会话、裁剪结果、字体和原视频，并从无关工作目录启动打包产物走HTTP转换。测试数据使用隔离临时目录，不进入发行包。

## 许可与来源

AGPL-3.0；第三方引擎和字体保持各自许可，见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) 和包内licenses。参考 [pdf2word](https://github.com/huanxiang666/pdf2word)、[pdftoolbox](https://github.com/huanxiang666/pdftoolbox)、[dwg2pdf](https://github.com/huanxiang666/dwg2pdf)、[pdf-to-ofd](https://github.com/huanxiang666/pdf-to-ofd)。用户文件不上传第三方转换网站。
