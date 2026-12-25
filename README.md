# AlgePrism · 一次刷选，何时可以验证？
**When Can a Brush Be Verified?**  
Observability of Cross-View Projections in Coordinated Visualizations

课程作品展 · 草方块组　|　成员 **范玉玺、周昱醒**　|　指导教师 **周杰辉**

[中文 A3 海报](poster/AlgePrism_A3_CN.pdf) · [English A3 poster](poster/AlgePrism_A3_EN.pdf) · [LaTeX](poster/)

[English](#english) · [理论与证明](theory/THEOREM_BRUSH_GRANULARITY.md) · [实验协议](stage9_browser_demo/PROTOCOL.md) · [逐条结果](stage9_browser_demo/summary_case1.csv) · [源码](stage9_browser_demo/src/)

## 两张图一模一样，为什么只有一张正确？

向右拖动选框，选中区间 `[0, 1.5)`。两个看板都显示蓝色 5 条、橙色 3 条。世界 A 的结果正确，世界 B 的真实分布却是蓝色 3 条、橙色 5 条。两边选中的总数都是 8。**仅凭原图，观察者能发现错误吗？**

| ① 世界 A · 原图 | ② 世界 B · 原图 |
|:---:|:---:|
| ![A 原图，蓝 5 橙 3](stage9_browser_demo/arm0_worldA.png) | ![B 原图，同样显示蓝 5 橙 3](stage9_browser_demo/arm0_worldB.png) |
| 目标正确，公开证据不足 · UNKNOWN | 目标错误，公开证据不足 · UNKNOWN |
| **③ 世界 B · 重复显示边际** | **④ 世界 B · 显示独立的细分箱联合计数** |
| ![B 增加重复总数，仍不能判定](stage9_browser_demo/arm1_worldB.png) | ![B 增加位置与类别计数，能推算真实分布](stage9_browser_demo/arm2_worldB.png) |
| 总数仍然相符 · UNKNOWN | 选中前三行，蓝色 1+1+1，橙色 1+1+3 · FAIL |

前两张原始截图逐字节相同。后两张各新增八个可见数值，刷选动作与公开观察权限保持不变。第四张图允许读者自己加总，发现条形图显示的类别数量有误。对世界 A 做同样的核验，投影结论为 PASS。

## 从设计到验证

**分箱对齐判据。** 在单关系、精确计数、至少两类、坐标与类别可自由组合的条件下，假设唯一可信的关联证据是同一快照下完整的“分箱 × 类别”联合计数，可附带边际。对所有合法数据都能确定选后类别分布的充要条件是，同一桶内任意两个合法位置对每种允许的刷选都同进同出。

$$
B(x)=B(x') \implies \forall s\in\mathcal S,\quad [x\in s]=[x'\in s].
$$

这里 $B$ 表示分箱，$\mathcal S$ 表示允许的选区集合。整桶选中时可以直接相加。若某次刷选能把同桶两点分开，交换这两点的类别就可能保持所有原始读数而改变正确结果。判据讨论所有合法数据的保证，个别切桶实例仍有可能被反驳。[完整证明与例外](theory/THEOREM_BRUSH_GRANULARITY.md)

| 阶段 | 处理的问题 | 产出 |
|---|---|---|
| Pass 1 · 诊断 | 相同的观察能否对应相反的投影结论？ | 设计前提、观察盲区与双世界见证 |
| Pass 2 · 补证 | 保留原任务和权限时，哪些额外读数能消除歧义？ | 候选设计、登记费用和可达性 |
| Pass 3 · 裁决 | 读数是否完整、独立且与当前选区对齐？ | 分性质的 PASS、FAIL、UNKNOWN 和证书，结构不适用记 N/A |

平台中立的交互表示描述任务，运行期契约记录权限、快照、边界与采集完整性。跨阶段跟踪的是投影正确性 `Q_proj`。一致性 `Q_cons` 单独判断。

## 结果与范围

| 实验 | 结果 | 如何解读 |
|---|---|---|
| Stage 8 · 离线有限域 | 78 个配置、188,520 次显示检验。误报 0/54,905，假通过 0/133,615 | 仅限登记的两类计数任务与变异集合，1D 最多 4 行、2D 最多 3 行 |
| Stage 9 · Chromium 真实拖刷 | 36/36 条主轨迹符合预期，另有一次关故障校准，得到 (3, 5) | 12 个实验单元各重复 3 次。自定义 Vega-Lite 图、合成数据和受控故障 |
| Stage 9 · 分性质 | 一致性全部 PASS。投影为 21 PASS、12 UNKNOWN、3 FAIL | 切穿分箱时只有充分联合读数使 A、B 分叉。成员身份缺证，总判 33 UNKNOWN、3 FAIL |

[未补证配置的 UNKNOWN 拆分](theory/unknown_decomposition.csv)涵盖 36,612 次检验，其中 14,548 次未能判定。[物化执行清点](theory/materialization_audit.csv)区分了 11 份规格的静态预测和实际执行。该展示包不含完整枚举数据。登记费用未测量人的时间或认知成本。实验没有发现或宣称上游产品新缺陷。

## English

**Course showcase** · Team 草方块组 · Authors 范玉玺 and 周昱醒 · Advisor 周杰辉

Can a viewer independently verify a linked chart after brushing? In the first two screenshots, both charts show five blue and three orange records. Only world A is correct. Repeating totals adds no distinguishing information. In panel four, summing the first three rows of the independent joint table gives three blue and five orange records, exposing the error in world B.

**Design rule.** For a single relation with exact counts, freely paired coordinates and at least two categories, assume one complete independent bin-by-category table and optional marginals from the same snapshot. All permitted brushes determine the selected distribution for every legal dataset **if and only if** every brush includes or excludes all legal positions in each bin together.

**Pipeline.** Pass 1 diagnoses ambiguous observations. Pass 2 searches for additional evidence under design and permission constraints. Pass 3 checks the runtime contract and produces a verdict for each property. Missing evidence can leave projection correctness unknown even when totals agree.

**Evidence.** Stage 8 recorded zero false alarms and zero false passes across 188,520 bounded display checks. In Stage 9, all 36 browser traces matched the expected matrix. For cuts through coarse bins, both worlds remained UNKNOWN with original or repeated totals. Independent finer joint counts yielded PASS for A and FAIL for B. These are three repeats of twelve conditions in one controlled browser task. They do not estimate failure rates in deployed dashboards.

## 本地核对 · Verify the exhibit

在仓库根目录使用 Python 3.10+ 运行，无需联网或安装第三方库。  
Run from the repository root with Python 3.10+ and the standard library.

```sh
python -B verify_showcase.py
```

脚本核验展示文件摘要、PNG 尺寸、原图相等性、36 条预期裁决、校准与两份理论汇总。完整实验需要另备 Stage 8 冻结后端、原始批次和证书。展示版的 `src/recheck.py` 保留原批次锁定条件，无法仅用本仓库执行原始复核。

The command checks the exported files, figures and reported tables offline. It does not replay the full Stage 8 enumeration or the archived browser batch. The original replay requires the exact research archive, including its original source hashes.

### 导出说明 · Export notes

- Stage 8 批次 `20261224T122535990075Z`。Stage 9 批次 `20261224T143105793655Z`。原始 Stage 9 清单 SHA-256 为 `8d0d7a5a66693887b21fa5c3005e2c2da5d124ee33209a6c58aedb065bcecd5e`。
- 协议和源码副本以可配置路径替代本机位置，`protocol.sha256` 对应公开副本。原始协议 SHA-256 为 `aec159004466de2e0b44c9c533e6f4ea1201c077eb148347b7e900e9f9b702dc`。[截图索引](stage9_browser_demo/teaser.json)保留原始映射，公开版只包含四张 PNG。原实验首次像素检查的窗口偏移已按可见色带纠正，保留原截图和证书。
- The public protocol and source use configurable locations. The public digest covers the redacted protocol. The screenshot index maps the four public names to the archived frames. A post-capture correction localized the comparison windows from visible cell bands, retaining all original captures and certificates.
- 源码路径设置仅供阅读或另配研究环境。The optional settings below are for a separately equipped research environment. The exhibit check needs none of them.

| 环境变量 · Variable | 用途 · Purpose | 默认位置 · Default |
|---|---|---|
| `ALGEPRISM_STAGE8` | 上游源码和清单 · frozen upstream | `stage8/` at repository root |
| `ALGEPRISM_CHROMIUM` | Chromium 1255 · executable | `stage9_browser_demo/local/chrome-headless-shell.exe` |
| `ALGEPRISM_JS` | Vega 6.4.2 and Vega-Lite 6.4.1 | `stage9_browser_demo/local/` |
| `ALGEPRISM_FONT` | 字体 · Arial | `stage9_browser_demo/local/arial.ttf` |
