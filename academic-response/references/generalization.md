# Generalizability and external validation / 适用范围与外部验证

[English](#english) · [中文](#中文)

## English

Replace “generalizable” with a concrete statement naming the target and use. Start with the original sentence and data splits. For each task, check who, which sites, periods and devices supplied training, tuning and test data and whether any overlap. Use clear information already provided.

| Evidence available | What to report | Extrapolation to avoid |
|---|---|---|
| Results for one stain or modality (D02.3) | Name the image type, dataset and metric. | Extending a subset to all settings or inventing results when only a supplementary pointer is available. |
| Tasks in the same model cover different regions (D09.1) | State the geography alongside the first results for each task. | Transferring multisite evidence to a task tested at only one location. |
| Too few local samples for reliable splits, so training uses another source (D10.4) | Give training and independent validation populations and each group’s role. | Implying that local training, tuning and testing were all performed independently. |
| External data cover only a few ages (D16.1) | Report separable age groups and those with poorer performance. Check error and shifts against true values. | Treating high correlation or group separation as proof of individual accuracy and calibration. |
| A model in a service workflow (D11.3) | Identify necessary equipment, staff capabilities and subsequent actions. Mark which were evaluated. | Inferring deployment feasibility or improved outcomes from predictive performance alone. |

**When to add validation.** If cross-site deployment is the central claim and the data omit the target setting, specify the missing independent samples and results. For a description of existing cohorts, limit the abstract and discussion to the evaluated scope and explain untested settings. In cross-validation, check whether repeat records for one individual cross splits.

Five issues from five papers.

## 中文

把 “generalizable” 换成一句含对象和用途的具体判断。先要原句与数据划分说明。对每项任务核对训练、调参、测试各来自哪些对象、机构、时间和设备，有无重叠。已有明确说明就直接使用。

| 证据边界 | 可作出的判断 | 应避免的外推 |
|---|---|---|
| 有某种染色或模态的分项表现（D02.3） | 指明是哪种图像、哪个数据集及哪项指标 | 把单一子集当成对全部场景的验证。只见补图指引时不要虚报分项结果 |
| 同一模型的任务覆盖地域不同（D09.1） | 在第一次报告各任务结果时同时写出各自地域 | 将任务甲的多地验证转给只在一地验证的任务乙 |
| 本地样本不足以可靠拆分，借用其他来源训练（D10.4） | 报告替代配置的训练和实际独立验证对象，注明每组角色 | 暗示本地独立训练、调参和测试都已完成 |
| 外部数据只有少数年龄取值（D16.1） | 报告可区分的年龄组与表现下降的对象，检查预测与真实值的误差和偏移 | 用高相关或组间分离证明逐个对象预测准确、校准充分 |
| 模型用于具体服务流程（D11.3） | 说明需要的设备、人员能力和后续行动，标明哪些已经评估 | 由模型性能直接推断部署可行或实际结局改善 |

**何时需要补验证**　如果中心主张就是跨地点部署，当前数据未覆盖目标场景，明确指出还缺的独立样本和结果。若研究只想描述现有队列，先将摘要和讨论限定到已评估范围，并解释未验证情境。交叉验证时还要确认同一对象的重复记录是否跨分割出现。

本页 5 条、5 篇。
