# 来源与排除项

[English](NOTICE.md) | 简体中文

原始 Python 源文件和 `instructions.txt` 来自用户指定的已提交项目文件夹。本仓库排除了课程题目、完整报告、原始医学体数据、提交归档、缓存以及 AppleDouble 文件。

维护版仓库增加了可移植的命令行输入、可重复生成的合成示例、无需医学数据的测试和输入验证，改进了空点云处理，并修正了 ROI 背景样本选取与统计解释。核心的平滑、Hessian 矩阵、特征值响应、尺度归一化和多尺度融合公式沿用原始实现。原始源文件和当前源文件的散列值分别记录在 `ORIGINAL_SOURCE_CHECKSUMS.sha256` 和 `SOURCE_CHECKSUMS.sha256`。

`assets/coursework-report-results.png` 是作者课程作业报告中的图 1。为确保显示效果，发布时将透明背景合成在白色背景上。科学内容、标签、数值和医学图像像素保持原样。该图没有可见的姓名、学号、患者标识符或病例标识符。

以下截图来自作者的软件，均在处理同一个演示体数据时获取。

- `assets/mpr-viewer-navigation.png`
- `assets/mpr-feature-overlay.png`
- `assets/3d-candidates-full-volume.png`
- `assets/3d-candidates-isolated-roi.png`

两张 MPR 截图均为适应 README 显示而等比例缩放。截图中没有可见的姓名、学号、患者标识符或病例标识符。

这些图片用于记录软件及其在单个体数据上的输出。它们不能用作可复用的医学数据集。图中像素的权利与代码的 MIT 许可证相互独立。演示体数据已与 UCL MPHY0030 公开课程仓库提交 `4f4c4521cf84250c5e503f7d45f8cd1ac663b08a` 下 `cw/data/case001_trus.zip` 中的 `case001_trus.gipl` 逐字节核对。

- [UCL MPHY0030 课程仓库中的归档文件](https://github.com/YipengHu/MPHY0030/blob/4f4c4521cf84250c5e503f7d45f8cd1ac663b08a/cw/data/case001_trus.zip)
- 解压所得 GIPL 文件的 SHA-256 为 `3974bcebc1f076b9c07b49ce9ecbeda3bd0e09fb4d6417603aeb83a92b7594df`。

上游仓库目前未声明许可证。原始体数据公开可访问并不授予再分发许可，因此本仓库未纳入该体数据。再次使用医学图像像素和衍生截图，须遵守上游来源的适用条款。

## 作者声明

仓库所有者独立完成了保留的学生原创 Python 源代码，且是其唯一作者。原始披露中对 Google Gemini 2.0 Flash 的说明记录了所用辅助工具。此披露与上述作者声明并行适用。

本声明仅适用于保留的学生原创 Python 代码。课程材料、医学数据、第三方软件及其他外部所有的材料均不在该声明范围内，其公开分发须遵循各自适用的授权。

源文件保留了有关 Google Gemini 2.0 Flash 辅助使用的原始披露。

NumPy、SciPy、Matplotlib 和 SimpleITK 均为外部依赖，仓库未内置这些依赖的源文件。它们各自受相关许可证约束。

## 许可证适用范围

[`LICENSE`](LICENSE) 中的 MIT 许可证仅适用于以下独立编写的 Python 源文件。另见 [MIT 许可证参考译文](LICENSE.zh-CN.md)。

- `ProstateProject.py`
- `UrethraVisualizer.py`
- `main.py`
- `utils.py`
- `tests/test_processing.py`

原始 GIPL 体数据、医学图像像素、`assets/` 中的截图或报告拼图、课程或评估材料、第三方依赖以及任何其他外部所有的材料，均不在此许可证的适用范围内。`assets/` 中的图片仅作为项目文档提供。其再次使用和再分发须遵守数据来源的适用条款。
