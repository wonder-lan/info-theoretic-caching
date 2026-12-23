# info-theoretic-caching
Exploring optimal information retention and adaptive delta compression under limited cache budgets, based on the Courtade–Kumar theorem. A statistical modeling course project.

## 有限缓存下的信息保留与自适应增量压缩

本地仓库保留原始选题稿和三份课程目录。直接提交同目录下的 统计模型课程设计.zip 即可，包内只有三个一级目录。

- **01_描述文档** 包含项目报告、8 页课堂汇报及 5 分钟讲稿和 3 分钟答辩备选问题。PPTX 有演讲者备注，投影字体变化时可以使用同名 PDF。
- **02_设计** 包含综合设计，以及策略选择、编解码两张流程图。Markdown 用相对路径引用同目录的 PNG。
- **03_实现项目** 包含 Python 标准库源码、测试、实验数据和浏览器离线演示。运行方法见该目录下的 README.md。

先双击 03_实现项目/results/demo.html，再打开汇报文件。讲到第 7 页时切换到浏览器。现场可在 03_实现项目 目录执行 python3 verify.py，检查 40 万条更新的无损解码。

原稿中的历史码长仅作选题记录。提交材料采用本项目固定种子复现实验，合成记录按批选择规则。压缩包是本次版本的快照，后续修改文件后应重新打包。
