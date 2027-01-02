"""Look up public cases or general decision rules. No automatic classification or policy inference."""
import argparse
import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit


def key(value):
    return " ".join(unicodedata.normalize("NFKC", value).split()).casefold()


FIELDS = {
    "医学": ("medicine", "medical sciences", "医学"),
    "农学": ("agriculture", "agricultural sciences", "农学", "农业科学"),
    "药学": ("pharmacy", "pharmaceutical sciences", "药学"),
    "工程": ("engineering", "工学", "工程", "工程学"),
    "计算机科学": ("computer science", "computing", "计算机科学", "计算机"),
    "统计学": ("statistics", "统计学"),
    "生命科学": ("life sciences", "生命科学"),
    "公共卫生": ("public health", "公共卫生"),
    "遗传学": ("genetics", "遗传学"),
    "计算生物学": ("computational biology", "计算生物学"),
    "计算科学": ("computational science", "计算科学"),
    "环境科学": ("environmental science", "environmental sciences", "环境科学"),
    "地球科学": ("earth science", "earth sciences", "geoscience", "地球科学"),
    "气候科学": ("climate science", "climatology", "气候科学", "气候学"),
    "水文学": ("hydrology", "水文学"),
    "材料科学": ("materials science", "材料科学"),
    "物理学": ("physics", "物理学"),
    "化学": ("chemistry", "化学"),
    "营养学": ("nutrition", "nutrition science", "营养学"),
    "生态学": ("ecology", "生态学"),
    "社会科学": ("social science", "social sciences", "社会科学"),
    "经济学": ("economics", "经济学"),
    "天文学": ("astronomy", "天文学"),
    "生物医学工程": ("biomedical engineering", "生物医学工程"),
    "细胞生物学": ("cell biology", "细胞生物学"),
    "运动科学": ("exercise science", "sports science", "运动科学"),
    "神经科学": ("neuroscience", "neurosciences", "神经科学"),
    "免疫学": ("immunology", "免疫学"),
}
NAMES = {key(s): name for name, aliases in FIELDS.items() for s in aliases}
EMPTY = {"", "unknown", "n/a", "unlabelled", "unlabeled", "未标注", "未知", "未提供", "待定"}
TAG_FIELDS = ("disciplines", "discipline", "学科", "学科分类")


def disciplines(value):
    """Keep unknown discipline names and never invent labels from a journal title."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
        raise ValueError("Expected a list of subject names / 学科须为名称列表")
    result = {}
    for field in (s for v in value for s in re.split(r"[;；,，、|｜]", v)):
        if key(field) in EMPTY:
            continue
        label = NAMES.get(key(field), " ".join(unicodedata.normalize("NFKC", field).split()))
        if label.startswith(("=", "+", "-", "@")) or "\x00" in label:
            raise ValueError("Invalid discipline / 学科名称无效")
        result.setdefault(key(label), label)
    return list(result.values())


def from_fields(row):
    """Union columns on a single record. / 合并同一条记录中的多个学科列。"""
    return disciplines([tag for field, value in row.items() if key(str(field)) in TAG_FIELDS
                        and value is not None for tag in disciplines(value)])


def kind(text):
    value = key(text)
    return FORMAT_KEYS.get(value, value)


def paper_id(text):
    """Mirror corpus DOI normalization for a standalone installation."""
    text = unicodedata.normalize("NFKC", text).strip().strip('<>"“”')
    text = re.sub(r"^doi\s*:\s*", "", text, flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", text, re.I):
        text = unquote(urlsplit(text).path.lstrip("/"))
    text = text.strip().lower().rstrip(".,。")
    for left, right in (("(", ")"), ("[", "]")):
        while text.endswith(right) and text.count(left) < text.count(right):
            text = text[:-1]
    return text if re.fullmatch(r"10\.\d{4,9}/[^\s<>\x00-\x1f\\]+", text) else ""


def read_catalog(path):
    """Read explicit fields only. Combine repeat DOIs only when their identity fields agree."""
    papers = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = [key(k) for k in reader.fieldnames or ()]
        if not {"doi", "论文doi", "article_doi"}.intersection(headers) or len(headers) != len(set(headers)):
            raise ValueError("Expected unique columns including DOI / 需要含 DOI 的无重复表头")
        for n, raw in enumerate(reader, 2):
            if None in raw:
                raise ValueError("Extra fields at row / 多余字段，行 " + str(n))
            row = {key(k): v or "" for k, v in raw.items() if k}
            def pick(*names, normalize=key):
                values = [row[k].strip() for k in names if row.get(k, "").strip()]
                if len({normalize(v) for v in values}) > 1:
                    raise ValueError("Conflicting aliases / 同行同一字段冲突 " + names[0] + " #" + str(n))
                return values[0] if values else ""
            doi = paper_id(pick("doi", "论文doi", "article_doi", normalize=paper_id))
            if not doi:
                raise ValueError("Invalid DOI at row / DOI 格式异常，行 " + str(n))
            entry = papers.setdefault(doi, {"doi": doi, "disciplines": [], "basis": "unlabelled"})
            for label, val in [("journal", pick("journal", "journal_name", "期刊", "期刊名称")),
                               ("article_type", pick("article_type", "publication_type", "文章类型", normalize=kind)),
                               ("title", pick("title", "article_title", "文章名称", "论文标题", "题名")),
                               ("study", pick("study_design", "study", "研究设计"))]:
                normalize = kind if label == "article_type" else key
                if val and entry.get(label) and normalize(val) != normalize(entry[label]):
                    raise ValueError("Conflicting metadata / 同一 DOI 的字段冲突 " + label + " #" + str(n))
                entry[label] = val or entry.get(label, "")
            tags = from_fields(row)
            if tags:
                basis = key(pick("discipline_basis", "学科依据")) or "source"
                if basis not in ("source", "manual", "inferred", "provisional"):
                    raise ValueError("Unknown discipline basis / 学科依据无效 #" + str(n))
                if entry["basis"] not in ("unlabelled", basis):
                    raise ValueError("Conflicting label sources / 请先核对学科来源 #" + str(n))
                entry["basis"] = basis
            entry["disciplines"] = disciplines(entry["disciplines"] + tags)
    return list(papers.values())


def select(papers, tags=(), journal="", article_type="", topic="", study="", unlabelled=False, basis="",
           strategy="", feedback="", issue_id=""):
    """Intersect fields. All specified discipline labels must match a single paper."""
    wanted = {key(t) for name in tags for t in disciplines(name)}
    if tags and not wanted:
        raise ValueError("Use --unlabelled for missing disciplines / 学科为空请用 --unlabelled")
    if wanted and unlabelled:
        raise ValueError("Choose named or missing disciplines / 已标注和未标注不能同时选")
    found = []
    for paper in papers:
        labels = {key(tag) for tag in paper["disciplines"]}
        if unlabelled and labels or not wanted <= labels:
            continue
        if basis and paper.get("basis") != basis:
            continue
        if journal and key(journal) != key(paper["journal"]):
            continue
        if article_type and kind(article_type) != kind(paper["article_type"]):
            continue
        if study and key(study) not in key(paper["study"] + " " + paper.get("study_en", "")):
            continue
        issues = [q for q in paper.get("issues", [])
                  if (not topic or q["topic"] == topic)
                  and (not issue_id or key(issue_id) == key(q["id"]))
                  and (not feedback or q["feedback_type"] == feedback)
                  and (not strategy or key(strategy) in {key(s) for s in q["strategies"] + q["strategies_en"]})]
        if (topic or issue_id or feedback or strategy) and not issues:
            continue
        found.append(dict(paper, issues=issues))
    return found


def read_guidance(path):
    """Read the two visible Markdown tables. Reject an ambiguous or incomplete index."""
    bad = "Check bilingual decision table / 请检查双语判断表"
    result, seen = {}, set()
    language = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line in ("## English", "## 中文"):
            language = "_en" if line == "## English" else "_zh"
            if language in seen:
                raise ValueError(bad)
            seen.add(language)
            continue
        if not line.startswith("|") or line.startswith(("| ID ", "|---")):
            continue
        cells = [part.strip() for part in line[1:-1].split("|")]
        if not language or not line.endswith("|") or len(cells) != 7 or not all(cells):
            raise ValueError(bad)
        code, topic, subjects, cue, check, action, limit = cells
        if not re.fullmatch("R[0-9]{2}", code) or not re.fullmatch("[A-G]", topic):
            raise ValueError(bad)
        labels = [[NAMES.get(key(t)) for t in group.split("+")] for group in subjects.split("/")]
        if any(None in group or len(group) != len(set(group)) for group in labels):
            raise ValueError(bad)
        if len(set(map(tuple, labels))) != len(labels):
            raise ValueError(bad)
        row = result.setdefault(code, dict(rule=code, topic=topic, contexts=labels))
        if row["topic"] != topic or row["contexts"] != labels or "cue" + language in row:
            raise ValueError(bad)
        for name, val in zip(("cue", "check", "action", "limit"), (cue, check, action, limit)):
            if not re.search(r"[a-zA-Z]{3}" if language == "_en" else r"[一-鿿]{2}", val):
                raise ValueError(bad)
            row[name + language] = val
    if not result or any("cue_en" not in r or "cue_zh" not in r for r in result.values()):
        raise ValueError(bad)
    return list(result.values())


# Format, journal and study design are different. Never infer one from another.
# 只列有专门双语问题的文稿类型。其他类型保留未知。
FORMATS = {
    "Article": ("研究论文", "研究文章"),
    "Analysis": ("分析文章", "分析论文"),
    "Technical Report": ("技术报告",),
    "Resource": ("资源稿", "资源论文", "资源文章"),
    "Brief Communication": ("短篇通讯", "简短通讯"),
    "Letter": ("研究短文",),
    "Registered Report": ("注册报告",),
}
FORMAT_KEYS = {key(s): key(name) for name, aliases in FORMATS.items() for s in (name, *aliases)}
FORMAT_KEYS["articles"] = "article"


def read_formats(path, rules):
    """Read format-specific questions without using journal or manuscript data."""
    known = {r["rule"] for r in rules}
    records, langs, lang = {}, set(), ""
    error = "Check bilingual article types / 请核对双语文稿类型表"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line in ("## English", "## 中文"):
            lang = "en" if line == "## English" else "zh"
            if lang in langs:
                raise ValueError(error)
            langs.add(lang)
        if not line.startswith("|") or line.startswith(("| Format |", "| 文稿类型 |", "|---")):
            continue
        cells = [s.strip() for s in line[1:-1].split("|")]
        if not lang or len(cells) != 5 or not line.endswith("|") or not all(cells):
            raise ValueError(error)
        name, question, action, limit, ids = cells
        codes = ids.split()
        if name not in FORMATS or not codes or len(set(codes)) != len(codes) or set(codes) - known:
            raise ValueError(error)
        row = records.setdefault(name, dict(article_type=name, label_zh=FORMATS[name][0], rules=codes))
        if row["rules"] != codes or lang in row:
            raise ValueError(error)
        if not all(re.search(r"[a-zA-Z]{3}" if lang == "en" else r"[一-鿿]{2}", s)
                   for s in (question, action, limit)):
            raise ValueError(error)
        row[lang] = dict(question=question, action=action, limit=limit)
    if set(records) != set(FORMATS) or not all("en" in r and "zh" in r for r in records.values()):
        raise ValueError(error)
    return list(records.values())


def for_format(rows, text):
    if not text:
        return rows
    if not key(text):
        raise ValueError("Empty article type / 文稿类型为空")
    return [r for r in rows if kind(text) == kind(r["article_type"])]


# The named examples are prompts for reading a comment. Do not infer journal policy.
# 各刊示例只提示可以核什么。刊规需要另查。
JOURNALS = (
    "Nature",
    "Nature Aging",
    "Nature Biomedical Engineering",
    "Nature Cancer",
    "Nature Catalysis",
    "Nature Cell Biology",
    "Nature Chemistry",
    "Nature Climate Change",
    "Nature Computational Science",
    "Nature Food",
    "Nature Genetics",
    "Nature Geoscience",
    "Nature Immunology",
    "Nature Machine Intelligence",
    "Nature Materials",
    "Nature Medicine",
    "Nature Metabolism",
    "Nature Methods",
    "Nature Nanotechnology",
    "Nature Neuroscience",
    "Nature Photonics",
)


def read_journals(path, rules):
    """Validate paired bilingual prompts and preserve unknown format evidence."""
    known = {r["rule"] for r in rules}
    error = "Check bilingual journal examples / 请核对双语期刊例证"
    data, languages, lang = {}, set(), ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line in ("## English", "## 中文"):
            lang = "en" if line == "## English" else "zh"
            if lang in languages:
                raise ValueError(error)
            languages.add(lang)
        if not line.startswith("|") or line.startswith(("| Journal |", "| 期刊 |", "|---")):
            continue
        cells = [s.strip() for s in line[1:-1].split("|")]
        if not lang or len(cells) != 5 or not line.endswith("|") or not all(cells):
            raise ValueError(error)
        name, item, fmt, prompt, rule = cells
        if (name not in JOURNALS or item not in ("A", "B") or fmt != "—" and fmt not in FORMATS
                or rule not in known or not re.search("[a-zA-Z]{3}" if lang == "en" else "[一-鿿]{2}", prompt)):
            raise ValueError(error)
        fmt = None if fmt == "—" else fmt
        row = data.setdefault((name, item), dict(journal=name, example=item, example_type=fmt, rule=rule))
        if row["rule"] != rule or row["example_type"] != fmt or lang in row:
            raise ValueError(error)
        row[lang] = prompt
    if (set(data) != {(j, letter) for j in JOURNALS for letter in ("A", "B")}
            or any(len({key(r.get(language, "")) for r in data.values()} - {""}) != len(data)
                   for language in ("en", "zh"))):
        raise ValueError(error)
    return list(data.values())


def journal_guide(directory, journal, article_type=""):
    """Return examples and format questions separately. Do not echo user input."""
    if not key(journal):
        raise ValueError("Supply a destination journal / 请给目标期刊全名")
    rules = read_guidance(directory / "patterns.md")
    rows = [r for r in read_journals(directory / "journals.md", rules) if key(r["journal"]) == key(journal)]
    formats = for_format(read_formats(directory / "formats.md", rules), article_type) if article_type else []
    kind_name = formats[0]["article_type"] if formats else None
    matches = []
    for row in rows:
        state = ("unrequested" if not article_type else "unknown_type" if not kind_name
                 else "unconfirmed_example" if not row["example_type"]
                 else "same" if row["example_type"] == kind_name else "different")
        matches.append(dict(row, type_relation=state))
    return {
        "basis": "illustrative journal examples",
        "scope": "Check the actual question, decision and current official instructions. "
                 "Examples cannot establish policy, frequency, compliance or scores. / "
                 "先核原问题、决定信和适用的现行官方说明。例证不能确定刊规、频率、合规性或分数。",
        "journal_found": bool(rows),
        "format_status": "unrequested" if not article_type else "known" if formats else "unknown",
        "format_guide": formats[0] if formats else None,
        "matches": matches,
        "next_step": "check_example_fit" if rows else "use_actual_request",
    }


def guidance(rows, tags=(), topic="", rule="", contains=""):
    wanted = {key(t) for tag in tags for t in disciplines(tag)}
    if tags and not wanted:
        raise ValueError("Use named disciplines / 请输入学科名")
    selected = []
    for row in rows:
        if topic and row["topic"] != topic or rule and key(row["rule"]) != key(rule):
            continue
        if not any(wanted <= {key(tag) for tag in group} for group in row["contexts"]):
            continue
        if contains and not any(key(contains) in key(v) for k, v in row.items() if k.endswith(("_en", "_zh"))):
            continue
        selected.append(row)
    return selected


# Public vocabulary supplements the examples and checks in patterns.md.
# 公开词组补充判断表中的示例和核查要点。
CUES = {
    "R01": "independent units|biological replicates|technical replicates|increase the sample size|pseudoreplication|独立单位|生物学重复|技术重复|增加样本|伪重复|independent samples|biological repeats|independent replicates|experimental units|independent experiments|independent animals|more subjects|重复几次|独立样本|实验单位|独立重复|独立个体|replicate counts|number of replicates|independent measurements|number of animals|增加受试者|重复次数|几个独立",
    "R02": "cutoff|cut off|threshold choice|threshold chosen|choice of threshold|justify the threshold|defined the threshold|分界值|阈值依据|选择阈值|阈值如何|截断值|临界值|threshold selection|why this threshold|how was the threshold|cutpoint|切点|阈值怎么|阈值选择|为何设为|界值依据",
    "R03": "confidence interval|confidence intervals|prediction interval|standard error|error bars|置信区间|可信区间|预测区间|误差条|标准误|error rate|interval estimates|prediction limits|confidence bounds|uncertainty interval|95 ci|误差率|错误率|区间估计|区间范围|个体预测区间|uncertainty bands|individual prediction|prediction bands|precision of the estimate|预测带|误差范围|置信限",
    "R04": "multiple testing|multiple comparisons|multiplicity|false discovery rate|fdr|family wise|bonferroni|多重比较|多重检验|多重校正|错误发现率|假发现率|stricter criterion|adjust for multiplicity|false discoveries|multiplicity correction|fwer|更严格的标准|多次检验|多重性",
    "R05": "excluded participants|exclusion criteria|selection bias|attrition|dropout|missing data|lost to follow up|排除标准|选择偏倚|选择偏差|失访|数据缺失|缺失数据|exclusion of|inclusion criteria|excluded from|missing observations|selection effects|排除原因|为何排除|为什么排除|纳入标准|为何剔除|为什么剔除|excluded observations|excluded subjects|missing values|handling missing|lost to followup|unavailable for follow up|lost participants|缺失值|缺失记录|样本流失|数据缺漏",
    "R06": "confounder|confounders|confounding|adjust for|adjusted for|covariate adjustment|covariates|混杂|协变量调整|调整协变量|控制变量|adjustment for|adjusting for|controlled for|covariate|调整因素|调整变量|混杂因素|校正变量",
    "R07": "fair comparison|fairly compared|unfair|same budget|information leakage|公平比较|比较公平|比较是否公平|不公平|同等预算|信息泄漏",
    "R08": "rank reversal|rankings|ranking changes|rerun the analysis|reanalysis|重新排名|排名变化|排名是否|重新分析|重算后|rank order|rank unchanged|change the ranking|ordering change|排序变化|排序是否|名次|排名变",
    "R09": "external validation|externally validated|validation cohort|independent validation|independent cohort|data leakage|test set overlap|externally validate|independent test set|外部验证|外部队列|独立验证|独立队列|数据泄漏|数据泄露|测试集重叠|validation set|out of sample|independent dataset|independent test|external test|外部数据|独立数据集|验证集",
    "R10": "causal|causality|mechanistic|mechanism|alternative explanation|因果|机制|其他解释|替代解释|reverse causation|cause or consequence|cause or effect|cause and effect|alternative mechanisms|反向因果|原因还是结果",
    "R11": "runtime|run time|wall clock|computational cost|inference time|运行时间|推理耗时|计算开销|计算成本|computing time|deployment cost|memory usage|resource requirements|耗时|内存占用|算力|部署成本",
    "R12": "shared inputs|independent reference|reference standard|training overlap|共享输入|独立参照|参考标准|训练集重叠|reference independent|independent benchmark|shared data source|参照独立|共同输入|共同数据源|参照是否独立",
    "R13": "figure legend|figure caption|axis label|scale bar|units on the axis|图注|图例|坐标轴|比例尺|纵轴|横轴",
    "R14": "representative example|representative images|field of view|full view|代表图|代表性图|代表性样本|完整视野|全景图|uncropped|representative fields|whole field|完整图|未裁剪|全视野|代表性视野",
    "R15": "data provenance|data source|data sources|which version of the data|数据来源|数据版本|实际纳入|入库",
    "R16": "reproduce the result|reproduce the results|reproduce the figure|reproducibility|install|installation|dependencies|clean environment|复现|依赖项|安装失败|运行失败|reproducible|reproduced|replicate the results|recreate the figure|can t run|环境配置|重现结果|重现论文",
    "R17": "editor requires|editor requests|decision letter|mandatory|optional|either option|if feasible|editorial requirements|决定信|编辑要求|编辑明确|二选一|强制要求|可以不做|如果可行|must we do both|one of the following|either of these|both required|choose one|or remove|or omit|or withdraw|三选一|任选其一|任选一种|二者选一|还是都要|都必须|或删除|或删去|允许替代|required or optional|obligatory|must both|do we have to|mandatory or optional|两项都要|都得做|两个都做|必须同时|必须做吗",
    "R18": "finalized|finalised|final version|already approved|already submitted|confirmed submission|approval pending|定稿|已获批|已批准|已提交|已上传|进度措辞|has been submitted|approval granted|submitted for approval|accepted for publication|已经提交|已经上传|已送审|已送批|已纳入提交包",
    "R19": "second round|previous round|re review|previous review|on revision|remaining concern|复审|上一轮|二审|上轮|追问",
    "R20": "cite|citations|citation|prior work|earlier work|novelty|补引|补充文献|补充引用|引用|首创|创新性|cite prior|originality|previous studies|earlier studies|prior studies|以往研究|已有研究|前人工作|补充参考文献",
    "R21": "overstatement|overstated|tone down|toned down|temper|soften|overclaim|too strong|suggestive|过强|降调|弱化|夸大|措辞过重|收窄|换词|claim is too broad|overstates|overstating|unsupported claim|more cautious|stronger than|措辞过强|过度解读|表述太强|言过其实|过度推断|overstated conclusion|too categorical|overly strong|claim is stronger|表述过于|过于绝对|夸大了|过度外推",
    "R22": "incorrect premise|misread|wrong number|mistaken assumption|误读|前提有误|前提不成立|弄错|数字看错",
    "R23": "estimand|primary endpoint|secondary endpoint|time origin|unit of analysis|risk set|主要终点|次要终点|目标量|分析单位|风险集|target population|outcome definition|primary outcome|secondary outcome|结局定义|目标人群|主要结局|次要结局",
    "R24": "propagate uncertainty|uncertainty propagation|error propagation|sensitivity analysis|sensitivity analyses|不确定性传播|误差传播|敏感性分析|propagation of uncertainty|sensitivity check|uncertainty in the inputs|robustness check|稳健性分析|误差传递|不确定性传递",
    "R25": "future work|future direction|if possible|for instance|where possible|future study|未来工作|将来研究|未来研究|可行的话|本轮必须|future research|possible future|left for future|this revision or|后续工作|写进展望|留待以后|留到未来|后续研究",
    "R26": "statistical power|sufficient power|adequate power|enough power|power analysis|sufficiently powered|adequately powered|underpowered|under powered|powered to detect|power calculation|post hoc power|sample size justification|sample size calculation|统计效力|统计功效|功效分析|检验效能|检验效力|统计效能|把握度|样本量依据|样本量是否足够|样本量不足|样本量估算|样本量计算|sample size rationale|powered for|sample size adequate|power to detect|样本量够|样本量根据|样本量合理|检验功效",
    "R27": "numbers disagree|inconsistent numbers|numbers differ|discrepancy between|does not match|数字不一致|数值不一致|数据对不上|数字不同|两处不符|数据矛盾|numbers do not agree|numbers don t agree|different numbers|inconsistent values|两处数字|数字不符|不相符|数值对不上|inconsistent across|values differ|different values|相差几人|差了几人|对不上号",
    "R28": "model specification|which model|included in the model|model covariates|adjustment variables|哪个模型|模型变量|协变量列表|调整了哪些|what model|models were used|model used|model was used|model generated|generated the estimates|produced the estimates|model produced|model formula|所用模型|使用的模型|用什么模型|哪种模型|用了什么模型|何种模型|模型设定|哪个回归|identify the model|specify the model|identify the regression|what regression|model responsible|which estimator|fitted model|回归方程|模型是用|用的是哪|由哪种方法|模型来源",
    "R29": "equivalent|equivalence|noninferior|noninferiority|non inferiority|non significant|nonsignificant|not significant|no difference|no significant difference|等效|非劣效|没有差异|无差异|未显著|不显著|无显著差异|equivalent results|non significant difference|absence of evidence|等价|无统计学差异|统计学不显著|null result|null finding|null test|similar efficacy|lack of significance|absence of a difference|未达显著|不显著的结果|结果相当",
    "R30": "interim analysis|interim review|protocol amendment|preregistered|pre registered|prespecified|pre specified|期中分析|中期分析|预先指定|预注册|方案修订|修改方案",
    "R31": "misunderstood|misunderstanding|my point was|i did not ask|i meant|误解|我想问|我原意|理解错",
    "R32": "include in the manuscript|in the manuscript itself|add to the text|in the main text|readers should|clarify in the manuscript|正文中补充|写进正文|补入正文|写入正文|读者能否|读者在哪里|add this to the manuscript|into the manuscript|readers see|稿件中补充|写入论文|写进论文|读者看到",
    "R33": "event count|count uncertainty|uncertainty in the number|event frequency|事件数不确定|事件次数|事件频率|计数的不确定性",
    "R34": "preprocessing|postprocessing|post processing|before correction|after correction|raw and corrected|预处理|后处理|校正前|校正后|原始值|处理阶段",
    "R35": "forecast|probability of occurrence|likely to occur|when will|will this occur|发生概率|何时发生|预计发生|预测会发生|会发生吗",
    "R36": "repeated measures|repeated measurements|repeated visits|mixed effects|mixed model|within subject|clustering by|clustered data|重复观测|重复测量|重复访视|混合效应|混合模型|组内相关|聚类相关|repeated observations|within participant|within patient|account for clustering|random effects|同一对象多次|多次测量|同一患者多次|随机效应|个体内相关|same patient|correlated observations|within patient correlation|重复记录|同一患者|患者内",
    "R37": "unreported|not reported|not measured|omitted outcome|missing outcome|not shown|未报告|没有报告|没报告|未测量|没有测量|漏报|缺少结果|not presented|not included in the results|没有展示|未展示|没有列出|结果缺失|why was it left out|outcome left out|result left out|outcomes omitted|not collected|为什么没写|数据没测",
    "R38": "renumbered|renumbering|moved to|supplementary figure|supplementary table|panel labels|图号|表号|编号变了|重编号|移到|补充图|补充表|send the outputs|send us the outputs|provide the outputs|share the outputs|supply the outputs|analysis outputs|model outputs|output files|full outputs|complete outputs|output for each|both outputs|两处标注|两处注明|分析输出|完整输出|各自的输出|输出文件|回归输出|模型输出|输出结果|分别提供输出|两份输出|提交输出|send outputs|share outputs|provide outputs|result files|analysis output|output tables|file locations|各自输出|每项输出|附结果|结果文件",
    "R39": "generalize|generalise|generalisability|generalizability|extrapolate|broader applicability|适用范围|外推|泛化|普适|通用性|generalise to|generalize to|applicable to|other settings|可推广|普遍性|适用于其他|适用性",
    "R40": "repository|source code|code availability|data availability|maintainer|attribution of credit|github|仓库|代码可用|数据可用|源码|源代码|维护者|available code|release the code|open source|data sharing|数据共享|开源|代码公开",
    "R41": "denominator|denominators|different sample sizes|sample counts|sample numbers|matched pairs|paired samples|number of completers|分母|人数|样本数|样本量不同|样本量不一致|配对样本|完成者|sample sizes differ|sample size varies|distinguish patients|样本总数|入组数|病例数|总例数|numbers of patients|number of subjects|number of participants|number at risk|入组人数|总样本|人次还是人数|参与者数量",
    "R42": "fine tuning|fine tuned|retraining|retrain|retrained|trained from scratch|without adaptation|transfer learning|微调|重新训练|重训|迁移学习|直接迁移|fine tune|out of the box|without retraining|pretrained model|无需训练|直接应用|预训练模型",
    "R43": "record linkage|linkage rate|linked records|registry coverage|data completeness|missing covariates|数据完整性|登记覆盖|记录链接|记录关联|缺失协变量|linked data|linkage success|unmatched records|coverage of the registry|链接成功率|匹配失败|关联成功率|登记完整性",
    "R44": "choice of comparator|comparator choice|this comparator|other baselines|baseline selection|benchmark against|choice of baseline|choice of model|对照选择|选这个对照|选择这一对照|其他基线|选择基线|基线选择|为何选用|baseline choice|comparator selected|alternative comparator|benchmark selection|为何选择这个对照|对照组选择|选择对照|比较对象选择",
    "R45": "simulated data|synthetic data|real data|simulations|real observations|模拟数据|合成数据|真实数据|实测数据|模拟结果|模拟验证|synthetic examples|simulation results|real world data|in silico|真实观测|模拟样本|仿真结果|真实世界数据",
    "R46": "word limit|word count|word allowance|journal transfer|transfer offer|exception granted|字数限制|字数上限|篇幅限制|放宽|转投|例外条款",
    "R47": "original analysis plan|primary analysis changed|recalculated|reestimated|re estimated|change in analysis|planned analysis|样本量重估|重新估算|原计划|分析计划变更|改了检验",
    "R48": "adjudication|inter rater|interrater|inter observer|interobserver|classification criteria|were classified|classification made|如何分类|判定标准|分类依据|分类标准|评定者|评价者一致|一致性判定|inter rater agreement|two raters|independent raters|classification rule|判定者|分歧如何|如何判定|判读者",
    "R49": "reporting summary|checklist|attachment|attachments|source data|supplementary file|报告表|核对表|附件|源数据|另交文件|补充文件|required files|supplementary material|submission files|please attach|as separate files|individual files|提交材料|提交文件|补交材料|单独文件|另附|请附上",
    "R50": "attribution|attributed to one component|attribute the effect|contribution of each|individual contribution|component effect|causality assessment|归因|单独作用|各自贡献|独立贡献|组成部分的作用|contribution of individual|which component|individual components|贡献分别|单个组分|哪一部分贡献|driven by a single|driven by one|one ingredient|single component|单个成分|某个组分|哪个组分|单一成分",
    "R51": "compare variability|comparison of variability|difference in variability|variability between|dispersion|heterogeneity of effects|spread of the data|异质性|离散程度|变异程度|波动大小",
    "R52": "cross validation|repeated fits|independent runs|random seeds|repeated runs|split by subject|交叉验证|重新划分|重复拟合|独立运行|随机种子|different seeds|重复运行",
    "R53": "report separately|separate components|each component|individual metrics|separate measures|composite score|分开报告|分开列出|组成指标|合成指标|各分量|component separately|breakdown by|disaggregated|拆分报告|分别报告|分别列出",
    "R54": "during peer review|during the review process|during review|before publication|permission to use|restricted access|data use agreement|审稿阶段|审稿期间|审稿时|数据使用许可|分析授权|访问权限|access for reviewers|reviewer access|access during peer review|审稿时访问|审稿人能否访问|审稿人使用",
    "R55": "incremental value|added predictive value|incremental benefit|incremental predictive value|improve prediction|improves prediction|added value|提高预测|改善预测|预测增益|增量价值|新增信息|incremental improvement|predictive gain|improve the prediction|额外价值|增量预测|预测能力提高",
    "R56": "time to reach|rate of change|faster rate|at the final time point|time course|earlier onset|变化速度|达到终点的时间|达标时间|最终比例|时间进程",
    "R57": "at a minimum|ideally|if available|if data are available|beyond the scope|if possible|最低要求|如果有数据|如有数据|理想情况下|超出本稿范围|minimum required|minimum revision|if resources permit|必要的最低|最低限度|至少需要|条件允许",
    "R58": "labels overlap|overlapping labels|annotation overlaps|improve readability|illegible|font size|hard to read|图中文字|标注重叠|刻度重叠|文字遮挡|字号太小|图看不清|overlapping text|labels are too small|text is too small|unreadable|文字重叠|太小看不清|字太小|标签重叠|labels collide|crowded labels|文字太小|标签挤|挤在一起|标注遮挡",
    "R59": "under each condition|across all combinations|each combination|in both settings|for both methods|in each setting|in both groups|每种条件下|每个条件下|每个组合|交叉比较|各个时间点|两种方法都",
    "R60": "missing negation|missing a not|missing the word not|should this read|reversed labels|in reverse order|order of events|漏了否定|漏了一个不|否定词|先后顺序|方向写反|顺序写反|标签颠倒|标反",
    "R61": "for visualization only|visualization only|visualisation only|embedding coordinates|umap dimensions|umap parameters|used for display|仅供展示|只用于可视化|可视化参数|降维坐标|看图选样|only for display|visualisation parameters|embedding used|仅用于展示|可视化结果|仅作展示",
    "R62": "built in|built into|native support|third party tool|external package|additional input|interoperability|自带功能|内置|外部工具|额外输入|可选模块|用户自备|互操作",
    "R63": "negative examples|known positives|negative set|sampled negatives|negative labels|positive cases only|negative cases|false positives|specificity and sensitivity|缺少负例|阴性样本|未检测|算阴性|负样本|负例|假阳性|true negatives|negative controls|negative samples|负类样本|阴性对照|阴性病例",
    "R64": "ablation|ablate|removing the module|without this component|leave one component out|feature removal|with and without this|消融|去掉模块|移除组件|去掉该组件|屏蔽特征|删掉这部分|ablation study|drop this feature|remove this component|移除模块|去掉这一部分|去掉这个模块|switch off|turn off the module|remove the block|drop the module|without the module|去除模块|移除该模块|关掉模块",
    "R65": "tutorial|demonstration data|demo data|example input|example notebook|example script|worked example|example dataset|教程|示例代码|示例输入|演示数据|示例数据|复现论文结果|重现这张图",
    "R66": "all experiments|every experiment|all samples|every sample|all figures|all panels|all participants|entire dataset|all datasets|all analyses|所有实验|全部样本|所有样本|全部图|每个面板|各个面板|每个样本|所有数据集|所有分析|全部完成",
    "R67": "strict inequality|inclusive threshold|inclusive cutoff|equal to the threshold|equal to the cutoff|at the cutoff|at the cut off|inequality sign|boundary value|边界值|含等号|包含等号|不等号|是否包含等于|正好等于|恰好等于|保留方向|exactly at the threshold|equals the threshold|include equality|on the boundary|等于阈值|等于界值|取等号|包含边界|exactly on the cutoff|at the boundary|how are ties|on the cut off|equal values|恰为界值|正好在界值|刚好等于|等号算",
    "R68": "which relationship|what does this refer to|causal verb|causal language|implies movement|implies causation|use of the word|qualify the claim|修饰哪|限定语|动词暗示|因果动词|因果措辞|把相关写成|这句话指的是|作用对象",
    "R69": "first detected|first detection|first observed|first appeared|time of onset|already present|before baseline|首次检出|首次发现|首次出现|第一次测到|最早出现|起始时间|检出限|已在基线|earliest detection|first time detected|onset time|首次观测|首次测得|最早检测|发生时间",
    "R70": "swap the axes|reverse the axes|direction of overlap|reciprocal overlap|proportion of each|correlation between|which two variables|两轴互换|互换横纵轴|相关系数|反向比例|双向比例|重叠比例|分母互换|哪两个变量",
    "R71": "each dot|each symbol|what do the dots|what does each point|panel specific|shared legend|different panels|每个点|每根柱|每种颜色|符号代表|各分图|通用图例|分图说明|各面板|各个点|each marker|each bar|each point represent|what does a dot|每个符号|点代表|每个圆点|颜色代表|circles represent|dot represent|each circle|what is plotted|what is a point|圆圈代表|图里的圆圈|一个点代表|圆点表示",
    "R72": "correct callout|wrong table|wrong reference|reference number|broken link|wrong link|incorrect link|wrong accession|wrong panel|cross reference|renumbered|指错表|错号|引用错|交叉引用|表号|图号|登录号有误|链接指向",
    "R73": "which groups|between which groups|which comparison|which contrast|pairwise comparisons|pairwise comparison|omnibus test|against the control|family of tests|哪两组|哪些组之间|两两比较|哪一对|哪组比较|哪项比较|总体检验|共同参照|校正范围|校正集合|groups compared|which pair|comparisons were made|reference group|哪两组比较|比较的是哪|组别比较|参照组",
    "R74": "recommend acceptance|recommend publication|suitable for publication|satisfied with the revision|all concerns addressed|no further comments|happy with the revision|推荐接收|建议接收|没有其他意见|无进一步意见|无其他意见|原则上接收|满意但|仍有一点|minor revision only|no further concerns|happy to recommend|同意接收|无其他问题|可以接收|没有更多意见",
    "R75": "exceed 100 percent|above 100 percent|greater than 100 percent|over 100 percent|negative percentage|normalized to control|negative percent|超过100 percent|大于100 percent|低于0 percent|below 0 percent|大于百分之百|超过百分之百|百分比为负|百分数为负|负百分比|归一化到对照|more than 100 percent|exceeds 100 percent|percentages above|percentages below|超出百分之百|高于100 percent|百分比超过",
    "R76": "measured or calculated|measured or simulated|directly measured|measured directly|estimated or measured|measured on the device|actual hardware|theoretical bound|projected value|直接测得|实测还是|估算还是|理论上界|理论界限|实际器件|目标件|实机测试|外推到|measured or estimated|measured versus predicted|experimental or theoretical|实测值|测量值还是|实际测量|理论值",
    "R77": "at least one event|chance of observing|probability of observing|events needed|equal power|power to detect a difference|rare subgroup|detection probability|至少一例|至少观察到|观察到事件|检出比例|检出概率|同等效力|同等功效|同等检出能力|罕见亚组|probability of detecting|observe at least one|at least one case|至少发现一例|发现至少|观察到至少|至少一次事件",
    "R78": "title still|title remains|title is too broad|narrow the title|revise the title|change the title|change the name|proposed name|singular or plural|title and abstract|标题仍|题名仍|题名过宽|修改标题|标题和摘要|单复数|改名建议|命名争议|名称仍|title overstates|title suggests|title implies|title claims|标题夸大|题目过宽|题名暗示|题目仍",
    "R79": "training overlap|training set overlap|seen during training|training data contamination|data contamination|test set leakage|held out during selection|overlap with the training|data leakage|test contamination|benchmark contamination|训练集重叠|训练数据重叠|训练时见过|评测污染|数据泄漏|数据泄露|测试集泄漏|测试集污染|题目重叠|training and test|train test overlap|benchmark leakage|evaluation leakage|训练和测试|训练集和测试集|训练集与测试集|训练时是否|调参时用过",
    "R80": "support this sentence|supports this sentence|first described|first coined|original discovery|cite the original|cite the primary|appropriate citation|misattributed|wrong reference|首提|首次命名|原始文献|错引|误引|支持这句话|支持该句|原始出处|优先权",
    "R81": "opposite inequality|opposite directions|inequality reversed|inequality is reversed|upper or lower bound|upper or lower limit|bound reversed|at most or at least|sign reversed|wrong sign|same number|不等号反了|不等号写反|界限方向|上限还是下限|上限与下限|符号写反|同一个数字|数值相同|校样错误|inequality direction|inequality symbols|reversed sign|direction of the inequality|不等式方向|大于还是小于|方向相反|上下限颠倒",
    "R82": "within person change|within subject change|individual transitions|same individuals|same subjects|population composition|longitudinal trajectories|same participants|paired observations|个体变化|个体轨迹|同一批对象|同一批人|同一受试者|同一个体|群体构成|个体转变|跨时点配对|within individual|same people|same cohort members|same patients|同一组人|同一批患者|同一组对象|个体层面变化",
    "R83": "outside the tested range|beyond the tested range|sensitivity to the choice|sensitivity to this threshold|perturbation range|different data source|extreme values|near the threshold|超出测试范围|指定阈值|扰动范围|更换数据源|换一套数据|更严的阈值|临界区域|极端取值|range of values tested|more stringent threshold|more extreme|敏感性检验范围|测试的范围|极端条件",
    "R84": "test for interaction|interaction test|interaction term|interaction effect|effect modification|difference in changes|significant in only one group|significant in one group|effects differ between|difference between subgroups|p for interaction|组间交互|交互检验|交互作用|变化量之差|只有一组显著|一组显著另一组|组间效应差|亚组差异|效应修饰|formal interaction|subgroup effect|group by time|interaction between treatment|组别与时间|亚组间差异|亚组效应|组间差异检验",
    "R85": "reasonable request|upon request|on reasonable request|requests for access|data access request|time to access|timeframe for access|access criteria|who approves|who grants access|access committee|data request|terms of access|应合理请求|合理请求|申请后多久|获取时限|答复时限|审批时限|申请数据|谁来审批|访问条件|数据申请|依申请提供|获批后交付|application process|request procedure|access process|approval process|申请流程|获取流程|审批流程|多久能拿到",
    "R86": "absolute number|absolute numbers|absolute count|absolute counts|counts and percentages|counts and proportions|fraction of time|proportion of time|number or percentage|counts or percentages|proportion of individuals|绝对数量|绝对个数|绝对数|时间占比|时间比例|人数占比|个体比例|给出个数|人数还是人次|例数和百分比|absolute frequencies|how many cases|percent or number|counts as well as percentages|绝对例数|人数和比例|比例和例数|例数还是比例",
    "R87": "order of subtraction|which is subtracted|subtracted from|sign convention|change of sign|changes sign|sign reversal|reversal of sign|negative tick|negative values|crosses zero|positive values indicate|相减顺序|减去哪个|谁减谁|正负号|符号反转|变号|负刻度|跨零|过零点|正值表示|正值代表|方向反转|subtracting|sign of the difference|sign of the change|which way round|相减方向|减哪个|正负方向|正负含义",
    "R88": "original analysis|original estimate|previous analysis|replaced the analysis|change of metric|previous metric|change in definition|original discrepancy|no longer used|superseded analysis|原来的分析|原先的分析|原分析|旧分析|旧结果|原来的结果|原先的结果|原先的差异|换了指标|换了分析|更换指标|更换分析|不再使用原|更换判据",
    "R89": "effect size|effect sizes|magnitude of the effect|practical significance|practically significant|practical importance|practical relevance|meaningful difference|how large is the difference|clinical relevance of the difference|效应量|效应大小|实际意义|实际重要性|差异有多大|实际影响|有意义的差异|差异幅度|有多大意义|clinically meaningful|practical implications|meaningful effect|meaningful improvement|临床意义|实际价值|实际差别|clinically important|clinically relevant|clinically significant|practically important|有多重要|有多大影响",
    "R90": "held constant|held fixed|keeping the same|varying only|at fixed temperature|at a fixed temperature|at the same temperature|as a function of temperature|while holding|what was varied|what was held|保持不变|固定不变|固定温度|固定距离|固定条件|固定了什么|改变了什么因素|仅改变|只改变|同温比较|相同温度下|fixed value|constant temperature|controlled variable|温度不变|是否固定|控制不变",
    "R91": "exact p values|exact p value|exact pvalues|exact pvalue|actual p values|adjusted or unadjusted|raw or adjusted|uncorrected p values|unadjusted p values|p values in bold|boldface indicates|asterisks indicate|replace the asterisks|significance stars|significance symbols|精确的p值|精确p值|确切的p值|确切p值|原始p值|加粗依据|粗体表示|星号代表|星号表示|星号改成|去掉星号|星号和数值|显著性标记|校正前还是校正后|actual p value|exact significance|stars indicate|bold values|准确p值|具体p值|粗体和星号|星号对应",
    "R92": "still cannot find|still can t find|still missing from|still not included|not in the revised manuscript|missing from the revision|despite the response|previous rebuttal stated|claimed to have added|not included in the revision|上一轮说|上轮说已|上轮说已经|仍未见|还是找不到|仍然找不到|仍未补|声称已补|说已补|上次漏交|回信说已加|回信说已经补|still absent|still not found|cannot locate the promised|could not find the promised|仍然没有|依旧找不到|上次承诺",
    "R93": "missing error bars|no error bars|error bars are missing|error bars missing|cannot see the error bars|error bars are not visible|error bars not visible|where are the error bars|why are there no error bars|smaller than the symbols|smaller than the markers|show error bars|add error bars|看不到误差棒|看不见误差棒|看不到误差条|误差棒不见|缺少误差条|缺少误差棒|没有误差棒|没有误差条|补充误差棒|误差条被遮挡|误差棒比点小|加上误差棒|error bars hidden|error bars obscured|error bars not shown|error bars invisible|误差棒被|误差线看不见|误差条在哪里|误差线在哪里",
    "R94": "equal numbers of trials|same number of trials|same number of events|matching the number of|match the number of|equal number of observations|balanced sample sizes|balance the number|equal numbers of participants|per participant counts|trials per subject|observations per participant|匹配事件数|样本量配平|人数配平|配平样本|配平事件|平衡样本量|平衡观测数|每人观测数|每人记录数|每人试次数|观测次数也|相同的事件数|试次数相同|observations per subject|same number of observations|trials per participant|equal trial counts|每人的观测|观测次数相同|试验次数相同",
    "R95": "sum to 100 percent|sum up to 100 percent|add up to 100 percent|add to 100 percent|total 100 percent|sum to one|sum to unity|remaining percentage|missing percentage|percentages do not add up|percentages don t add up|mutually exclusive and exhaustive|占比之和|比例之和|相加不等于100 percent|加起来不到100 percent|加起来不是100 percent|加起来超过100 percent|加起来不足100 percent|加到百分之百|总和不到一百|百分比总和|各项占比相加|各项比例相加|互斥且穷尽|sum to 100 per cent|percentages add up|percentages sum|percentages fail to add|百分比之和|份额之和|百分比相加",
    "R96": "state of the art|current best|best available alternative|best reported values|previous generation|over the earlier version|over the previous version|historical baseline|compared with your previous|simultaneously achieved|achieved simultaneously|simultaneously meet|same device|领先同行|领先多少|现有最优|当前最好|最佳水平|历史基线|旧代器件|前一代|比前版|相对前版|和上代|同时达到|同时达标|同一台设备|current benchmark|previous model generation|best competing|best alternative|最佳替代|当前最优|最先进|上一代",
    "R97": "updated release|previous release|new code version|new version of the code|updated version of the code|tested the previous version|tested the earlier version|ran the old version|worked in the old version|retest the code|rerun the example|rerun the updated|tested this release|updated scripts|新版代码|更新后的代码|旧版跑通|旧版本跑通|新版能跑|试跑版本|重跑示例|重测新版|试过旧版|代码更新后|上次试跑|新版也能运行|新版也跑通|current release|latest release|retest the latest|new release|newest release|rerun the revised|retested the code|最新版本|当前版本跑|新版重跑|重测过|更新后跑",
    "R98": "still appears|still present in|still occurs|still mentioned in|claimed to have removed|said you removed|removed throughout|replaced throughout|remove all mentions|remove all references to|all occurrences|change throughout|corrected throughout|all instances of|replace throughout|声称已删除|说已删除|说已删掉|删了还有|为什么文中还有|仍然出现|仍有该词|仍在文中|全文替换|全局替换|全文改成|全文统一修改|所有出现处|已全部删除|全部删掉|所有提法|全都改了|still implies|still contains|still listed|still appears in|still uses|claims remain|仍然保留|仍能看到|摘要仍|正文仍有|仍可见|still says|still states|still claims|still asserts|still described|仍然写着|还写着|摘要还在|依然声称",
}


def clean_phrase(text):
    return " ".join(re.sub(r"[\W_]+", " ", key(text)).split())


# Only remove explicit disclaimers about a topic. Keep negative findings and requests.
# 仅排除明说不问的主题。保留否定结果和“为什么没有做”等实质问题。
DISCLAIMED = re.compile(
    r"(?:\b(?:not asking (?:you )?(?:about|for|to)|not (?:a )?question (?:about|of)|"
    r"(?:did not|didn[’']t) ask (?:about|for|you to)|not concerned (?:with|about)|not referring to|"
    r"no need to (?:discuss|address))\b|"
    r"(?:我(?:们)?问的不是|并非(?:在)?问|不是(?:在)?问|不需要讨论|无需讨论|不涉及的是|"
    r"没(?:有)?(?:要求|让你们)|并未要求|不是要求))"
    r"(?:(?!\b(?:but|instead|rather|please)\b|而是|只是|请|[,.!?;:。！？；，：\n\r]).)*")

# Non-adjacent words in a single request. Labels are public descriptions, never user excerpts.
FIGURE_MARKS = r"\b(?:curves?|lines?(?! of (?:work|research))|symbols?|colou?rs?|plots?|figures?|markers?|traces?|series|palette|panels? [a-z0-9])\b"
WITHOUT_COLOUR = r"\b(?:gr[ae]yscale|colou?r[- ]?blind\w*|without colou?r|black[- ]and[- ]white|indistinguishable)\b"
REQUESTS = {
    "R01": (
        (r"\b(?:figures?|panels?|legends?)\b.{0,25}?\b(?:sample sizes?|number of (?:replicates|runs|observations))\b", "sample size in figure"),
        (r"\b(?:sample sizes?|number of (?:replicates|runs|observations))\b.{0,25}?\b(?:figures?|panels? [a-z0-9]|legends?)\b", "sample size in figure"),
        (r"(?:图\s*\d+|fig(?:ure)?\s*\d+|分图|面板|图注|图例).{0,12}?(?:独立样本|样本量|独立重复|重复次数)", "图中样本量")),
    # Keep a display cue close to the affected object. A bare resolution or
    # a study of colour vision does not establish a figure request.
    "R13": (
        (r"\b(?:legends?|captions?)\b.{0,72}?\b(?:whereas|but|while|versus)\b.{0,25}?\b(?:axis|axes)\b.{0,25}?\b(?:units?|seconds?|minutes?|hours?|days?|mm|cm|ms|km)\b", "check units against axis"),
        (r"(?:图注|图例|坐标轴|横轴|纵轴).{0,20}?(?:秒|分钟|小时|厘米|毫米|单位).{0,14}?(?:图注|图例|坐标轴|横轴|纵轴).{0,12}?(?:秒|分钟|小时|厘米|毫米|单位)", "图注与轴单位"),
        (r"\b(?:figures?|panels?|axes|axis|plots?|insets?)\b.{0,36}?\b(?:wrong units?|units? (?:are |is )?(?:wrong|reversed|inconsistent))\b", "figure unit mismatch"),
        (r"\b(?:axis|axes)\b.{0,35}?\b(?:units?|labelled|labeled|instead of|rather than)\b", "check axis label"),
        (r"(?:图\s*\d+|分图|图中|面板|坐标轴|插图).{0,20}?单位.{0,6}?(?:错|写反|不符|不一致|缺|漏)", "图中单位有误")),
    "R58": (
        (r"\b(?:improve|revise|fix|redraw|replot|relabel|enlarge|resize)\s+(?:the\s+)?(?:figure|panel|plot)\s+(?:s?\d+[a-z]?|[a-z])\b", "inspect requested panel"),
        (r"(?:改善|改进|修改|重画|重绘|调整|放大)(?:一下|这张)?(?:图\s*[sS]?\d+|分图\s*[a-z])", "核对指定分图"),
        (r"\b(?:colour|color|visual) contrast\b|\bcontrast\b.{0,36}?\b(?:plotted curves|lines|symbols|labels|legend)\b", "visual contrast"),
        (r"(?:图中|分图|标签|文字|两条线|配色|颜色).{0,12}?(?:对比度|分辨不出|无法辨认)", "成图可读性"),
        (FIGURE_MARKS + r".{0,65}?" + WITHOUT_COLOUR, "distinguishable without color"),
        (WITHOUT_COLOUR + r".{0,65}?" + FIGURE_MARKS, "distinguishable without color"),
        (r"\b(?:legends?|labels?|ticks?|panels? [a-z0-9]|insets?|annotations?|figures?|images?)\b.{0,35}?"
         r"\b(?:overlaps?|obscures?|conceals?|covering|covers|cropped|clipped|cut off|blurry|pixelated|too small|resolution|dpi|larger)\b", "figure legibility"),
        (r"\b(?:resolution|dpi)\b.{0,25}?\b(?:figures?|panels? [a-z0-9]|plots?|charts?)\b", "figure resolution"),
        (r"\b(?:larger|enlarge|increase|higher resolution|high[- ]resolution|higher dpi|move)\b.{0,32}?\b(?:axis labels?|tick labels?|legend text|panel labels?|figure resolution|figure files?)\b", "figure legibility"),
        (r"(?:曲线|图例|线型|符号|标记|配色|图中|分图|红绿|图\s*\d+).{0,26}?(?:灰度|黑白|色盲|色觉|不用颜色|仅靠颜色|分不清|难以区分|区分不开)", "不用颜色区分"),
        (r"(?:色盲|色觉|灰度|黑白|不用颜色|不靠颜色).{0,26}?(?:曲线|线型|图例|符号|标记|分图|配色|图\s*\d+|红绿)", "不用颜色区分"),
        (r"(?:图\s*\d+|图像|图中|插图|彩图|原图|分图|面板|坐标轴|图例|刻度|轴标签|图的|图件|导出图).{0,18}?(?:分辨率|模糊|遮住|挡住|太小|放大|截断|裁切|裁掉|遮挡|重叠|看不清|字号)", "成图可读性"),
        (r"(?:提高|调大|增大|放大|加大).{0,16}?(?:图的分辨率|图分辨率|图中文字|图例字号|轴标签|刻度字|分图标号)", "成图可读性")),
    "R71": (
        (r"\binsets?\b.{0,48}?\b(?:not (?:addressed|discussed|explained|described|mentioned|defined)|unexplained|undefined|not clear)\b", "explain inset"),
        (r"\b(?:explain|describe|clarify|define|mention|discuss)\b.{0,30}?\binsets?\b", "explain inset"),
        (r"(?:插图|内嵌图|内插图|小图|放大图|局部放大).{0,18}?(?:未解释|没有说明|没解释|未提及|没提到|缺少说明|未说明|没有提到|含义)", "解释插图"),
        (r"(?:解释|说明|描述|补充).{0,12}?(?:内嵌图|内插图|局部放大图|图内小图)", "解释插图"),
        (r"\b(?:what|which|explain|clarify)\b.{0,35}?\b(?:points?|dots?|arrows?)\b.{0,32}?\b(?:represent|indicate|mean|denote|correspond to|stand for)\b", "identify plotted marks"),
        (r"(?:同色|两个|这两|红色|蓝色|黑色).{0,6}?(?:点|符号|标记).{0,14}?(?:代表|分别|对应|混淆|分不清|含义|什么意思)", "图中标记含义"),
        (r"\b(?:what|which|do|does|identify|define)\b.{0,36}?\b(?:lines?|curves?|bars?|symbols?|colou?rs?)\b.{0,25}?\b(?:indicate|represent|denote|mean|stand for)\b", "meaning of graphical marks"),
        (r"\b(?:show|overlay|plot|add|include)\b.{0,18}?\b(?:raw|individual|paired|all) (?:data )?(?:points?|observations?|values)\b", "individual data points"),
        (r"(?:显示|绘制|叠加|标出|提供|补上|展示).{0,12}?(?:原始|个体|每个|配对)(?:数据点|观测值|散点|点)", "个体数据点"),
        (r"(?:黑线|红线|实线|虚线|曲线|颜色|线型|点形|箭头).{0,10}?(?:代表|含义|表示|指代|对应)", "符号或线型含义"),
        (r"\b(?:what|define|specify|explain|state|identify|clarify)\b.{0,35}?\b(?:error bars?|whiskers?|shaded areas?|shaded bands?)\b", "meaning of graphical marks"),
        (r"(?:误差[线棒条]|阴影(?:区域|带|部分)?|虚线|实线).{0,12}?(?:什么|表示|指代|代表|含义|定义|标准差|标准误)", "误差或符号含义")),
    "R93": (
        (r"\b(?:lacking|lack|without|missing|omitted|invisible|not showing)\b.{0,18}?\berror bars?\b", "error bars not visible"),
        (r"\b(?:add|draw|plot|plotting|include|show|display)\b.{0,26}?\b(?:error|uncertainty) (?:envelopes?|bands?|bounds?)\b", "display uncertainty"),
        (r"(?:绘制|画出|画上|加上|补上|增加|标出|显示|补充).{0,10}?(?:误差带|误差包络|置信带|不确定性范围|不确定性带)", "补充不确定性"),
        (r"(?:未给|未画|未标|看不见|未显示|看不到|省略|缺少).{0,7}?(?:误差棒|误差线|误差条|误差带)", "未见误差")),
    "R17": (
        (r"\b(?:rerun|recalculate|repeat|recompute|redo|remove|omit|delete|withdraw|drop|revise|retain)\b"
         r".{0,90}?\bor (?:else |explicitly |clearly )?(?:report|state|describe|identify|specify|clarify|explain|label|document|disclose|indicate|remove|delete|omit|withdraw|drop|revise)\b",
         "alternative actions"),
        (r"(?:重算|重跑|重新计算|复算|重做|删除|删掉|移除|保留).{0,45}?或(?:者|明确|在|说明|删|注明|标|写|交代|报告)", "可选处理方式")),
    "R38": (
        (r"\b(?:send|supply|attach|provide|share|include|forward|enclose|submit)\b.{0,70}?\boutputs?\b", "requested output"),
        (r"(?:提供|附上|请发|发送|提交|给出|分享|附两|给我).{0,35}?输出", "索取输出")),
    "R28": (
        (r"\b(?:which|what)\b.{0,28}?\b(?:models?|regressions?|specifications?)\b", "model identification"),
        (r"(?:哪|什么|何种).{0,12}?(?:模型|回归|设定)", "核对模型")),
}


def normalized_units(text):
    return clean_phrase(key(text).replace("%", " percent "))


@lru_cache(maxsize=128)
def public_phrases(rule):
    result = []
    for phrase in CUES.get(rule, "").split("|"):
        if phrase:
            token = clean_phrase(phrase)
            latin = re.compile(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])") if re.search("[a-z]", token) else None
            result.append((phrase, token, latin))
    return result


# The fallback ranks public questions by informative shared terms. The vocabulary,
# document frequencies and cache keys come only from the distributed guide.
# 补查按共同的区分词排序。词频与缓存只取自公开判断表。
STOP = set("""
about above actual after again against also among analysis analyses and another answer any anyone are article authors available based
because been before between both can case change changes check could data describe detail different discuss does
did each either else estimate explain figure for from further give given has have how include included into just like
manuscript many may method methods model more most new not now one only other our paper please point question
report reported request result results reviewer said same says should show shown some still study suggest table test than
that the their these they this those two use used using value was way were what when where whether which who why too
will with without would you your
""".split())
STOP_ZH = set("""
一下 一些 一个 上述 下的 不是 不同 之间 为了 为何 什么 他们 以及 作者 你们 例如 分析 判断 可以 吗 请 哪个 哪些
如何 如果 对于 已经 建议 是否 情况 怎么 我们 报告 提供 数据 方法 文章 有无 模型 没有 研究 结果 能否 说明 这个 这些
这样 还是 问题 需要 给出 论文 比较 确认 请问 审稿 现在 其中 部分 可能 看到 具体 认为 所有 每个 分别 修改 究竟 这件 件事
""".split())
FORMS = {
    term: root for root, variants in {
        "replicate": "replicate replicates replication replications repeats repeated repeat",
        "sample": "samples sampling sampled sample specimens specimen",
        "individual": "individuals subjects subject patients patient participants participant people individual",
        "variation": "variance variances spread variation variability dispersion",
        "threshold": "cutoff cutoffs threshold thresholds cutpoint cutpoints",
        "estimate": "estimated estimation estimates",
        "exclude": "excluded exclusion exclusions excluding exclude removed",
        "uncertainty": "uncertain uncertainty uncertainties",
        "adjust": "adjusted adjustment adjusting adjustments adjust",
        "similar": "similar comparable equivalent equivalence",
        "observe": "observe observations observation observed observing",
        "measure": "measurement measurements measured measuring measure",
        "predict": "predict predictions prediction predictive predicted forecast",
        "compute": "compute calculated computation calculate computed calculating calculation",
        "validate": "validate validation validated validating",
        "simulate": "simulation simulated simulations simulate synthetic",
        "train": "training trained train",
        "update": "update updated latest revised newest",
        "release": "version versions release releases build",
        "represent": "represents represent indicates indicate denotes denote",
        "separate": "separate separately individualize disaggregate",
        "initial": "initial original previous earlier old",
        "missing": "missing absent missingness omitted",
        "significant": "significant significance significantly",
        "match": "match matches matching matched balanced balance",
        "independent": "independent independently independence",
        "compare": "comparison comparisons compared comparing compare",
        "group": "group groups arm arms",
        "classify": "classify classified classification categories category",
        "proportion": "percentage percentages shares proportion proportions fraction fractions",
        "choose": "choice chosen selection selected choose select",
        "rank": "rank ranks ranking rankings ordering",
        "multiple": "multiple multiplicity",
        "citation": "citation citations reference references cited cite",
        "reproduce": "reproduce reproduced reproducible reproducibility recreate",
        "tested": "tested testing retest retested",
    }.items() for term in variants.split()
}


# Some questions turn on a combination of ideas rather than a particular wording.
# Within a row, "|" separates concepts. A single concept alone never adds a hit.
# 竖线分隔需结合判断的概念，单一概念不会触发推荐。
CONCEPTS = {
    "R01": "replicate independent count separate unit 独立 重复 单位|animal donor culture well field specimen mouse mice patient subject sample 动物 个体 供者 培养 视野 小鼠 样本|how many number size more increase 多少 几个 几次 扩大 增加",
    "R02": "threshold cutoff cutpoint boundary split dichotomized thresholding 阈值 界值 截点 切点 分界 门槛|choose chosen basis rationale derive determine select justify why decide 选定 取值 依据 选择 为何 为什么 理由 确定",
    "R03": "interval band limits uncertainty precision prediction error 区间 范围 误差 预测 不确定|mean individual next single patient observation future rate proportion 均值 平均 单个 个体 未来 下次 新人 新样本 下一次 概率",
    "R04": "many multiple multiplicity hundreds family simultaneous stricter correction adjustment corrected 多项 多个 多次 多重 批量 校正 校正后 更严|test comparisons discoveries false significance survive significant positives marker 检验 比较 显著 阳性 发现 假设 判据",
    "R05": "excluded exclusion dropped lost unavailable eligible omitted missing discarded dropout retained attrition 排除 剔除 丢失 失访 筛掉 缺失 资格 没有纳入|selection bias followup enrollment inclusion initial differ eligible selected included remaining baseline attrition observations 偏倚 偏差 入组 纳入 基线 失访 选择 剩余 随访 观测",
    "R06": "adjust adjustment control controlling include omitted covariate condition conditioning account 调整 控制 校正 纳入 考虑 遗漏|confounding confounder mediator causal exposure pathway covariate age sex factor variable 混杂 变量 年龄 性别 暴露 路径 中介 后果 共同原因",
    "R07": "both one only same equal different advantage competing asymmetric unfair available 相同 都能 同样 同等 不同 只有 仅有 公平 另一|access labels input information budget resources allowed tuning baseline competitor method comparison 算力 标签 预算 信息 输入 资源 调参 方法 对手",
    "R08": "rank rankings ranking order lead best winner ordering 排名 排序 名次 榜首 第一 最好 最优|remain reverse change still correction updated redo repeat rerun reanalysis corrected recompute 仍然 是否 先后 更正 重新 重算 调整后 变化 改变",
    "R09": "external independent another new held separate unseen outside different 独立 外部 未见 另一 新的 不同 留出|replication evaluation validation hospital site patient set cohort center dataset 验证 队列 医院 中心 数据集 检验 测试 人群 地点",
    "R10": "association correlation evidence support demonstrate prove observation distinguish result relationship 相关 观察 证明 推断 支持 区分|cause leads consequence mechanism explanation alternatives drives responsible direction 因果 导致 原因 机制 解释 结果 驱动 产生",
    "R11": "include total actual deployment timing cost time memory expensive overhead latency runtime hardware 耗时 内存 耗费 时间 成本 算力 部署 昂贵|training preprocessing setup inference preparation end prediction machine compute running scale sample per throughput 预处理 推理 训练 准备 每个 单次 计算 运行 规模 硬件",
    "R12": "reference benchmark truth standard target labels 参照 金标准 基准 真值 标签 参考|share shared same input independent derived source constructed circular overlap depends both 共用 同一 共享 独立 重叠 构造 来源 循环 用过 生成",
    "R13": "fig figure axes plot y axis caption legend line chart scale panel 图中 图例 图注 坐标轴 刻度 图上 面板 曲线|wrong agree mismatch error units scale correct reversed label inconsistent different 数据 单位 标错 错误 写反 一致 标注 矛盾 对应",
    "R14": "images image panel micrograph field crop view photographs example 视野 图像 切片 照片 图片 局部 例子 全图 显微|representative selected chosen full larger entire selection uncropped original show zoom typical 代表 选取 挑选 原图 全貌 完整 典型 全景",
    "R15": "source version dataset database records release archive survey 数据集 来源 库中 版本 数据库 调查 记录|download obtain import use cite include feed incorporated actually used analysis 下载 导入 引用 纳入 用于 采用 使用 收录 实际",
    "R16": "software script code package analysis notebook environment program command 脚本 环境 程序 软件 代码 安装 命令|error fails failed reproduce replicate regenerate run recreate result dependency cannot execute 缺少 失败 重现 复现 依赖 运行 报错 跑通",
    "R17": "editor mandatory option either alternative optional required requirement must obligations 编辑 决定信 硬性 可选 允许 要求 任选|both instead or choose alternatives replace acceptable sufficient reviewer 两项 两个 一项 两者 选择 同时 必须 还是 替代 都要",
    "R18": "approved approval submitted signed finalized finished complete uploaded accepted sent ready 定稿 最终 提交 上传 批准 审批 签字 送审 完成|claim say describe pending draft already wording state still yet awaiting revision version 写成 声称 能否 可以 表述 仍未 草稿 已经 尚未 确认 版本",
    "R19": "previous earlier second later next round rereview revision reply response 复审 上轮 这轮 第二轮 上一次 前轮 上一轮 回信|resolve satisfied closed remaining silent addressed reviewer mentioned accepted concerns settled 回应 解决 接受 认可 提及 意见 没再 追问 沉默",
    "R20": "prior previous earlier existing literature novel novelty original similar published 前人 先前 以往 早期 已有 首次 创新 既往|study paper method reported mention reference cite work account contribution credit 研究 方法 文献 工作 引用 论文 报道 贡献 补引",
    "R21": "word wording language claim suggest phrase conclusion statement evidence assertion 措辞 建议 说法 表述 用词 断言 主张 结论|strong weaker softer cautious overstate temper qualify replace narrow support justified 过强 谨慎 弱化 收窄 换成 替换 改成 支持 过度",
    "R22": "reviewer referee comment assumption premise reader critic thinks believes claims 审稿人 审稿 意见 对方 读者 以为 前提|wrong incorrect incorrectly misread actually mistake mistaken error confused 数字 错误 弄错 误读 弄混 看错 有误 实际",
    "R23": "estimate estimating estimand outcome endpoint unit target risk effect define quantity 估计 目标 结局 终点 风险 单位 定义|population time followup death baseline horizon starting participant events censoring measures person exposure 人群 起点 时间 随访 死亡 事件 删失 基线 个体 人次",
    "R24": "uncertainty uncertainties error noise imprecision assumptions variation uncertain 误差 不确定 波动 假设 测量偏差|propagate affect impact downstream final influence change result conclusion account transmit 传递 影响 传播 最终 改变 结论 结果 计入",
    "R25": "example suggestion instance future possible suggest perhaps could optional 举例 例如 比如 建议 将来 今后 未来 后续|now required must necessary obligation revision defer need wait 当前 本轮 现在 必须 需要 推迟 以后 修回",
    "R26": "sample study enroll recruitment cohort participants subgroup subjects effect power observations 样本量 样本 人数 效能 把握度 亚组 招募|detect enough sufficient power adequate precision powered calculation justify detectability designed difference 足够 够不够 检出 依据 效力 计算 差异 把握度 功效",
    "R27": "number figure counts table text abstract supplement methods results values manuscript totals 数字 正文 摘要 表格 附表 文中 数值 补充 计数|agree correct different discrepancy differs inconsistent mismatch reconcile match 矛盾 不同 不一致 不符 对不上 哪个对 不一样 差异",
    "R28": "model regression analysis adjustment predictor covariate specification formula equation fit 模型 回归 方程 调整 分析 拟合|include enter estimates produced stage which variables terms adjustment fitted published used output 纳入 变量 哪个 哪种 哪一 进入 对应 生成 系数 发表 参数 输出",
    "R29": "significant null difference failed distinguish statistical significance statistically nonsignificant effect 显著 差异 统计学 检出 拒绝|equivalent same equal similar comparable equivalence absence noninferior alike match rule 相同 相当 相似 等效 等价 一样 无差别 没有差异 证明",
    "R30": "plan protocol prespecified original trial interim registered amendment analysis 方案 计划 原定 预设 预先 期中 中期 试验 注册|change amendment switched reviewed decided stopping decision date data before after unblinding 调整 中途 修改 更改 揭盲 决定 更换 时间 何时 停止",
    "R31": "asked question point meant concern requested misunderstood intended asking 询问 想问 原意 本意 问的 问题 质疑|instead rather actually answer reply misunderstood missed different concerned meant response 回答 回信 理解 误解 不是 并非 理会 答非所问 实际",
    "R32": "reply letter response rebuttal answer explanation clarified clear 回信 回复 答复 解释 回应|reader manuscript include text paper add appear incorporate clarify itself 读者 文中 论文 正文 稿件 加入 写进 补充 写入",
    "R33": "events counts number frequency days exceedances totals occasions 次数 事件 频次 计数 天数 总数|uncertain uncertainty error precision interval estimated variation variability 不确定 精度 误差 估算 区间 波动",
    "R34": "raw normalized corrected processing before after original preprocessing postprocessing calibration adjustment 原始 校正后 校正前 预处理 标准化 处理后 处理前 修正后|comparison stage step compared measure metrics values reported input output derived 比较 指标 数字 对照 步骤 环节 阶段 输入 输出 报告 结果",
    "R35": "forecast future predict predicting projection scenario expected likely risk probability possible 预测 情景 将来 预计 可能 概率 预报 未来|happen occurrence occur when conditions sufficient will location timing observed period reach actual 发生 何时 条件 达到 现实 时间 出现 实际 观测",
    "R36": "multiple repeat repeated correlated dependence correlation clustered several independent nested 同一 重复 相关 独立 嵌套 多次 多个|patients subject individual samples measurements observations cluster records visits site participant person mouse animal hospital 访视 对象 受试者 个体 测量 观测 患者 样本 医院 记录 动物",
    "R37": "omitted absent missing why excluded measured outcome missingness 未见 为什么 未列 漏掉 未测 没有 测过|report measured collected results shown reported presented mentioned outcome endpoint display excluded 展示 报告 检测 测量 收集 结果 结局 指标 数据 排除",
    "R38": "moved shifted relocated now instead supplementary supplement appendix file output evidence 补件 移至 转到 改放 找到 附录 补充 输出 文件 证据|original table panel figure location where find locate requested same which asked results 表格 图中 哪张 位置 要求 原先 原图 提供 对应 结果 需要",
    "R39": "apply applicable general extend hold remains beyond replicate limited wider transfer generalizable 适用 推广 外推 普遍 泛化 扩展 成立|outside another population setting material wider other conditions different additional examples new 其他 不同 另外 另一 人群 环境 条件 材料 案例 范围 地区",
    "R40": "repository resource database collection dataset code software package library 网站 仓库 资源 数据库 数据集 代码 软件 汇编|created maintained original maintainers owners built developed added public available access credited existing 团队 维护 贡献 开发 建立 创建 新增 开放 原有 共享 获取",
    "R41": "count samples numbers participants denominator individuals enrolled recruited subjects patients totals size 人数 分母 受试者 样本 例数 入组 总数 患者|differ discrepancy smaller fewer analysis followup paired matched eligible included baseline retained final table rows 不同 不一致 差别 对不上 减少 纳入 配对 随访 入组 基线 终点 实际",
    "R42": "transfer pretrained network training weights parameters adaptation recalibration retrained tuning frozen 迁移 训练 权重 参数 微调 调参 适配 重新|new fixed changed unchanged frozen adapt updated site cohort target retrain fitted same direct another 固定 直接 更新 重新 调整 沿用 另一 新的 中心 队列 改动 不变",
    "R43": "linked linkage matching registry hospital database registers records charts matched 关联 链接 联结 登记 连接 记录 数据库 匹配 病历|complete missing proportion coverage rate eligible available capture gaps population success percent variables completeness 缺失 完整 比例 匹配率 覆盖 成功 变量 有效 多少 能用",
    "R44": "comparator baseline control reference benchmark algorithm competitor comparison comparisons competing 基线 对照 比较对象 参照 基准 对比 基准线|why choose choice alternative chosen missing selection selected include omitted against rationale compare stronger 为什么 为何 选择 挑选 选用 没有 遗漏 纳入 排除 依据 其他",
    "R45": "simulated simulation synthetic artificial generated modeled modelled virtual 仿真 模拟 生成 合成 人工 构造|real measurements observations experimental collected measured empirical actual recorded source input derived 实际 真实 实测 测量 观察 观测 采集 现场 实验 原始",
    "R46": "permission exception relaxed waiver concession allowed transfer agreed journal editor limit 豁免 放宽 例外 转投 编辑 宽限 同意 允许|limit applies requirements words figures count length restrictions other original journal instructions also 其他 仍需 限制 字数 上限 要求 期刊 规则 同样 适用 图数 篇幅",
    "R47": "original planned protocol design assumed changed switched instead final now 新的 原定 原来 原先 计划 方案 改成 换成 更改 实际|power sample calculation estimate size recalculated analysis test assumptions calculations update 样本量 计算 估算 重新 效能 功效 检验 设计 把握度",
    "R48": "classified labels labelled annotation assigned judged rated raters read reviewers observers coders criteria category 分类 类别 标签 标注 判定 阅读 评分 评定 评价者 分组|adjudicate resolve disagreement agreement defined rules unclear disputed conflicts classified independent who decided criteria 谁 标准 独立 分歧 不一致 争议 规则 一致性 如何 仲裁",
    "R49": "form checklist required metadata portal attachment source reporting upload file 表单 附件 表格 清单 文件 上传 提交系统 声明|submission separately include filled fields statement manuscript also requirement submitted completed needed provide 系统 填写 另行 提交 正文 声明 还要 要求 单独 一并 包含",
    "R50": "components component combination mixture ingredient combined intervention treatment bundle elements individual drug 组合 组分 成分 组成 联合 整体 干预 单个 单独 部分|attribute explain alone responsible independent driven effect contribution isolate separate distinguish caused contributes 归因 贡献 驱动 引起 造成 来自 导致 独立 区分 作用 哪一",
    "R51": "spread variance dispersion scatter variability varied variable heterogeneous deviation fluctuation width 波动 离散 变异 方差 分散 标准差 分布|group arms within between wider larger greater same compare equal differ significantly treatment 两组 组内 组间 更大 差异 相同 比较 一样 一致",
    "R52": "repeat repeats folds runs variation validation round repetitions trials splits seeds 交叉 折数 每折 重复 轮次 划分 种子 运行 多次|resampling random train independent performance evaluation variability fitting refit new different subjects datasets samples 随机 独立 数据集 样本 重新 拟合 训练 评估 性能 评测 变异",
    "R53": "separate separately break breakdown each individual apart split disaggregate respective 分开 分别 分项 拆开 单独 逐项 拆分 每种|components parts time sites directions totals pooled aggregate report values results individually combined summary 分量 组成 部分 结果 报告 指标 总和 合并 方向 时点 汇总",
    "R54": "reviewer referees review reviewing editor access request permission 审稿人 评审人 审稿 评审 编辑 权限|access link accessible private restricted during now currently download available permission inspect embargo 访问 使用 打开 查看 下载 审稿期间 目前 受限 授权 链接",
    "R55": "addition adding improvement increase extra prediction predictive improve gain incremental benefit improves performance discrimination 提升 增加 预测 提高 改善 增益 额外|model existing baseline beyond predictor include information marker score factor variable standard clinical auc 模型 现有 基础 原有 加入 基线 指标 标志 信息 变量 评分",
    "R56": "speed rate faster sooner earlier slope timing accelerate time duration quickly reached 速度 更早 更快 达到 用时 耗时 斜率 提前|final proportion fraction eventually endpoint achieved target number higher percent end responding 最终 终点 比例 更多 目标 总量 数量 末次 终末 占比",
    "R57": "ideally minimum preferred desirable necessary optional feasible enough requested scope effort 最低 至少 理想 条件 建议 可行 扩展 范围 充分|can must need require required now sufficient have instead defer current revision alternative later 必须 需要 做到 本轮 当前 足够 可以 推迟 替代 以后",
    "R58": "overlap labels font small read readable legible size printed reduced resolution crowd illegible tiny distinguish 字号 读清 看清 看不清 文字 标签 太小 重叠 遮挡 辨认 清楚|plot figure panels labels axes legend text ticks image graph colors annotations column chart 图中 坐标 标注 刻度 图例 图表 面板 分图 颜色 排版 缩小",
    "R59": "each both every across pair all combination compared crossed separately 两种 各种 所有 每个 分别 同时 两个 组合|conditions settings methods times groups datasets variants metrics sites outcomes algorithms protocol 条件 方法 对象 数据集 时间 时点 模型 组别 结局 场景 水平",
    "R60": "word missing reversed reverse order before after inversion swapped typo omitted sequence meant opposite 漏掉 前后 顺序 颠倒 少了 漏了 写反 相反 先后 打反|meaning conclusion direction event sentence change wording label read intended text labels negation sequence occur 意思 含义 否定 原意 结论 事件 方向 标签 次序 句子 文字",
    "R61": "visualization visualisation projection embedding coordinates display map umap tsne dimensional plot clustering 可视化 展示 显示 降维 坐标 投影 嵌入 画图 散点图 聚类|selection selected choose influence affect change fit model estimate parameters score analysis used only tuning inference 筛选 选择 拟合 估计 影响 参与 分析 评分 参数 计算 仅仅",
    "R62": "tool program package software module platform function workflow system app pipeline plugin library 软件 工具 功能 程序 包里 模块 系统 平台|native natively built external third party requires separate manual user provided dependency supports install included additional 额外 自带 另行 单独 外部 内置 依赖 用户 安装 需要 提供 第三方",
    "R63": "negative negatives controls class noncases absent labels unlabelled unlabeled 阴性 负例 负类 负样本 对照 负标签 未标注|tested verified sampled constructed selected untested known labelled missing assumed recorded examples confirmed defined detection 核实 检测 记录 抽样 选择 定义 确认 判为 构建 未测 阳性",
    "R64": "removed removal removing leave omitted without disable ablated drop excluded missing switch excluding 消融 去掉 移除 关闭 去除 删去 删除 拿掉 不用|performance accuracy feature module block layer component network gain retrain prediction impact improve 效果 性能 精度 特征 组件 模块 部分 输入 预测 准确率 提升",
    "R65": "demo demonstration tutorial example notebook readme instructions toy sample walk 示例 演示 教程 样例 入门 文档|paper published main figure match reproduce regenerate yield recreate output results result same 原文 图表 论文 主图 复现 重现 结果 发表 一致 得到",
    "R66": "all every entire throughout whole each full universal 全部 所有 每个 全集 整个 每一 所有的|only subset selected actually tested checked included applies refer restricted limited some claim available 部分 子集 选取 挑选 检查 指的 只对 声称 实际 适用 范围",
    "R67": "exactly exact equal identical right ties equality inclusive count boundary equals 刚好 正好 恰好 等于 恰等 取等 等号 相等|threshold cutoff boundary cut limit include included excluded exclude side group classified above below category pass 界值 阈值 临界 分到 纳入 计入 算入 哪组 哪边 哪侧 排除 界限",
    "R68": "verb causal implies link cause relationship leads assertion clause phrase connection 动词 句中 因果 关系 环节 导致 暗示 关联|qualifier hedge weaken soften qualify refers modify uncertain which still wording may changes subject 修饰 限定 弱化 哪段 哪一 哪个 仍然 可能 语气 主语",
    "R69": "first earliest initially already began before start onset emerged appeared earlier prior timing 初次 首次 第一次 最早 开始 已经 之前 原先 起始|detected detect observation seen observed measured occurrence present existed test sample time baseline 检出 出现 发生 观察 测到 存在 发现 测量 检测 基线 采样",
    "R70": "direction reverse inverse swap switching exchange symmetric reciprocal axes fraction percentage compared 反向 互换 反过来 方向 对称 比例 交换 调换|overlap denominator variables relationship correlation proportions axes labels numerator statistic plotted axis shared 分母 分子 重叠 相关 变量 横轴 纵轴 坐标 比值",
    "R71": "dots dot point bars marks symbol points markers circles shape color colours line shading legend 符号 点是 散点 柱子 圆点 颜色 图例 线条 标记 阴影|each denote represent means panels panel identical same units number observation meaning correspond 代表 表示 对应 每个 分图 面板 所有 相同 含义 一样",
    "R72": "points refers link citation reference table panel accession number figure callout 图号 表号 交叉 引用 链接 编号 指向 图表 登录号|wrong broken supposed locate mismatch directs leads corrected intended instead correct find elsewhere numbered 错误 对应 找不到 错了 应该 有误 应为 不符 跳转 所指",
    "R73": "value pvalue contrast comparison tests omnibus pairwise tested compared significant pvalues 检验 比较 显著 差异 标注|which groups pair between all versus control reference against specific global pooled 哪些 哪两 两组 哪组 总体 两两 对照 参照 所有",
    "R74": "accept accepted publication recommend satisfied positive happy favorable favourable concerns objections approval 接收 发表 认可 满意 肯定 通过 接受 意见|still minor but no remaining reply respond further yet revision asks more however 还有 但仍 但是 是否 还要 没有 回复 回应 剩余 建议",
    "R75": "percent percentage proportion normalized relative baseline 比例 百分 占比 归一化|negative exceeds exceed below above impossible larger limit range 负数 为负 超过 超出 大于 高于 小于 低于 上限 范围",
    "R76": "measured tested directly empirical physical device recorded experimental machine 实测 直接 实际 测量 硬件 器件 设备 仪器|computed extrapolated predicted estimated simulation theoretical calculated projected bound derived target inferred 推算 计算 理论 估算 外推 目标 模拟 预测 推断",
    "R77": "observe observing see detect find chance probability detection power 观察 发现 看到 检出 功效 概率 把握度|rare event distinguish difference groups sufficient sample detect single least rates 罕见 稀有 差异 至少 事件 一例 比较 组间 样本量",
    "R78": "title name naming heading terminology 标题 题名 名称 题目 命名|broad implies wording scope changed still narrow revision claim stronger suggests singular plural results abstract promise wide 改动 修改 结论 仍然 表述 改名 单数 复数 覆盖 范围 仍在 暗示 声称 宽泛 夸大 收窄",
    "R79": "training trained tuning selection development label seen overlap duplicate pretraining learned 训练 调参 选择 筛选 标注 见过 重复 泄漏 泄露|test evaluation benchmark validation examples answers held testing contamination candidates inputs questions samples 验证 测试 题目 答案 评测 评估 基准 输入 样本",
    "R80": "reference cited citation paper source publication article study citations 文献 引文 论文 引用 原文 出处|support justify originally first coined attribute sentence actually discovery credit directly primary specific 证据 支持 证明 最早 首次 命名 归功 首提 句子 原始 这句",
    "R81": "upper lower sign bound inequality direction opposite limit reversed minimum maximum labels symbols 上限 下限 不等式 不等号 界限 符号 方向 相反 至少 至多|same text number value contradict disagree label response table proof consistent printed switch reply instead 一样 相同 文字 回信 冲突 不符 不同 表格 标注 一致 原文 校样",
    "R82": "same paired followed matched within individual individuals population sample composition different repeat 同一 配对 个体 构成 同样 同批 同组 人群 逐人|time waves years visits longitudinal transition changed change participants people patients tracked subjects cross 时间 年份 随访 访视 变化 转变 对象 人员 两次 时点 追踪",
    "R83": "sensitivity robustness perturbation tested explored requested checked tried range repeat plausible 敏感 稳健 检验 测试 考察 扰动 试过 要求 范围|condition threshold outside vary specified alternative extreme include change beyond covered dataset different source 阈值 条件 极端 取值 指定 情景 替换 其他 不同 数据源 更换 覆盖",
    "R84": "subgroup groups intervention arms effect treatment difference changes response interaction 组间 亚组 两组 效应 干预 变化 治疗 交互|significant only differ compare formal test heterogeneous interaction versus modification between 显著 只有 不同 差异 异质 比较 检验 组间",
    "R85": "request apply access permission controlled proposal sharing data approval application 申请 获取 访问 开放 共享 审批 授权 数据|decides approve how long days timeline delay criteria process conditions steps who committee procedures 谁 多久 时限 条件 流程 步骤 委员会 受理 期限 等待",
    "R86": "proportion percentage fraction rate share percent relative 占比 比例 百分 发生率 时间比|counts numbers absolute fewer number cases total patients events individuals time duration 人数 个数 数量 绝对 例数 时间 总数 人次 个体 更少",
    "R87": "sign negative positive reversal direction reverse inverted decrease crosses lower smaller minus subtraction crossed 正负 变号 正值 负值 反转 改变方向 方向 逆转 减小 下降 负号|zero order subtraction minus meaning reference magnitude baseline axis amplitude negative larger subtract difference indicate 零点 过零 相减 基准 参照 幅度 含义 刻度 意味 差值 坐标 表示 负数",
    "R88": "old earlier previous initial original concern objection discrepancy former 原来 原有 原先 原始 之前 早先 旧的 上次 质疑|replacement replaced changed revised analysis new definition metric switched address resolve objection dropped abandoned 更换 改用 替代 指标 定义 分析 换成 换了 新的 解决 取消",
    "R89": "effect difference improvement significant magnitude large gain benefit statistically reduction estimate size 差异 显著 效应 改善 提升 增益 幅度 多大 效果|practical matter meaningful clinically relevance important importance substantial real much matters 实际 临床 多大 意义 重要 影响 价值 用途 实践",
    "R90": "fixed same constant holding kept equal controlled varied identical changes variables varies temperature conditions 固定 不变 相同 一样 控制 保持 恒定 改变|factor other time distance temperature pressure variable varies conditions only comparison varying changed independent tested 温度 压力 距离 参数 因素 时间 变量 条件 只改 变化 其他",
    "R91": "stars star bold asterisk symbols exact printed boldface marks asterisks letters significance numbers 星号 星标 加粗 粗体 精确 数值 标记 符号 显著|adjusted raw correction significance rounded threshold criterion values indicate mean corrected actual replace numerical cutoff 校正 原始 判据 数字 表示 含义 根据 四舍五入 依据 阈值 实际",
    "R92": "promised previous response rebuttal added reply stated claimed said requested supposed 上轮 上次 回信 答复 已经 承诺 增加 补充 说过 声称|missing absent unable cannot locate find still remains omitted nowhere revised visible inaccessible 未见 没有 缺少 找不到 看不到 依然 仍然 没找到 仍未",
    "R93": "error uncertainty variability bars intervals whiskers deviation 误差 置信 离散 变异 区间 标准差 误差线|missing absent cannot hidden smaller covered obscured invisible dots visible symbols markers shown 看不到 遮挡 覆盖 挡住 太小 符号 被点 盖住 没有 缺少 消失",
    "R94": "balanced matching matched equal same balance comparable count per identical 配平 匹配 相同 平衡 一样 一致 数量 每人|trials events observations measurements visits records contributions repeats scans samples frequency sessions 观测 事件 次数 试次 记录 访视 测量 试验 重复 贡献",
    "R95": "percent percentages shares categories totals proportions fractions classes breakdown 占比 份额 比例 百分 类别 分类 各项|total sum add together remaining leftover missing exhaustive exclusive rounded overlap balance combined 加总 总和 加起 相加 加和 合计 剩下 加到 合起来 互斥 重叠 遗漏",
    "R96": "best leading strongest modern current benchmark competitors previous prior latest generation record state contemporary 最优 最佳 领先 先进 目前 旧版 上一代 同行 现有 最好|outperform superior compare comparison achieved simultaneously gains performance exceeds improvement alternative new system device increase 超越 优于 同时 性能 提升 对照 比较 比起 设备 器件 优势",
    "R97": "latest release updated version previous changed new revised patch build repository current files 新版 更新 发布 改版 版本 旧版 最新 代码 脚本|run rerun execute ran tested retested again try working code successfully example scripts reproduced passed 运行 重跑 执行 测过 跑过 试过 跑通 测试 成功 示例 通过",
    "R98": "removed deleted changed corrected replaced withdrawn softened dropped throughout gone revised claim terms references wording 编辑 去掉 删除 删去 删掉 移除 改成 全文 替换 声称 改掉|still appears remains found find occurrence mentioned present caption abstract body elsewhere search again uses 还有 依然 仍然 还在 仍有 摘要 图注 出现 保留 还写 找到",
}


def features(text):
    words = set()
    for unit in re.findall(r"[a-z]{3,}|[一-鿿]{2,}", key(text)):
        if unit[0] >= "一":
            words.update(pair for pair in (unit[i:i+2] for i in range(len(unit)-1))
                         if pair not in STOP_ZH and not set(pair).intersection("的了是吗呢请和与或有在为将把及该"))
        elif unit not in STOP:
            words.add(FORMS.get(unit, unit[:-1] if len(unit) > 4 and unit.endswith("s") and
                                not unit.endswith(("ss", "is", "us")) else unit))
    return words


@lru_cache(maxsize=4)
def public_index(records):
    docs, frequencies, examples = {}, Counter(), {}
    for code, en, zh, check_en, check_zh, action_en, action_zh, limit_en, limit_zh in records:
        for example in (en, zh):
            examples.setdefault(normalized_units(example), []).append((code, example))
        primary = features(en + " " + zh + " " + CUES.get(code, ""))
        secondary = features(check_en + " " + check_zh)
        rest = features(action_en + " " + action_zh + " " + limit_en + " " + limit_zh)
        terms = {t: 1.0 if t in primary else 0.78 if t in secondary else 0.52 for t in primary | secondary | rest}
        docs[code] = terms
        frequencies.update(terms.keys())
    idf = {t: math.log((len(docs) + 1) / (count + 0.5)) for t, count in frequencies.items()}
    return examples, {k: {t: v * idf[t] for t, v in doc.items()} for k, doc in docs.items()}


@lru_cache(maxsize=128)
def concept_sets(code):
    result = []
    for group in CONCEPTS.get(code, "").split("|"):
        tokens = group.split()
        result.append(({t for t in tokens if t.isascii()}, {t for t in tokens if not t.isascii()}))
    return result


def paired_terms(code, text, english, chinese):
    matches = [english.intersection(words) | ({t for t in han if t in text} if chinese else set())
               for words, han in concept_sets(code)]
    terms = set().union(*matches)
    # Do not use the same word (or a substring of it) for both concepts.
    distinct = sum(not any(t != other and t in other for other in terms) for t in terms)
    return distinct if distinct >= 2 and sum(bool(group) for group in matches) >= 2 else 0


def related_checks(rows, docs, text, threshold):
    words = features(text)
    if not words:
        return []
    matches = []
    english = set(re.findall(r"[a-z]+", text))
    chinese = bool(re.search("[一-鿿]", text))
    for row in rows:
        code = row["rule"]
        if code in ("R75", "R95") and not re.search(r"percent|百分|比例|占比|份额", text):
            continue
        if code in ("R75", "R95") and re.search(r"\b\d+ percent\b", text) and not re.search(
                r"\b(?:0|100) percent\b|percentage|proportion|百分|比例|占比|份额", text):
            continue
        if code == "R92" and not re.search(r"\b(?:not|never|cannot|missing|absent|yet|still|t)\b|未|没|不|仍|承诺", text):
            continue
        weights = docs[code]
        common = words.intersection(weights)
        pairs = paired_terms(code, text, english, chinese)
        if len(common) < 2 and not pairs:
            continue
        score = math.fsum(weights[t] for t in common)
        if pairs:
            score += min(9, 4 + pairs)
        if score >= threshold:
            matches.append((score, row))
    matches.sort(key=lambda pair: (-pair[0], pair[1]["rule"]))
    lang = "zh" if chinese else "en"
    return [dict(row, match_type="related", cues=[row["cue_" + lang]]) for score, row in matches[:3]
            if score >= 0.55 * matches[0][0]]


def related_parts(rows, docs, parts, threshold=5.6):
    """Keep topic combinations within one sentence. Never combine two different requests."""
    candidates = []
    seen = set()
    for part in parts:
        for item in related_checks(rows, docs, normalized_units(part), threshold):
            if item["rule"] not in seen:
                candidates.append(item)
                seen.add(item["rule"])
                if len(candidates) == 3:
                    return candidates
    return candidates


def check_comment(comment):
    if not isinstance(comment, str) or not comment.strip() or len(comment) > 12000 or "\0" in comment:
        raise ValueError("Supply a short comment, up to 12000 characters / 请提供一条意见，最多 12000 字符")


def limited_suggestions(hits, limit):
    """Retain a route to other checks supported by exactly the same cue set."""
    if limit <= 0:
        return []
    by_terms = {}
    for row in hits:
        terms = tuple(sorted(clean_phrase(c) for c in row["cues"]))
        by_terms.setdefault(terms, []).append(row["rule"])
    result = []
    for row in hits[:limit]:
        terms = tuple(sorted(clean_phrase(c) for c in row["cues"]))
        others = [code for code in by_terms[terms] if code != row["rule"]]
        result.append(dict(row, same_cues=others) if others else row)
    return result


def suggest_parts(rows, comment, limit=15):
    """Return all segments in order. The per-comment safety limit applies to each segment."""
    if not isinstance(comment, str) or not comment.strip() or "\0" in comment:
        raise ValueError("Supply readable comments / 请提供可读意见")
    rows = list(rows)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("Use a nonnegative limit / 请输入非负整数")
    # This is punctuation-based. Keep commas, decimals, numbered list prefixes and
    # abbreviations intact. Never output input spans, offsets or matched substrings.
    pieces = []
    start = 0
    for sep in re.finditer(r"[\r\n。？！!?;；\u2028\u2029]+|[.](?=[ \t]+[A-Z\u4e00-\u9fff])", comment):
        part = comment[start:sep.start()].strip()
        if sep[0] == "." and (re.fullmatch(r"[\d.]+|[a-zA-Z]", part)
                              or re.search(r"\b(?:e\.g|i\.e|et al|figs?|dr|prof|mr|ms|eqs?|ref|vs|no|suppl|p|pp|[a-z])$", part, re.I)):
            continue
        if clean_phrase(part):
            pieces.append(part)
        start = sep.end()
    if clean_phrase(comment[start:]):
        pieces.append(comment[start:])
    if not pieces:
        raise ValueError("Supply at least one segment / 请提供至少一个分段")
    result = []
    for index, part in enumerate(pieces, 1):
        hits = suggest(rows, part)
        result.append(dict(segment=index, rules=len(hits), matches=limited_suggestions(hits, limit)))
    return result


def suggest(rows, comment):
    """Return public questions only. Do not cache, save or echo the private comment."""
    check_comment(comment)
    rows = list(rows)
    records = tuple((r["rule"], r["cue_en"], r["cue_zh"], r["check_en"], r["check_zh"],
                     r["action_en"], r["action_zh"], r["limit_en"], r["limit_zh"]) for r in rows)
    examples, docs = public_index(records)
    # Keep a figure abbreviation inside its request, including explicit disclaimers.
    clean = re.sub(r"(?<![a-z0-9])fig(s?)\.\s*(?=[a-z]{0,2}\s*\d)", r"figure\1 ",
                   key(comment).replace("**", ""))
    # Keep lettered supplements together before sentence and disclaimer handling.
    clean = re.sub(r"(\bfigures? [a-z]{0,2}\d+)\.([a-z])\b", r"\1\2", clean)
    clean = DISCLAIMED.sub(" ", clean)
    units = normalized_units(clean)
    if not units or not rows:
        return []
    exact = dict(examples.get(units, ()))
    parts = [p for p in re.split(r"[!?。！？;\n；]+|[.](?!\d)", clean) if p.strip()]
    text = "\n".join(map(clean_phrase, parts))
    with_units = "\n".join(map(normalized_units, parts))
    # Preserve percent signs for range and total questions without treating a bare number as a percentage.
    # 仅对相对刻度和占比加总问题保留百分号，避免把裸数字当成百分比。
    hits = []
    for row in rows:
        rule = row["rule"]
        if rule in exact:
            hits.append(dict(row, match_type="example", cues=[exact[rule]]))
            continue
        haystack = with_units if rule in {"R75", "R95"} else text
        signals = {phrase for phrase, token, latin in public_phrases(rule)
                   if token in haystack and (latin is None or latin.search(haystack))}
        if not signals:
            signals = {label for pattern, label in REQUESTS.get(rule, ())
                       if any(re.search(pattern, part) for part in parts)}
        if signals:
            # Keep only the longest public cues when one contains another.
            phrases = sorted((s for s in signals if not any(s in t for t in signals if t != s)), key=lambda s: (-len(s), s))
            hits.append(dict(row, match_type="phrase", cues=phrases))
    if not hits:
        return related_parts(rows, docs, parts)
    # A generic cue embedded in a more specific one remains available. Within a
    # tie, prefer a rule that matched the more specific wording. Preserve order
    # for unrelated cues. / 同数时让具体表达优先，较短的相关提示仍保留。
    terms = {cue: clean_phrase(cue) for row in hits for cue in row["cues"]}
    nested = {c for c, short in terms.items()
              if any(short != long and short in long for long in terms.values())}
    ordered = sorted(hits, key=lambda r: (r["rule"] not in exact, -len(r["cues"]),
                                         sum(t in nested for t in r["cues"]), r["rule"]))
    if not exact and len(units) >= 25:
        seen = {r["rule"] for r in ordered}
        ordered.extend(r for r in related_parts(rows, docs, parts, 8.5) if r["rule"] not in seen)
    return ordered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discipline", action="append", default=[], help="Repeat to require all labels")
    parser.add_argument("--journal", default="")
    parser.add_argument("--article-type", default="")
    parser.add_argument("--study", default="", help="Substring of a supplied study description")
    parser.add_argument("--topic", choices=list("ABCDEFG"), default="")
    parser.add_argument("--issue", default="", help="One curated issue, for example D03.1")
    parser.add_argument("--strategy", default="", help="Exact English or Chinese action label, any round")
    parser.add_argument("--feedback", choices=("followup", "specific", "general", "related", "cross_reviewer", "unknown"),
                        default="", help="Type of first linked feedback, not an acceptance label")
    parser.add_argument("--unlabelled", action="store_true")
    parser.add_argument("--basis", choices=("manual", "source", "inferred", "provisional"), default="")
    parser.add_argument("--catalog", type=Path, help="Optional DOI metadata CSV. Treat as private.")
    parser.add_argument("--guidance", action="store_true", help="General decision rules only / 只查回应策略")
    parser.add_argument("--journal-guide", action="store_true", help="Two examples for a named journal / 目标刊问题举例")
    parser.add_argument("--format-guide", action="store_true", help="Article type questions only / 按文稿类型查核查重点")
    parser.add_argument("--rule", default="", help="Decision rule such as R01. Requires --guidance")
    parser.add_argument("--contains", default="", help="Substring in either language. Requires --guidance")
    parser.add_argument("--by-clause", action="store_true",
                        help="With --suggest only. Use a separate limit per segment. / 配合 --suggest 逐段提示")
    parser.add_argument("--suggest", action="store_true",
                        help="Read one private comment from standard input. Find public cues only. / 标准输入读取意见，查找公开提示词")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.journal_guide:
        if (not args.journal or args.limit is not None
                or any((args.format_guide, args.by_clause, args.suggest, args.catalog is not None, args.guidance,
                        args.issue, args.strategy, args.feedback, args.study, args.unlabelled, args.basis,
                        args.contains, args.rule, args.topic, args.discipline))):
            parser.error("Use --journal-guide with --journal and optionally --article-type / 期刊例证需要期刊全名，可加文稿类型")
        try:
            result = journal_guide(Path(__file__).resolve().parents[1] / "references",
                                   args.journal, args.article_type)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.limit is None:
        args.limit = 15
    if args.by_clause and not args.suggest:
        parser.error("Use --by-clause with --suggest / 分段检索须配合 --suggest")
    if args.format_guide and any((args.suggest, args.catalog is not None, args.guidance, args.issue,
                                  args.strategy, args.feedback, args.study, args.journal, args.unlabelled,
                                  args.basis, args.contains, args.rule, args.topic, args.discipline)):
        parser.error("Use --format-guide with --article-type and --limit only / 文稿指南仅接受文稿类型和数量")
    if args.suggest:
        if args.rule or args.contains:
            parser.error("Use --suggest alone or filter by topic or discipline / 提示词只能按主题或学科筛选")
        args.guidance = True
    if ((args.rule or args.contains) and not args.guidance or
            args.guidance and any((args.catalog, args.issue, args.strategy, args.feedback, args.study,
                                   args.journal, args.unlabelled, args.basis, args.article_type))):
        parser.error("Guidance accepts discipline, topic, rule, contains and limit only / 策略不支持论文条件")
    if args.limit < 0 or args.catalog and (args.topic or args.issue or args.strategy or args.feedback) or args.unlabelled and args.basis:
        parser.error("Invalid limit or filter combination / 请检查数量、主题与学科来源筛选条件")
    path = Path(__file__).resolve().parents[1] / "references" / "contexts.json"
    try:
        if args.format_guide:
            rules = read_guidance(path.with_name("patterns.md"))
            rows = for_format(read_formats(path.with_name("formats.md"), rules), args.article_type)
            print(json.dumps({"basis": "article type prompts", "scope":
                              "Verify the designation, decision and current official instructions. No journal policy inferred. / "
                              "先核文稿类型、决定信与适用的现行官方说明。类型提示不能代替刊规。",
                              "formats": len(rows), "matches": rows[:args.limit]}, ensure_ascii=False, indent=2))
            return
        if any(not disciplines(t) for t in args.discipline):
            parser.error("Use a named discipline / 请输入学科名")
        if args.guidance:
            rules = guidance(read_guidance(path.with_name("patterns.md")), args.discipline,
                             args.topic, args.rule, args.contains)
            if args.suggest:
                try:
                    comment = sys.stdin.read() if args.by_clause else sys.stdin.read(12001)
                except (UnicodeError, OSError):
                    parser.error("Cannot read the comment / 无法读取意见")
                if args.by_clause:
                    segments = suggest_parts(rules, comment, args.limit)
                    print(json.dumps({"basis": "public examples, phrases and related questions per segment", "scope":
                                      "Check all original requests, including unmatched segments. Punctuation can split or merge requests. / "
                                      "标点分段可能拆错或合并多项要求。回看全部原话，包括未匹配段。",
                                      "segments": segments}, ensure_ascii=False, indent=2))
                    return
                found = suggest(rules, comment)
                print(json.dumps({"basis": "public examples, phrases and related questions", "scope":
                                  "Check the original comment. These are possible questions only. No match does not rule out a concern. / "
                                  "词组只提示可能的核查方向。逐项复读原话，未命中也可能有要求。",
                                  "rules": len(found), "matches": limited_suggestions(found, args.limit)}, ensure_ascii=False, indent=2))
                return
            print(json.dumps({"basis": "general guidance", "scope":
                              "Illustrative contexts only. Verify the manuscript and any journal requirements. / "
                              "学科仅举例。须核对本稿证据与适用期刊要求。",
                              "rules": len(rules), "matches": rules[:args.limit]}, ensure_ascii=False, indent=2))
            return
        papers = read_catalog(args.catalog) if args.catalog else json.loads(path.read_text(encoding="utf-8"))
        found = select(papers, args.discipline, args.journal, args.article_type, args.topic,
                       args.study, args.unlabelled, args.basis, args.strategy, args.feedback, args.issue)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"basis": "catalog" if args.catalog else "provisional classification of public cases",
                      "scope": None if args.catalog else
                      "Strategies span rounds. Specific feedback may be critical. See sources.md by ID. / "
                      "策略可能跨轮，单项评价也可能有保留。按编号查 sources.md。",
                      "papers": len(found), "issues": None if args.catalog else sum(len(p["issues"]) for p in found),
                      "matches": found[:args.limit]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
