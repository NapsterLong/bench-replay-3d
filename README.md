# 双机位卧推重建

此仓库保存双机位视频处理、杠铃跟踪、人体逆运动学、GLB 导出、实验评估、浏览器回放和站点构建代码。它和私有数据目录并列，运行时无需把个人文件复制进仓库。

## 肌群复盘扩展

已生成的文件在仓库外的 [数据/运行/肌群分析](../数据/运行/肌群分析)。直接用电脑浏览器打开「卧推肌群分析.html」。选择组别和次数后默认定位最低点，按「复核帧」定位首要观察项，点「看对照」同步查看两个机位。肌群页可以单独查看一个区域、切换横向受力假设或拖动时间曲线。录制包含真实姓名和画面，请仅在原授权范围内使用。

本扩展从历史留档读取模型、数值观测和已同步的双机位视频。它不改动历史回放，不会部署网站。默认输出到 `数据/运行/肌群分析`。设定 `BENCH_WORK` 可以更换运行目录。旧版的 `all` 和原来的逐字节比对仍按原方式工作。

```sh
# 先按下方快速复现章节安装 Python 基础依赖和 web 内的 npm 依赖
python bench.py muscles

# 以下两项为可选输出，需要本机已安装 Google Chrome 和 FFmpeg
python -m pip install -r requirements-media.txt
python bench.py muscle-report
python bench.py muscle-video
```

| 命令 | 生成的文件 |
| --- | --- |
| `muscles` | 10 份可移植的动态肌群 GLB、逐帧表、68 次评分与建议、分析索引、含两路视频的离线交互网页 |
| `muscle-report` | 逐次复盘 PDF 和打印版 HTML。包括两名参与者的总览、复测计划、68 次模型与实拍配对和方法页 |
| `muscle-video` | 10 组带肌群标记及原片的 H.264 视频，另有每组各选一次的速览。需要 WebGL 2 |

### 数据流与判断依据

1. `src/muscle_build.py` 读取 `成果/cache` 与 `成果/交付`，临时目录内复算四个扰动版本，与 `sensitivity` 留档交叉检查。需要保留原有缓存及 `标注` 目录。不会从原片重新识别或要求上传。
2. `src/muscle_metrics.py` 从每帧肩、肘、握点与杠心坐标计算动态指标。双手均分竖直载荷时，每千克总质量的每手力为 (0, -4.903325, 0) N。在握点处应用该力，计算关节到握点的位移与力的叉积。肩绕身体纵轴、肩绕左右轴、肘绕屈伸轴三个分量取绝对值。肘轴用肩、肘、握点平面法线近似。内外各 15% 的示例在左右手分别加方向相反的水平分量。
3. 这些外力矩分量只用来解释运动对应关系和亮度。颜色和评分基于同一套运动学指标。没有估计真实负荷、左右分担、器械与肢段惯性、共同收缩或肌肉张力。肌电与单块肌肉出力无法从这些视频唯一确定。曲线不用于跨肌肉比较。出杠、回架、全遮挡帧不显示力矩。逐帧表内这一类缺失读数留空。
4. 评分规则在 `RULES`。肩肘配合 25、底部支撑 20、落点重复 20、杠身水平 15、横向控制 10、行程一致 10。肩肘变化和落点在对应边界前后各两帧取中位数。以同组各次中位数作个人参照，包含当次记录。行程从起始高点算至最低点。每项从满分线到零分线线性递减，按有效权重折算百分制。速度不计分。存在保护待核的周期只给可观察项参考分，不进入组均分。没有可用指标时停止输出。
5. 每组相机同步偏移正负一帧、臂长增减 1 cm，和原模型一起计算五种分数。复核标色需要五种结果共同达到条件。前臂与伸肘须对应同一侧，落点需同方向，横移和倾角需同方向持续 5 帧。临界与遮挡数据保守处理。这里的分数波动不是统计置信区间。阈值属于本工具的复核规则，缺少教练标签或肌电真值来验证精度，不应当作医疗、受伤风险或训练能力评级。
6. `src/muscle_review.py` 按实际表现和跨组重复情况生成建议。出现问题时优先核对画面、摆位和训练目的。长期体态和功能性问题需要跨日、负荷可控的复测或线下评估。
7. `web/muscle_model.mjs` 在原 GLB 的躯干和上臂节点附加六个区域，以网格变形目标示意肌肉形状，使用标准 STEP 通道切换红、绿、灰。保留原始几何和动画。三维表面不是人体扫描结果。浏览器的力矩亮度和器械淡化只影响回放。独立 GLB 播放器需支持节点动画和变形目标。
8. `web/muscle_verify.mjs` 重新加载每个成品，逐帧核对 6 个区域的颜色、形变与原动画。模型还要通过 glTF Validator。运行 `python -m unittest discover -s tests -v` 可检查合成轨迹、力矩、扰动、遮挡和数据目录隔离。

方法页列出研究资料和每项阈值。关于原理可参阅 [NSCA 卧推教学](https://www.nsca.com/contentassets/24f7e187e9aa4a588439c9612231c7fd/tsac-module-3.0--3.3.pdf#page=19)、[横向受力与握距](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862765/)、[肩部负荷建模](https://pmc.ncbi.nlm.nih.gov/articles/PMC11224528/) 和 [CEDE 的肌力测量共识](https://pubmed.ncbi.nlm.nih.gov/39069427/)。

## 目录

```text
动作建模/
├── 代码/                  当前仓库
│   ├── bench.py           本地运行入口
│   ├── src/               重建、评估、渲染与数据导出
│   ├── web/               三维网格、GLB、播放器、网页模板及依赖锁
│   ├── site/              站点和含视频单文件版的构建逻辑
│   └── tests/             路径与数据隔离测试
└── 数据/                  仓库外，整份保留在本地
    ├── 原始视频/          视角1、视角2
    ├── 标注/              姓名、机位、关节和器械参考点、区间与报告内容
    ├── 观测/              数值重建起点，包含关键点、时序和相机估计
    ├── 网页视频/          对齐后的双机位视频，提供给本地网站
    ├── 成果/              本次原始交付、缓存及历史压缩包
    └── 运行/              重跑时创建，留档与输入不在此处
```

## 快速复现

在代码目录运行。验证环境为 macOS、Python 3.11、Node.js 26。首次安装依赖时需要可用的包源。

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
(cd web && npm ci --ignore-scripts)
python bench.py check
python bench.py all
```

`check` 核对当前项目的两路输入和配置。`all` 从已有数值观测重新求解，导出动画，运行比较试验并校验产物，再匹配保留的媒体、生成网站与单文件版。此命令只在本地写文件，不上传或部署。观测提取和视频编码不在这条快速流程内。

| 命令 | 作用 |
| --- | --- |
| `python bench.py rebuild` | 从观测重建模型和坐标表，生成回放与报告模板输出 |
| `python bench.py export` | 复用运行目录内已有的数值结果，重新导出模型和播放器 |
| `python bench.py evaluate` | 运行参数比较、投影误差统计和定稿抽查 |
| `python bench.py verify` | 与留档逐字节比对 10 个 GLB、15 份 CSV 和 3 个网页 |
| `python bench.py media` | 补全已保存的对照视频、三视图和说明，检查文件及链接 |
| `python bench.py site` | 生成 `运行/网页/站点/` 与 `运行/卧推三维回放_含双机位.html` |
| `python bench.py step probe` | 用 ffprobe 重新检查原片，写入运行目录下的缓存 |

单独执行时遵循 rebuild → evaluate → verify → media → site 的顺序。修改算法后，逐字节检查可能提示差异，保留差异用于复核，避免覆盖原成果。运行结果带有本地姓名和视频，分享前注意隐私。

## 自定义路径

默认读取仓库旁边的 `数据`。可用 `BENCH_DATA` 指向另一个完整数据目录，用 `BENCH_INPUT` 单独指定两个视角的上级目录，或用 `BENCH_WORK` 更换重跑位置。所有处理子进程共享同一运行目录，推荐始终通过 `bench.py` 调用。示例为隔离试验。

```sh
BENCH_WORK="$HOME/Movies/bench-test" WORKERS=2 python bench.py all
```

只复制代码仓库不会得到本批的原片、标注、观测或姓名。`标注/lib.json` 中的姓名顺序对应代码内两个参与者代号。场景、遮挡、样本窗口等参数与本批录制方式相关，不能把这批标注直接用于另一组拍摄。

## 处理阶段

1. `probe.py`、`prepare.py`、`init.py`、`sync.py` 读取媒体及显示时间戳，生成代理帧和音轨对齐初值。
2. `scene.py`、`camera_obs.py`、`calib.py`、`movecam.py` 处理机位几何与镜头移动。`runpose.py` 运行身体关键点识别。
3. `track.py`、`retrack.py`、`better.py`、`feature.py`、`axisline.py`、`contour.py` 提取器械线索。`bar3.py` 和 `discfit.py` 用多视角约束拟合三维杠铃。
4. `skeleton.py`、`fitbody.py` 和 `finalpose.py` 做关节拟合。`consistency.py` 做扰动测试，`grade.py` 和 `spotcheck.py` 评估投影偏差。最终坐标缓存前缀为 `release`。
5. `publish.py` 输出坐标和时序。`web/model.mjs` 生成节点动画，`web/validate.mjs` 用 glTF Validator 检查文件。`site/` 构建本地静态副本，不会访问托管仓库。

从视频重新提取需要 FFmpeg、FFprobe、额外的 onnxruntime、`数据/模型权重/end2end.onnx` 以及代理帧空间。原模型使用 OpenMMLab 的 RTMW 384 × 288 ONNX。权重和视频均未放入本仓库。原片处理是半自动流程，采样、标注和遮挡需单独复核。可选的三视图离屏渲染使用 macOS Metal 和系统字体。

## 仓库检查

```sh
python -m unittest discover -s tests -v
git status --short
```

测试使用合成文件名，不读取真实原片。提交前检查暂存清单。不要在本仓库内解压历史交付包，也不要把为托管生成的 dist 目录当作新的代码仓库。
