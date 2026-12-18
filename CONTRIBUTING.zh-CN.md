# 贡献指南

[English](CONTRIBUTING.md) | 简体中文

欢迎报告错误、修正文档以及提交针对具体问题的改进。

## 报告缺陷

填写 GitHub 的 `Bug report` 表单时，请提供运行环境（操作系统、Python 版本和相关依赖版本）、复现步骤、预期行为与实际行为。请尽量使用不含数据的最小示例，或使用程序自带的合成演示。附上报错堆栈前，请检查其中是否包含敏感路径或数据。请勿上传医学体数据、患者信息或受限的课程材料。

## 开发环境

请使用 Python 3.10–3.12，并创建独立环境。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest
python main.py --demo --no-gui
```

在 Windows 上，使用 `.venv\Scripts\Activate.ps1` 激活环境。

## 拉取请求

- 让每项改动聚焦于具体问题，并说明算法或参数的变化。
- 如果改动涉及图像处理，请添加或更新无需医学数据的测试。
- 请勿提交医学体数据、患者标识符、课程评估材料，以及再分发条款尚未明确的模型或数据文件。
- 请保留归档的原始源文件校验记录。
- 请确认 `python -m pytest` 和 `python main.py --demo --no-gui` 均能成功执行。

提交代码即表示你同意在本仓库的 [MIT 许可证](LICENSE)下分发你的贡献。医学数据和文档图片的权利状态以[项目声明](NOTICE.zh-CN.md)为准。
