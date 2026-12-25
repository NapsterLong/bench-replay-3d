# 双机位卧推重建

此仓库保存双机位视频处理、杠铃跟踪、人体逆运动学、GLB 导出、实验评估、浏览器回放和站点构建代码。它和私有数据目录并列，运行时无需把个人文件复制进仓库。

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
