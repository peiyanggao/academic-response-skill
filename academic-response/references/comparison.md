# Controls and sensitivity analyses / 对照与敏感性分析

[English](#english) · [中文](#中文)

## English

Turn the comment into a question that evidence can resolve. What should change in which result if one factor varies while specific conditions stay fixed? Request only the settings and results needed to answer it.

### Decide whether to add a control

- **Practical choice or attribution.** Present available tools under their own conditions and list differences in labels, training resources and inputs. For a gain attributed to one step, look for a comparison changing only that step on the same subjects. Adding a segmenter and matching supervision are distinct issues (D02.1). Use a shared framework and metrics where strategies are interchangeable on a common task (D09.3).
- **Pairing.** Where both inputs exist, report the target metric and trade-offs for the same subjects (D06.2). Separate cross-validation, common categories or a scatterplot alone cannot establish paired performance on identical test subjects (D16.3).
- **Realistic conditions.** Specify whether time, acquisition settings, noise or final image quality stayed fixed (D01.2). Withdraw an unsupported fold change while keeping a supported direction (D04.1). If an advantage depends on a weak baseline, deliberate or accidental, try a realistic configuration or narrow the claim (D04.2).
- **Specified software or a new trial arm.** Identify the problem the tool addresses. Distinguish implementation limits from theoretical constraints (D10.1). If an alternative addresses only some error sources, acknowledge the unused method and remaining differences (D13.2). A completed trial cannot add a randomized arm. Describe the actual control, its potential influence and the contrast the trial can identify (D07.1).

### Which comparisons are missing?

For “does the module help in both settings?”, make two rows, one per setting. For each, check the same outcome and test cases with the module present and absent. A full model in one setting and a reduced model in the other confound setting with configuration. If only one row has both results, report that contrast and name the gap. State whether the reduced model was refitted or the input was simply masked. If the broader claim matters, specify the missing comparison before proposing a rerun.

### What did the rerun test?

For descriptive differences across settings, check whether the settings are fully documented. For attribution to training size or another factor, look for a within-population analysis changing that factor alone. Even many simulations across populations may vary sample composition at the same time (D10.3). Report the trade-off alongside any gradient, for example interval width with coverage (D06.1).

**How much improvement came from training volume?** First check common test subjects, periods and metrics. Holding training data fixed while changing algorithms compares methods. Holding the method fixed while varying training size estimates a size effect in that setting. If the original comparison spanned sites or samples, neither new control directly partitions the original difference into attributable shares. Keep the new experiment’s total difference separate.

For a reference set, first address each item’s chance of selection. If the signal weakens with a measurable background, report the direction and explain what the original background tested. Justify retaining or changing the main analysis (D14.4). Raw estimates can change while relative attenuation stays similar. Specify exactly what agreed (D13.3).

**Anticipate a follow-up.** If the reviewer can still point to two simultaneous changes, how far does the evidence support a description? What minimum new evidence would preserve the attribution?

Eleven issues from ten papers on controls, plus three statistical examples.

## 中文

先把意见还原成一句可判别的问题，“如果把哪一项换掉，同时固定哪些条件，哪个结果应该怎样变化？”只索取能回答这个问题的设置和结果。

### 决定是否增加对照

- **实际选型或机制归因**　实际可得工具可以在各自条件下展示，但要列清标注、训练资源和输入差异。若声称增益来自某一步，优先找同一批对象上只改变该步骤的比较。新增分割器与公平比较监督信息是两个问题（D02.1）。共同任务上可替换策略时，应尽量共享框架和评价指标（D09.3）。
- **是否真的配对**　两种输入都可用时，在共同对象上分别报告目标指标和代价（D06.2）。两法各自交叉验证、仅选共有类别或添加散点图，都不能自动建立同一批测试对象的配对结果（D16.3）。
- **比较条件是否现实**　写清固定的是时间、采集参数、噪声水平还是最终图像质量（D01.2）。若倍数依赖无法支持的前提，撤掉倍数并保留有证据的方向（D04.1）。若只在故意或偶然偏弱的基线上有优势，尝试合理配置或限制范围（D04.2）。
- **指定工具或新增试验组**　先找工具要解决的问题。辨明软件实现的限制与理论条件（D10.1）。替代分析若只覆盖部分误差来源，直说未运行指定方法及尚余差异（D13.2）。已经结束的试验不能补设随机组。说明真实对照、它可能产生的影响以及试验能识别的组间差异（D07.1）。

### 究竟缺哪一组比较

“这个模块在两种情境下都有帮助吗？”按情境列两行，每行核对有无模块时的结局和测试对象是否相同。甲情境用完整模型、乙情境用精简模型，情境与配置就混在一起了。如果只有一行齐全，就报这一行的差异，点明另一行缺什么。交代删去后重新拟合了模型，还是仅在输入时屏蔽了信息。若仍要保留更宽的主张，先指出缺哪一组比较，再考虑复算。

### 复算究竟检验了什么

若稿件只描述不同条件下观察到的差异，先核对设置是否完整。若把差异归因于训练规模等某一因素，查看有没有同一人群内只改变它的分析。跨人群的许多模拟仍可能同时改变样本构成（D10.3）。观察到梯度时也要报告代价，譬如区间宽度和覆盖率应配对展示（D06.1）。

**问到“多少提升来自训练量”时**，先看原比较是否共用测试对象、时段和指标。固定训练数据换算法可以比较方法，固定方法换训练量可以估计特定设置下的规模差异。如果原比较横跨不同地点或样本，这两类新对照都不能直接把原差异分成归因比例。不要把新实验的总差当作原差异。

审稿人问参照集合时，先回答各项被选中的机会。换成实际可测背景后若信号减弱，应写清减弱的方向和原背景回答的另一问题，说明为何保留或更换主分析（D14.4）。另一个可能结果是原始估计变化、相对衰减相近。把“一致”限定在对应的量上（D13.3）。

**预判**　如果对方仍能指出两个条件同时变化，当前材料能支持结果描述到什么程度？要保留归因时，最小的新增证据是什么？

本页含对照主题 11 条、10 篇，另引用 3 条统计主题案例。
