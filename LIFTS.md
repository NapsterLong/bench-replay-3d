# 深蹲与罗马尼亚硬拉 · 双机位重建

本版为卧推项目增加站姿下肢动作。共享原有的图像关键点接口、人物几何、动画序列化、肌群变形、浏览器相机、逐次回放和打印工具。原来的卧推命令仍然独立可用。

## 本地运行

项目的「代码」与「数据」并列。默认输入是 `../数据/原始视频/深蹲硬拉/视角1` 和 `视角2` 的数字文件。本程序按这批已标注的录制设计。更换训练者、相机、运动顺序或场景后，需要重新校准。已有结果在[交付目录](../数据/运行/深蹲硬拉/交付/)。

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lifts.txt
(cd web && npm ci --ignore-scripts)
python lifts.py check
python -m unittest discover -s tests -v
```

验证环境是 macOS Apple Silicon、Python 3.11 和 Node 26。视频处理使用 FFmpeg 与 FFprobe。打印和视频渲染调用本机 Google Chrome，使用 WebGL 2。模型计算、组装、回放和打印不需要上传原片。第一次安装依赖需要包源。

| 命令 | 用途 |
| --- | --- |
| `python lifts.py check` | 只读核对原片、组别与数值观测数量 |
| `python lifts.py refit` | 从数值观测重算定稿和九个扰动版本，不需要逐帧代理或 ONNX 模型 |
| `python lifts.py export` | 生成全套运动学指标、评价、15 个动态 GLB、数据表、方法说明和两份离线回放。报告、总览和长视频由后面步骤补齐 |
| `python lifts.py report` | 从离线回放截取复核帧，打印两份带目录和页内跳转的 HTML 与 PDF |
| `python lifts.py movies` | 渲染 15 组并排画面和速览。已存在且帧数合格的视频会复用。改动算法后请指定新的输出位置，或先移走旧渲染 |
| `python lifts.py verify` | 重新打开 GLB、解码所有合成视频，核对坐标、重复、表格及 PDF 跳转 |
| `python lifts.py site` | 生成网站扩展到工作目录的「站点」，按带宽压缩网页视频，模型与表格采用 gzip 无损传输，不会直接发布 |
| `python lifts.py home` | 从现有回放、速览及表格重建训练总览和 15 个模型的 ZIP |
| `python lifts.py freeze` | 保存各阶段的数值输入和标注，用于跳过原片识别重新计算 |
| `python lifts.py package` | 组装完整交付包，写入 SHA-256 清单，再解包逐文件核对。只含交付目录内的指定文件 |
| `python lifts.py all` | 从数值缓存依次执行上述重算、导出、打印、渲染与验收 |
| `python lifts.py measure` | 完整原片观测流程，需要本地权重和标注。并非替换数字文件后即可自动适配其他录像 |

`BENCH_DATA`、`LIFT_INPUT`、`LIFT_WORK` 分别指定整个数据目录、两路原片共同父目录和工作目录。默认工作目录为 `../数据/运行/深蹲硬拉`。重跑会更新工作目录中的同名生成物。隔离试验从下列子目录复制所需输入，不在代码库中重跑。尤其不要强制跟踪生成数据。

- `notes/` 是这批数据特有的机位角点、杆端和杠片模板、时间窗口、训练者参考资料与人工验证坐标。
- `cache/` 是时序、相机、图像关键点、杠铃和拟合缓存。重算用的最小子集见 `lift/freeze.py`。
- `review/` 保存方案比较及人工读点的结果。可复核性不依赖逐帧代理长期保存。
- `网页视频/` 是离线版同步的双机位片段。打印和页面导出使用它们。完整分析视频的实拍区使用 `交付/资源/` 内的高清片段。
- `站点/` 只含可部署的公开内容。原站部署工程的 [tools/lifts.py](site/tools/lifts.py) 负责与现有卧推入口整合。
- `交付/` 包括独立回放、逐次报告、逐帧表格、模型、视频与验收记录。

## 从原片提取观测

先准备 FFmpeg 和两个 OpenMMLab ONNX 权重文件。权重保存在数据根目录的 `模型权重/`，不写进 Git。下列官方发行包都取其中的 `end2end.onnx`，第二个文件在本地改名为 `body7.onnx`。

- [RTMW 384 × 288](https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-x-l_simcc-cocktail14_270e-384x288_20231122.zip) 的 SHA-256 为 `bd033156e5104c4f5d2edfe0453e02661e30a2f3da453ec93c8764d561b83054`。
- [RTMPose-X 384 × 288](https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmpose-x_simcc-body7_pt-body7_700e-384x288-71d7b7e9_20230629.zip) 的 SHA-256 为 `df0c0fa91e9870b1515dcaff741fd76cc753dcfb12786862f61b243bae81cd52`。

视频代理阶段会临时使用约 10 GB 空间。ONNX Runtime 优先用可用的 Core ML 加速，CPU 也可运行。切换硬件、数值库或编码器版本，原始检测及视频字节可能略有变化。完整复算时先在另一个工作目录放入对应的 `notes`，让 `measure` 生成本批测量和影像，之后再运行 `all`。缓存命中时会复用已有模型检测结果。测试新权重、同步或标定方法时请指定空目录。

## 方案与边界

1. `probe.py`、`prepare.py` 按实际呈现时间戳读取原始采样。音频只给粗对照。部分片段的音轨与对应动作明显不符，因此使用经人工查看的搜索窗口和两路独立杆身、杆端运动曲线求视觉偏移。参考时刻以第二机位为准，第一机位按时间戳取最近的原帧。
2. `stabilize.py`、`motion.py` 追踪静止背景。转动镜头的片段按连续变换校正。场地拼缝、平台角点、立柱、静止及运动杠铃共同限制 `cameras.py` 与 `bundle.py` 的相机几何。按 2.2 米杆长估计尺度。
3. `trackbar.py`、`sleeve.py`、`refinetrack.py`、`landmarks.py`、`farplate.py`、`marks.py` 与 `marksolve.py` 提取多种器械特征。使用 `rigid.py` 联合拟合杆身直线、套筒、轮毂和纹理分界。两端点每帧保持 2.2 米距离。
4. `infer.py` 进行正常和镜像双裁切，`second.py` 提供独立对照。`ik.py` 在时间相连的三维关节上优化双视图投影、估计肢段长、双脚与握点。肩与髋的检测高度会受到正反面衣物偏差影响。`bias.py` 只从同人同动作的其他组学习有界纵向差异。该校正不表示真实解剖中心已经测得。
5. `finalfit.py` 比较同步改变一帧、上肢与下肢链长变化一厘米、另一关键点模型、各机位权重、静态标定和无跨组校正。十种拟合均按同一重复边界评分。`quality.py` 的阈值属于复核规则。须全部越线并通过方向或可见性检查才标红。灰色代表局部判断受限，绿色不等于直接测得肌肉发力。
6. `metrics.py`、`coach.py` 和 `exporter.py` 管理动作识别、建议和可复核数据。`web/lift_model.mjs` 用真实估计的位姿驱动网格，四组双侧区域用形变目标和标准 glTF STEP 动画改变显示。人物体表、颈部、鞋和服装是示意。模型能检查整体动作，不能据此确认单节脊柱、真实受力、足底压力或伤病。
7. `blind.py` 的新抽查读点只用于最后的报告。`method.py` 生成逐组时间、误差、方案比较和方法限制。首次开发时的裁片标记和独立抽查均已保存在数据目录，勿混用为优化目标。


8. `spotchecks.py` 从每组已有标记外的低位附近和最后一次起身各抽一帧。独立检查使用高清合成片中的实拍区域，按对应的原片坐标与三维回投比较。人工标注不送回优化器。`method.py` 汇总下放与这两组额外样本。
9. `library.py` 和 `web/lift_home.html` 生成带筛选的训练总览。`web/lift_download.mjs` 从站点压缩文件还原 GLB 和 CSV，并可在浏览器将 15 个模型合并为一次下载。离线版用预先生成的压缩包。

## 验证本次发布

可在[训练总览](../数据/运行/深蹲硬拉/交付/打开训练复盘.html)选择四类复核提示或任意分数。运行目录下的「交付」保留高清双机位片段，站点目录只包含压缩副本。两种播放器共用同一批模型和判断条件。网站所需的卧推静态资源仍保存在原站工程。下肢扩展文件由原站工程的 [tools/lifts.py](site/tools/lifts.py) 复制、验证并接入导航。

### 从数值复现包重算

在代码目录运行以下命令。新建的临时目录只包含复制的输入和新的结果。保持原工作目录不变。

```sh
source .venv/bin/activate
stored="../数据/运行/深蹲硬拉"
trial="$(mktemp -d)"
python -m zipfile -e "$stored/深蹲硬拉_数值复现.zip" "$trial"
cp -R "$stored/网页视频" "$trial/"
LIFT_WORK="$trial" python lifts.py refit
LIFT_WORK="$trial" python lifts.py export
```

数值包不含原片或压缩回放。只执行 `refit` 时无需复制「网页视频」。如需重制长视频，再把「交付/资源」复制到新目录的对应位置。完整一键重跑使用 `python lifts.py all`，由已有标注和测量开始。

### 从两路原片独立核对

```sh
source .venv/bin/activate
stored="../数据/运行/深蹲硬拉"
trial="$(mktemp -d)"
cp -R "$stored/notes" "$trial/notes"
LIFT_WORK="$trial" python lifts.py measure
LIFT_WORK="$trial" python lifts.py export
python lift/reproduce.py "$trial"
```

最后一步比较两套测量的帧号、时间戳、关节和杠铃轨迹、技术分、红色窗口和文件内容。可选的 `--save` 将对比表写入原工作目录的「交付/方法」。核对后再打包。首轮三角测量及单次识别对照保留最初的均匀时钟，定稿和后续方案按实际帧时间运行。时间戳取整差与视觉同步估计误差分别记录。

### 操作与下载回归

以下集成测试使用本机 Chrome 和私有交付文件，测试截图只写到运行目录下的 `tests`。常规的 `unittest` 只使用合成案例。

```sh
python tests/replay/home.py
python tests/replay/lower.py local offline
```

原站完整静态目录在本地预览后，将 `SITE_URL` 设成该预览的根地址。下列命令核对静态部署版、卧推原有交互、总览跳转以及全部新模型和逐帧表下载。

```sh
python tests/replay/lower.py "$SITE_URL" site
python tests/replay/bench.py "$SITE_URL" bench
python tests/replay/site_home.py "$SITE_URL"
```
