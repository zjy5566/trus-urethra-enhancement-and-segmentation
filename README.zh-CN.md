# 经直肠超声（TRUS）尿道增强与分割

[English](README.md) | 简体中文

[![持续集成](https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation/actions/workflows/ci.yml/badge.svg)](https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation/actions/workflows/ci.yml)
[![源代码采用 MIT 许可证](https://img.shields.io/badge/code%20license-MIT-blue.svg)](LICENSE)

这是一个轻量的三维图像处理流程，用于增强经直肠超声（TRUS）中呈管状的尿道候选结构，在多个平面上检查增强结果，并筛选候选体素进行三维可视化。

本仓库分享**图像处理方法和可视化工具**。流程输出归一化的特征响应图和采用固定阈值生成的候选掩膜。候选掩膜可用于探索性分析，不能作为训练好的模型、尿道参考标注或经过临床验证的分割结果。

<a href="assets/mpr-feature-overlay.png">
  <img src="assets/mpr-feature-overlay.png" alt="交互式 TRUS 轴位、冠状位、矢状位和斜位视图，叠加了多尺度 Hessian 特征响应" width="100%">
</a>

*特征提取后的交互式多平面重建（MPR）查看器。彩色图层在轴位、冠状位、矢状位和斜位视图上显示连续的多尺度 Hessian 响应。点击图片可查看原始分辨率截图。*

## 方法概览

TRUS 中的散斑和周围组织会使尿道难以辨认。本项目通过寻找符合管状结构特征的局部三维曲率来增强尿道候选区域，无需训练神经网络。

```mermaid
flowchart LR
    A["三维 TRUS 体数据"] --> B["按毫米尺度进行高斯平滑"]
    B --> C["三维 Hessian 矩阵及其特征值"]
    C --> D["计算各尺度的管状响应"]
    D --> E["采用几何均值融合各尺度"]
    E --> F["MPR 响应叠加"]
    E --> G["以 0.4 为阈值"]
    G --> H["连通性指标"]
    G --> I["三维候选点云"]
```

物理尺度 `sigma` 会直接影响增强结果。

- 较小的尺度能保留细小结构的响应，同时对散斑更敏感。
- 较大的尺度产生更平滑的响应，有时能提高连续性，同时也会增强更宽的结构。
- 用几何均值融合多个尺度，可保留在所有选定尺度上持续出现的响应。

## 核心算法

增强流程在 `ProstateProject.compute_3d_sato_at_scale()` 中实现。

1. 根据图像的体素间距，将毫米尺度换算为各轴的体素尺度 sigma。
2. 对体数据进行平滑，并用数值导数估算完整的三维 Hessian 矩阵。
3. 按绝对值大小对 Hessian 特征值排序，再按保留的 Sato 派生公式计算管状响应。
4. 将各单尺度响应体逐体素相乘并求几何均值。
5. 将最终响应归一化至 `[0, 1]`。

以下是处理类的最小用法。

```python
from ProstateProject import ProstateProject

project = ProstateProject("path/to/authorized_volume.gipl")
response = project.compute_3d_sato_at_scale(
    project.image,
    sigma_mm=0.5,
    alpha=0.25,
    multi_scale=[0.5, 1.0],
)
candidate_mask = response > 0.4
```

### 影响输出的参数

| 参数 | 作用 | 当前示例 |
| --- | --- | --- |
| `sigma_mm` | 平滑和特征提取的物理尺度 | `0.5 mm` |
| `alpha` | 调节 Hessian 特征值之比的选择性 | MPR 查看器中为 `0.25` |
| `multi_scale` | 要求响应持续存在的尺度 | `[0.5, 1.0] mm` |
| `threshold` | 对连续响应设置阈值来筛选候选体素 | `0.4` |

本实现采用自定义的正特征值分支，并以 `sigma^2` 进行尺度归一化，因此将其称为**受 Sato 方法启发的 Hessian 响应**更准确。各标准库中 Sato 滤波器的具体实现可能有所不同。

## 快速开始

持续集成（CI）覆盖 Python 3.10–3.12。`requirements.txt` 记录运行依赖的兼容版本范围，实际安装的具体版本可在该范围内变化。

```bash
git clone https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation.git
cd trus-urethra-enhancement-and-segmentation

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

在 Windows 上，使用以下命令激活环境。

```powershell
.venv\Scripts\Activate.ps1
```

### 准备获准使用的体数据

未传入位置参数时，程序从以下位置查找输入。

```text
trus-urethra-enhancement-and-segmentation/
├── case001_trus/
│   └── case001_trus.gipl
├── main.py
└── ...
```

也可将有权使用且 SimpleITK 能读取的 GIPL 或 NIfTI 体数据路径作为位置参数传入，无需修改源代码中的路径。

```bash
python main.py /absolute/or/relative/path/to/volume.gipl
```

从其他工作目录启动脚本时，程序仍会从同一个默认位置查找文件。如果体数据缺失，程序会提示默认路径、手动指定输入的方法和合成示例选项。

原始 TRUS 体数据未随仓库分发。请仅使用获准处理的数据。

### 运行程序

```bash
python main.py
```

程序首先打开二维查看器。关闭窗口后，脚本会遍历内置的参数组合，打印感兴趣区域（ROI）的测量值，并打开三维候选视图。流程通过交互界面展示结果，掩膜、图像、表格和模型均需另行保存。

### 在没有医学数据的情况下运行

仓库提供一个可重复生成的合成测试体模，在合成纹理中包含一根暗色弯曲管道。体模使用实际的平滑、Hessian 矩阵估算、特征值计算、多尺度融合、归一化和连通性代码，无需下载或重建任何患者图像。

```bash
python main.py --demo
```

在 CI、远程设备等无图形界面的环境中，可以运行以下基本测试。

```bash
python main.py --demo --no-gui
```

此体模仅用于测试软件。临床分割准确性和解剖结构建模均需另行验证。

## 使用应用

### 1. 浏览二维 MPR 查看器

运行 `main.py` 后，程序首先打开四视图 MPR 界面。下图截取于移动 **Slope**（斜率）滑块之后。启动时斜位面板为空，点击任一正交视图或移动滑块即可显示相应的斜位切面。

<a href="assets/mpr-viewer-navigation.png">
  <img src="assets/mpr-viewer-navigation.png" alt="交互式 MPR 查看器内的 TRUS 轴位、冠状位、矢状位、斜位视图，以及 Slope 滑块和 Extract Feature 按钮" width="100%">
</a>

- **鼠标滚轮**可在鼠标指针所在的轴位、冠状位或矢状位面板中切换切片。
- **点击正交视图**可选择新的三维中心。三个正交切片和斜位重切片随之更新。
- **Slope 滑块**可在 `-1.5` 至 `1.5` 的范围内调整斜位重切片平面的方向。矢状位视图中的红线仅标示当前切面方向。
- **斜位面板**显示重采样后的平面，且只用于查看。

通过这些控件，可以移动至预期的尿道区域，并从标准解剖轴之外的角度观察该区域。

### 2. 提取并叠加管状特征

点击 **Extract Feature**（提取特征），按 `alpha = 0.25` 和 `[0.5, 1.0] mm` 计算多尺度响应。下图展示启用特征叠加后的一种界面状态，所用斜率与上图不同。

<a href="assets/mpr-feature-overlay.png">
  <img src="assets/mpr-feature-overlay.png" alt="特征提取后的 MPR 查看器，所有四幅 TRUS 视图均叠加彩色响应" width="100%">
</a>

四个视图均以半透明彩色图层显示连续响应。响应越强，颜色越接近色图的暖色端。点击正交视图可重新定位切片和叠加图层的中心。移动 **Slope** 滑块会重新计算斜位平面和对应的叠加图层。

### 3. 检查阈值筛选后的三维候选点

关闭 MPR 窗口后，`main.py` 会遍历内置参数组合并测量 ROI，然后打开三维视图。三维视图显示归一化多尺度响应大于 `0.4` 的点。为提升交互性能，程序将结果重采样至各向同性体素间距，并在必要时随机下采样。

三维窗口使用自动计算的 `MultiScale_0.5_1` 结果，当前脚本对此使用 `alpha = 1.0`。三维 ROI 使用固定坐标，独立于二维界面选定的中心和斜率。

| 阈值筛选后的全部候选点 | 固定 ROI 内的候选点 |
| :---: | :---: |
| [![带有红色 ROI 框的完整三维候选点云](assets/3d-candidates-full-volume.png)](assets/3d-candidates-full-volume.png) | [![红色 ROI 框内的三维候选点](assets/3d-candidates-isolated-roi.png)](assets/3d-candidates-isolated-roi.png) |
| **Isolate Urethra**（仅显示尿道区域）可将显示限制在红框内。 | **Show All Tissue**（显示所有组织）可恢复完整的候选点视图。 |

红框为原示例保留的特定病例区域，坐标为 `X = 42–50 mm`、`Y = 40–50 mm`、`Z = 20–50 mm`。按钮只按给定 ROI 筛选点云。尿道的自动定位和解剖分割仍需额外的方法及验证。

## 代码结构

| 路径 | 用途 |
| --- | --- |
| `ProstateProject.py` | 体数据载入、斜位重切片、梯度基线和 Hessian 增强 |
| `UrethraVisualizer.py` | 四视图 MPR 界面和特征响应叠加 |
| `utils.py` | ROI 测量、连通性分析、归一化和三维可视化 |
| `main.py` | 示例流程、参数遍历、终端输出和三维查看器入口 |
| `tests/` | 无需医学数据的指标、稳健性和合成数据处理测试 |
| `.github/workflows/ci.yml` | 在 Python 3.10、3.11 和 3.12 上运行测试 |
| [`CONTRIBUTING.md` 中文版](CONTRIBUTING.zh-CN.md) | 开发和提交拉取请求的说明 |
| `CITATION.cff` | 仓库引用元数据 |
| [`instructions.txt` 中文版](instructions.zh-CN.md) | 原提交项目保留的使用说明 |
| `assets/` | MPR 和三维软件截图、归档的参数比较拼图 |
| `SOURCE_CHECKSUMS.sha256` | 当前可运行源文件的完整性记录 |
| `ORIGINAL_SOURCE_CHECKSUMS.sha256` | 提交时五个未修改源文件的散列值 |

## 适用范围和局限

- 示例只使用一个体数据，初始坐标和 ROI 均为预设。
- 候选掩膜按 `response > 0.4` 生成，解剖位置需要另行确认。
- 本项目缺少体素级参考分割和准确性评估。
- ROI 转换及斜位切面的构建均未使用 SimpleITK 的原点和方向矩阵。
- 三维视图使用随机下采样的点云显示。
- Hessian 特征分解可能占用较多 CPU 和内存。交互视图需要图形桌面环境，合成示例的 `--no-gui` 模式可在无界面的环境运行。
- 定量分析使用从原示例保留的特定病例 ROI，应为新输入另行确定 ROI。
- 当前 ROI 指标计算会将目标像素从局部背景样本中排除。背景噪声（BN）的配对比较采用双侧检验。只有平均变化达到统计显著且噪声降低时，才报告改善。

<details>
<summary>原始源文件与复现说明</summary>

项目始于 `ORIGINAL_SOURCE_CHECKSUMS.sha256` 所记录的提交版源代码。此后的维护增加了可移植的命令行接口、可重复的合成示例、测试和输入验证，改进了空点云处理，并修正了 ROI 统计和统计结果的判读。核心的平滑、Hessian 矩阵构建、特征值响应、尺度归一化和几何均值融合公式保持原样。

保留的源文件中有几处与历史说明不一致的设置。

- MPR 按钮使用 `alpha = 0.25`，`instructions.txt` 中记录的值是 `1.0`。
- `main.py` 的自动多尺度配置使用 `alpha = 1.0`，而参数遍历对应的图示将多尺度示例标为 `0.25`。
- 随附的方法说明采用 Hessian 负特征值约定，保留的实现则选择正特征值分支。

因此，`assets/` 中归档的参数比较拼图适合作为方法的可视化演示。若要复现图中的每个数值，需确认生成时采用的具体版本和参数。

运行以下命令可核对当前可运行文件的完整性。

```bash
shasum -a 256 -c SOURCE_CHECKSUMS.sha256
```

`ORIGINAL_SOURCE_CHECKSUMS.sha256` 固定记录提交时五个源文件的散列值。`SOURCE_CHECKSUMS.sha256` 记录当前维护的源文件和测试文件的散列值，修改过的文件会与原始记录不同。

</details>

## 数据与许可证

本仓库不包含原始体数据、完整课程作业报告、评估材料和提交归档。演示使用的体数据已同 UCL MPHY0030 公开课程仓库提交 `4f4c452` 的 [`cw/data/case001_trus.zip`](https://github.com/YipengHu/MPHY0030/blob/4f4c4521cf84250c5e503f7d45f8cd1ac663b08a/cw/data/case001_trus.zip) 内的 `case001_trus.gipl` 进行了逐字节核对。解压得到的 GIPL 文件的 SHA-256 为 `3974bcebc1f076b9c07b49ce9ecbeda3bd0e09fb4d6417603aeb83a92b7594df`。

上游仓库目前未声明许可证。公开可访问并不授予再分发体数据的许可，因此仓库未纳入原始 GIPL 文件。软件截图和归档拼图仅用于项目文档，不能当作可复用的医学数据集。

独立编写的 Python 源文件采用 [MIT 许可证](LICENSE)（[中文译文](LICENSE.zh-CN.md)）。许可仅涵盖源代码，原始 GIPL 体数据、`assets/` 中的医学图像像素或截图、课程材料以及第三方依赖均不在其范围内。来源与排除项见[项目声明](NOTICE.zh-CN.md)。

本仓库发布这些图片是为了记录项目。图中医学图像像素的再使用须遵循上游来源的适用条款。

## 测试与贡献

安装开发依赖后，可运行无需医学数据的测试。

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

欢迎报告错误和提交聚焦于具体问题的拉取请求，详见[贡献指南](CONTRIBUTING.zh-CN.md)、[行为准则](CODE_OF_CONDUCT.zh-CN.md)和[安全政策](SECURITY.zh-CN.md)。本项目是研究原型，仅供科研用途，不可用于临床诊断、治疗规划或患者照护。

## 背景文献

- Sato Y 等。用于医学图像中曲线状结构分割与可视化的三维多尺度线滤波器（原题为 [Three-dimensional multi-scale line filter for segmentation and visualization of curvilinear structures in medical images](https://doi.org/10.1016/S1361-8415(98)80009-1)）。1998 年。
- Frangi AF 等。多尺度血管增强滤波（原题为 [Multiscale vessel enhancement filtering](https://doi.org/10.1007/BFb0056195)）。1998 年。
