# 一比特缓存实验室

使用 Python 3.10 或更高版本，仅依赖标准库。所有数据本地生成，无需安装依赖或连接网络。下面的命令在本目录运行，Windows 可将 python3 换成 py。

## 课堂演示

双击 [results/demo.html](results/demo.html) 即可离线放映。这个 HTML 已内嵌插图和数据，可单独复制到其他电脑。用横屏浏览器打开，按 F 切换全屏、方向键翻页、数字键 1–8 选页、M 打开目录。演讲者备注见 01_描述文档 中的讲稿。

| 页码 | 课堂操作 |
|---|---|
| 2 | 改变旧状态的三个开关，看哪种摘要会变化。 |
| 3 | 把翻转率从 10% 调到 50%，再重置，比较互信息。滑块有焦点时用上下键或左右键调值，按 PageDown 翻页。 |
| 4 | 点击新首位，观察翻转标记和接收端的还原值。 |
| 5–6 | 对照联合频数与实际传输量。第 6 页右上角的“数据表”列出完整对照。 |
| 7 | 切到“稀少异常”，点击“只留第一位”，再点“恢复训练选择”和“全部取反”。右侧可查全部 256 种真值表。左侧保留原始训练选择的实测值。 |
| 8 | 对比 8,192 条和 64 条的总成本。该页固定使用默认均匀模型的小批次实验。 |

网页直接查询随附的实测结果，滑块按二元熵公式现场计算。重新训练或执行实际压缩时，请运行以下命令。第一条验证保存的四组数据，第二条在单独目录生成一次小批次实验。

```bash
python3 verify.py
python3 main.py --scene shared --count 8192 --out live
```

## 完整复现

```bash
python3 -m unittest -v
python3 main.py
python3 sensitivity.py
python3 verify.py
```

main.py 默认重新生成 results 下的主实验。每场景训练 50,000 对、测试 100,000 对，训练种子从 119 起，按场景顺序每次加 10，测试种子再加 1。可设置 --scene uniform、unequal、sparse、shared 或 all。--p 为统一翻转率，unequal 始终使用 20%、10%、2%。--train、--count、--seed、--out 控制样本量、种子及输出目录。自定义试验建议单独指定 --out，随后运行 python3 verify.py 目录名。sensitivity.py 独立使用默认设置。

## 文件与接口

- model.py 的 joint 返回理论分布，histogram 统计样本对，evaluate 返回新状态熵、256 个互信息值与全部最优掩码。取反通过 255−m 实现。
- codec.py 的 cache(old, mask) 将每个旧状态压成一位，按高位优先打包。encode(cache, new, freqs) 接收 16 个正整数频数，按 S 再按 Y 排序。decode(cache, frame) 只需要本地缓存和帧。old 和 new 是每字节一条、值域 0 至 7 的 bytes。
- main.py 的 run 返回单场景结果。训练后锁定规则，测试中所有策略使用同一批记录。自适应策略命中已有规则时复用对应行，避免重复计数。
- results/data.json 保存参数、8×8 训练计数和结果。ranking.csv 保存所有掩码。summary.csv 的 bits 是有效载荷，frame_bytes 包含 77 字节帧头和补位，total_bytes 另计缓存方预通知的 1 字节。gain 为相对无缓存同协议的节省比例。bin 和 cache 分别保存所选规则的数据帧与打包摘要。
- results/batch.csv 比较传输总成本与裸三位打包。stability.csv 用 30 个训练种子比较选中理论最优集合的次数。demo.html.in 是离线页模板，cover.png 为封面。生成网页时会从 results/batch.csv 读取第 8 页的基准。

## 边界

每批记录按固定顺序同步。初始化旧状态、丢包重传和训练开销未计入本轮传输。按批自适应要求旧状态仍完整时就选好规则。缓存预算只约束历史位。示例文件用于本地实验，原型不处理来源未知的数据。小批次可能比原始打包更长。复现实验请使用同一 Python 版本。
