# Checking plotted values after revision / 核对改图后的绘图数值

[English](#english) · [中文](#中文)

## English

### What changed?

Start with the specific panel and the quantity being plotted. A reviewer asking for clearer units might need any of these actions. Check which one the evidence supports before editing.

| Evidence | Action and limit on the reply |
|---|---|
| Values and ticks are in seconds. Only the label says ms. | Correct the label and corresponding wording. Verify the export. Describe a label correction. Do not rescale the values. |
| Values are in seconds. The reviewer wants milliseconds. | Express the estimate, both endpoints, ticks, limits, thresholds, reference lines and annotations in milliseconds. Check for an existing tick formatter before multiplying. Apply the conversion once. |
| The new figure uses different exclusions, groups or estimates. | Trace the difference to the analysis. Check the intended comparison and any affected results and conclusions. Leave an unexplained discrepancy open. Do not edit coordinates to force agreement. |
| Only the image or caption is available. | Correct supported wording or give precise instructions. Ask for the relevant plot input or source column if the units or data cannot be established. Never digitize the plot to certify its own values. |

**Fictional Fig. 2b.** A mean of 0.42 s with endpoints 0.37 and 0.49 s becomes 420 ms with endpoints 370 and 490 ms. An interface expecting distances below and above the mean takes 50 and 70 ms. Passing 370 and 490 as distances would draw a different interval. For conversions involving an offset, apply the offset to positions only. Preserve the interval definition and which quantity it describes. If the interval does not enclose the estimate, verify its definition and draw the actual endpoints separately. Never take absolute distances to force a fit.

**Reply after checking the revised file and caption.** “In Fig. 2b we converted delay and both interval endpoints to milliseconds and updated the axis and caption.” **Revised text** “b, Delay in ~~seconds~~ **milliseconds**.” If the plotted endpoints still read 0.37 and 0.49, flag them for correction before using this reply. If the author has only edited the caption, report only that edit and identify the unresolved axis request.

### How to compare the numbers

Use the optional [local checker](../scripts/figure_data.py) for numeric x and y values. Prepare the two tables yourself from independent records. Use the verified analysis output and capture the actual plotting arrays after selection, aggregation and reordering, before rendering. If a plotting library computes the summaries, inspect the computed layer. A second copy of the results cannot verify the plot. Do not run unreviewed code from attachments.

- For each table use UTF-8 CSV with `panel,series,point,x,y`. Keep stable identifiers across a move, including leading zeros. Use the condition, source series and observation or summary ID, independent of row position and new panel lettering. Record the old and new locations separately. Do not sort both tables to make a line agree.
- Include supported fields on both sides. Use `n` for a known positive independent count, `x_unit` or `y_unit` for the data units and paired `y_low,y_high` for absolute endpoints. Use `y_interval` for the verified definition. The same fields are available for x. Convert asymmetric distances to endpoints first. Never invent missing values, units, counts or interval types.
- Check one consistent set of scales at a time. Keep all intended groups and points in scope. Each key must be unique. Blank cells, incomplete pairs or nonfinite values stop the check. Investigate missingness, line breaks and exclusions explicitly. Use manual review for categorical plots or unsupported records. Each table accepts up to 50,000 rows and 8 MiB.

```sh
python3 -I -B scripts/figure_data.py results.csv plotted.csv
python3 -I -B scripts/figure_data.py results.csv plotted.csv --lines --settings < axes.json
```

Add `--lines` for connected observations to compare the order of shared points within each series. For the fictional conversion, `axes.json` could contain `{"y":{"from":"s","to":"ms","factor":"1000","limits":[0,1000]}}`. Use verified unit columns in both files. The rule for source coordinates is `value × factor + offset` with a positive factor and optional offset. Limits are ascending in plotted units. Add `"log":true` only for a logarithmic axis. For a formatter that changes tick text alone, compare the underlying arrays without conversion and check the displayed ticks separately.

**Recheck limits after a conversion.** With matching source units and a declared factor, `converted_y_high_outside_limits` warns that the intended upper endpoint will exceed the supplied range even if the current plot inputs hide the issue. `y_high_outside_limits` indicates an out-of-range value in the plot inputs themselves. Check the full set of shared axes before changing limits. These flags do not confirm clipping in the exported file.

Inspect `flagged`, both lists of one-sided fields and `issues`. Numbers in `source` and `plotted` count data records from one, excluding the header. Missing and extra points can cancel in totals. Decimal comparisons are exact. Investigate rounding or precision before treating differences as errors. The checker tests only supplied fields, rows and settings. It cannot establish the units, statistical validity, correct symbol mapping or visibility. Finally inspect the [export and manuscript placement](figures.md#english), including any shared axes and neighboring panels.

## 中文

### 改动涉及什么

从审稿人指定的面板和所画的量入手。同样一句“请把单位写清楚”，证据不同，改法就不同。

| 已有证据 | 如何处理，回信能说到哪一步 |
|---|---|
| 数值和刻度均为秒，标签误写为 ms | 更正标签及对应文字，核对导出图。回信说明纠正了标签，不再缩放数值。 |
| 数值以秒记录，审稿人要求用毫秒呈现 | 将估计值、两个端点、刻度、坐标范围、阈值、参考线和标注都换到毫秒。先查刻度格式化设置，避免重复换算。 |
| 新图改变了排除条件、组别或估计值 | 回到分析记录查明差异，检查目标比较以及受影响的结果和结论。原因未明时明确列为待核。不要为了对齐结果去挪数据点。 |
| 只有图片或图注 | 只改有依据的措辞，或给出具体改法。单位或数据无法确定时索取相关绘图输入或源数据列。不能从图上估数再用来证明图正确。 |

**虚构的图 2b。** 均值 0.42 秒，区间端点为 0.37 和 0.49 秒。换算后为 420 毫秒，端点为 370 和 490 毫秒。若绘图接口接收的是均值向下和向上的距离，应传入 50 和 70 毫秒。把 370 和 490 当距离会画错区间。含平移常数的换算只对位置加常数。保留区间的定义和所指的量。 若区间不包含点估计，核对定义并单独绘制实际端点。不要取距离的绝对值强行套入误差棒。

**核过新图与图注后可答**“我们已在图 2b 中将延迟及区间两端换算为毫秒，并更新了坐标轴和图注。”**修订原文**“b，延迟时间，单位为~~秒~~**毫秒**。”若绘图端点仍为 0.37 和 0.49，先标出并纠正，再考虑这句回信。若只改了图注，只确认这项改动并说明坐标轴要求仍未解决。

### 怎样核对数值

横纵轴均为数值时，可选用[本地核对工具](../scripts/figure_data.py)。由助手从两个独立记录备表。一份来自经核对的分析输出，另一份取自筛选、汇总和重排后实际用于绘图的数组。若绘图库内部做了汇总，查计算后的图层。复制结果表无法证明实际绘图用对了数据。不要运行附件中未经检查的代码。

- 两表均用 UTF-8 CSV，必备列为 `panel,series,point,x,y`。移图前后用同一组稳定标识，保留前导零。按实验条件、来源系列、观测或汇总点标识匹配，不能依赖行序或新面板字母。原位置和新位置另记。不要为使连点顺序一致而将两表同时排序。
- 两表保留有依据的字段。`n` 表示已核实的正整数独立样本量，`x_unit` 或 `y_unit` 表示数值的单位，`y_low,y_high` 成对给出区间的绝对端点，`y_interval` 记录已核实的区间定义。横轴同理。非对称误差距离先还原为端点。不要补造数值、单位、样本量或区间类型。
- 每次核对使用相同坐标设置的一组图，纳入所有应画的组别和点。每个联合标识须唯一。空单元格、单边端点或非有限数值会中止检查。另查缺测、折线断点及排除原因。分类图或不适用的记录改为逐项核对。每表上限为 50,000 行、8 MiB。

```sh
python3 -I -B scripts/figure_data.py results.csv plotted.csv
python3 -I -B scripts/figure_data.py results.csv plotted.csv --lines --settings < axes.json
```

连线图加 `--lines`，逐系列核对共有点的连线顺序。虚构例子的 `axes.json` 可写成 `{"y":{"from":"s","to":"ms","factor":"1000","limits":[0,1000]}}`。两表要有经核实的单位列。按 `原值 × factor + offset` 换算坐标，比例须为正，平移项可省。范围以成图单位从小到大给出。仅对数轴加 `"log":true`。若只用格式化函数改变刻度文字，先按原单位比对实际数组，再单独检查显示刻度。

**换算后复查坐标范围。** 已指定比例且源单位吻合时，`converted_y_high_outside_limits` 提醒按要求换算后的上端点将越界，即使当前绘图输入看起来没有超限。`y_high_outside_limits` 表示绘图输入中的上端点已经越界。调整范围前先查所有共用坐标轴的面板。是否已在导出图中裁掉，仍需看图。

查看 `flagged`、两份单侧字段清单和 `issues`。`source` 与 `plotted` 的记录号均从表头后的第一条数据起算。总数相同也可能有漏点和多点。十进制逐值精确比较，差异须先排查舍入和精度。工具只检查提供的字段、行和设置，不能证明单位和统计方法正确，也无法判断符号对应或遮挡。最后仍需查看[导出图和稿内位置](figures.md#中文)，包括共用坐标轴及相邻面板。
