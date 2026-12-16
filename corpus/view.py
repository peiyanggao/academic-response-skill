"""Generate a local case explorer and comparison notes. / 导出本机案例浏览页和主题对照。"""
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from .disciplines import fields
from .store import atomic, encode


def key(doi, uid):
    return "e-" + hashlib.sha256(encode([doi, uid]).encode()).hexdigest()[:20]


def references(lib, out):
    paths = {}
    for k, digest, origin, rel in lib.db.execute("""SELECT DISTINCT d.doi,d.sha256,d.origin,d.path
                        FROM documents d JOIN papers p USING(doi) WHERE d.status='ok'
                        AND p.cohort='development' AND p.blocked=0 AND EXISTS
                        (SELECT 1 FROM issues i WHERE i.doi=d.doi) ORDER BY d.origin DESC,d.path"""):
        if (k, digest) in paths or Path(rel).suffix.lower() not in (".pdf", ".txt"):
            continue
        try:
            path = lib.path_for(origin, rel)
            link = quote(Path(os.path.relpath(path, out)).as_posix(), safe="/")
        except ValueError:
            continue
        paths[k, digest] = link
    return paths


def records(lib, links):
    labels = fields(lib.db)
    query = """SELECT i.*, p.title AS article,p.journal,p.article_type,p.study,p.published
               FROM current_issues i JOIN papers p USING(doi) ORDER BY i.topic,i.doi,i.id"""
    for row in lib.db.execute(query):
        obj = json.loads(row["payload"])
        events = []
        for e in obj["events"]:
            link = links.get((row["doi"], e["sha256"]), "")
            if link.lower().endswith(".pdf"):
                link += "#page=" + str(e["pages"]).split("-")[0]
            events.append(dict(kind=e["kind"], speaker=e["speaker"], version=e.get("round", ""),
                               label=e.get("assessment", ""), summary=e.get("summary", ""),
                               partial=e.get("partial", False), pages=e["pages"], role=e["role"], phrase=e["phrase"],
                               link=link))
        result = {k: row[k] for k in ("doi", "id", "topic", "actor", "feedback", "article", "journal", "study", "published")}
        result.update(labels[row["doi"]])
        result.update({k: obj[k] for k in ("title", "claim", "first_check", "possible_concern", "remaining", "strategies")})
        result.update(key=key(row["doi"], row["id"]), events=events,
                      article_type="Article" if row["article_type"] == "Articles" else row["article_type"])
        yield result


def synthesis(out, topics, feedback, stats, samples, strategies, esc):
    lines = ["# 同一个问题，作者有哪些处理方式", "",
             "[在本机逐条筛选](cases.html) · [查看全库范围](overview.md) · [分组数据](patterns.csv)", "",
             "每个主题最多选两篇不同论文，优先选有同一人追问或直接评价的记录，再按 DOI 和争议编号排序。"
             "下文把审稿人明确提出的事项、维护者推测的顾虑、作者实际的回应分开列出。"
             "策略按涵盖该策略的论文数排序，同一篇只计一次，允许一篇包含多种策略。", "",
             "个案经过筛选，不能代表期刊偏好。后续评价可能针对整轮，缺失的评价保留未知。"
             "找到发表版中的文字也无法证明它是在哪一轮修订的。"]
    for tag, topic in topics.items():
        s = Counter(stats["topics"][tag])
        count = sum(s[k] for k in feedback)
        if not count:
            continue
        lines += ["", "## " + tag + "　" + topic, "",
                  f"{s['papers']} 篇论文中有 {count} 条争议，其中 {s['followup']} 条被继续追问，"
                  f"{s['specific']} 条得到单项评价，{s['unknown']} 条未找到对应反馈。"]
        modes = sorted(strategies[tag].items(), key=lambda t: (-len(t[1]), t[0]))[:3]
        if modes:
            lines += ["", "这些案例中较常见的做法有" + "、".join(esc(k) + f"（{len(v)} 篇）" for k, v in modes) + "。"]
        chosen = set()
        for record in samples[tag]:
            if record["doi"] in chosen or len(chosen) == 2:
                continue
            chosen.add(record["doi"])
            events = record["events"]
            who = esc(events[0]["speaker"])
            title = esc(record["id"]) + "　" + esc(record["title"])
            summary = lambda e: esc(e["summary"]) + "（第 " + str(e["pages"]) + " 页）"
            lines += ["", f"### [{title}](cases.html#{record['key']})", "",
                      esc(record["journal"] or "未知期刊") + " · " + esc(record["article_type"] or "未知类型") +
                      " · " + esc(record["doi"]), "",
                      f"- **{who} 的要求**　" + summary(events[0]),
                      "- **可能的顾虑**　" + esc(record["possible_concern"]),
                      "- **先核对**　" + esc(record["first_check"])]
            if len(events) < 2 or events[1]["kind"] != "response":
                lines.append("- **当次回复**　未定位到回复。")
            for e in events[1:]:
                if e["kind"] == "publication":
                    continue
                label = ("作者回复" if e["kind"] == "response" else
                         esc(e["speaker"]) + " · " + feedback[e["label"]])
                lines.append(f"- **{label}**　" + summary(e))
            if record["feedback"] == "unknown":
                lines.append("- **后续评价**　未匹配到对应反馈。")
            lines.append("- **仍需注意**　" + esc(record["remaining"]))
    with atomic(out / "synthesis.md") as stream:
        stream.write("\n".join(lines) + "\n")


def write_views(lib, out, stats, topics, feedback, esc):
    """Stream the case data and keep at most a few examples per topic. / 流式输出，只保留少数对照案例。"""
    links = references(lib, out)
    samples = defaultdict(list)
    strategies = defaultdict(lambda: defaultdict(set))
    tiers = {"followup": 0, "specific": 1, "related": 2, "cross_reviewer": 3, "general": 4, "unknown": 5}
    head, tail = PAGE.split("/*CASE_DATA*/")
    with atomic(out / "cases.html") as stream:
        stream.write(head)
        stream.write('{"topics":' + encode(topics) + ',"feedback":' + encode(feedback) + ',"items":[')
        for i, record in enumerate(records(lib, links)):
            if i:
                stream.write(",\n")
            stream.write(encode(record).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))
            group = samples[record["topic"]]
            for strategy in record["strategies"]:
                strategies[record["topic"]][strategy].add(record["doi"])
            group.append(record)
            group.sort(key=lambda r: (tiers[r["feedback"]], r["doi"], r["id"]))
            seen, limited, used = set(), [], Counter()
            for row in group:
                if row["doi"] not in seen and used[row["feedback"]] < 2:
                    seen.add(row["doi"])
                    used[row["feedback"]] += 1
                    limited.append(row)
            group[:] = limited
        stream.write("]}")
        stream.write(tail)
    for group in samples.values():
        if group:
            first = group[0]["feedback"]
            group[1:] = sorted(group[1:], key=lambda r: (r["feedback"] == first, tiers[r["feedback"]]))
    synthesis(out, topics, feedback, stats, samples, strategies, esc)


PAGE = r'''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>审稿争议对照 · Academic Response</title>
<style>
:root{--ink:#182c30;--mute:#516669;--line:#cbd7d4;--paper:#fff;--teal:#00695e;--dim:#e1f2ee;--rust:#984618}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:#f4f6f4;font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1450px;margin:auto;padding:28px 4vw 48px}a{color:var(--teal);text-underline-offset:3px}button,input,select{font:inherit;color:inherit;background:white;border:1px solid #b9cbc7;border-radius:6px;min-height:40px;max-width:100%;padding:6px 11px}button{cursor:pointer}button:hover{background:var(--dim)}:focus-visible{outline:3px solid #cf7922;outline-offset:2px}h1,h2,h3,p{margin:0}h1,h2{line-height:1.35;letter-spacing:.005em;font-family:Georgia,"Songti SC","SimSun",serif}h1{font-size:clamp(28px,3vw,38px)}h2{font-size:24px}h3{font-size:15px}header,.filters,.bar,.meta,.nav,.facts{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header,.bar,.nav{justify-content:space-between}header{border-top:3px solid var(--ink);padding-top:17px}small,.minor,footer,label{font-size:13px;color:var(--mute)}.kicker{font-size:11px;font-weight:650;letter-spacing:.16em;color:var(--teal);margin-bottom:5px}
.filters{align-items:end;margin:23px 0 12px;gap:10px}.filters label{flex:1;min-width:115px}.filters label:first-child{flex:1.7;min-width:230px}input,select{display:block;width:100%;font-size:14px;margin-top:3px}#clear{color:var(--teal);font-size:14px}.facts{gap:22px;margin:16px 0;color:var(--mute);font-size:14px}.facts b{font:600 23px Georgia,serif;color:var(--ink);margin-right:5px;font-variant-numeric:tabular-nums}
.layout{display:grid;grid-template-columns:minmax(270px,31%) minmax(0,1fr);gap:18px;align-items:start}aside,article{border-radius:10px;border:1px solid var(--line);background:var(--paper);min-width:0;overflow-wrap:anywhere}
aside{position:sticky;top:12px;overflow:hidden}.bar,.nav{padding:12px 16px}.bar{border-bottom:1px solid var(--line)}.nav{border-top:1px solid var(--line);gap:5px}.nav button,.back{min-height:33px;font-size:13px}button:disabled{color:#788b8f;cursor:default;background:#f4f6f4}#list{max-height:calc(100vh - 170px);overflow:auto}#list button{border:0;border-radius:0;border-bottom:1px solid #e2e9e7;width:100%;text-align:left;padding:13px 16px;display:block;overflow-wrap:anywhere}#list button:last-child{border-bottom:0}#list button[aria-pressed=true]{box-shadow:inset 4px 0 0 var(--teal);background:var(--dim)}#list button b{font-size:15px;display:block;margin:2px 0 3px}#list small{display:block;font-size:12px;line-height:1.5}#detail{padding:clamp(18px,3vw,34px);scroll-margin:15px}#detail h2{margin:9px 0}.meta{font-size:13px;color:var(--mute);gap:8px}.badge{background:var(--dim);padding:2px 8px;border-radius:4px;color:#045949;font-weight:600}.warn{color:var(--rust);background:#fff0dc}.title{font:italic 15px/1.5 Georgia,"Songti SC",serif;margin:8px 0;color:var(--mute)}
.block{margin:22px 0}.block h3{color:var(--teal);margin:0 0 5px}.block p{margin:0 0 13px}.callout{background:#f2f7f5;border:1px solid #d8e7e1;border-radius:8px;padding:16px 18px;margin:18px 0 24px}.callout p:last-child{margin:0}.trail{border-top:1px solid var(--line);padding:20px 0 0}.trail h3{margin-bottom:12px}.step{position:relative;border-left:2px solid #dce6e4;margin-left:6px;padding:0 0 18px 19px}.step:before{content:"";width:10px;height:10px;position:absolute;left:-6px;top:7px;border-radius:50%;background:#487a75;box-shadow:0 0 0 3px white}.step.follow:before{background:#bb622b}.step strong{display:block;font-size:14px;color:var(--teal);margin-bottom:3px}.step.follow strong{color:var(--rust)}.step:last-child{border-color:transparent;padding-bottom:0}.step small{display:block;margin-top:6px}code{font:12px/1.55 ui-monospace,monospace;color:var(--mute);padding:3px 6px;background:#f3f5f4;border-radius:3px;white-space:pre-wrap;overflow-wrap:anywhere}.back{display:none}footer{border-top:1px solid var(--line);margin-top:24px;padding:15px 0}#empty{padding:20px}.tip{flex:1;min-width:200px;text-align:right}
@media(max-width:860px){main{padding:18px 16px}.layout{grid-template-columns:1fr}aside{position:static}#list{max-height:276px}.filters label{min-width:135px;flex:1 1 135px}.filters label:first-child{flex:1 1 100%}.back{display:block;margin-top:18px}.tip{flex-basis:100%;text-align:left}.facts{gap:9px 15px}.facts b{font-size:19px}.filters{margin-top:15px}}
@media print{body{background:white}main{padding:0}.layout{display:block}aside,.filters,.back,.facts,header .minor,button{display:none!important}#detail{padding:12px 0;border:none}.step,.block{break-inside:avoid}}
</style></head>
<body><main>
<header><div><div class="kicker">ACADEMIC RESPONSE &nbsp; / &nbsp; 本地案例库</div><h1>审稿争议对照</h1></div>
<div class="minor">只显示已复核的开发案例　·　<a href="synthesis.md">按主题阅读</a>　·　<a href="overview.md">核对语料范围</a></div></header>
<div class="filters">
<label>搜索案例或关键词<input type="search" id="search" placeholder="例如 分母、外部验证、论文 DOI" autocomplete="off"></label>
<label>学科<select id="discipline"></select></label><label>期刊<select id="journal"></select></label>
<label>文章类型<select id="article_type"></select></label><label>研究设计<select id="study"></select></label>
<label>争议主题<select id="topic"></select></label><label>首次后续反馈<select id="feedback"></select></label>
<label>回应策略<select id="strategy"></select></label><button id="clear">清空筛选</button></div>
<div class="facts" id="facts" aria-live="polite"></div>
<div class="layout"><aside id="side"><div class="bar"><strong>争议列表</strong><small id="range"></small></div>
<div id="list"></div><div class="nav"><button id="prev">上一页</button><small id="progress"></small><button id="next">下一页</button></div></aside>
<article id="detail" tabindex="-1"></article></div>
<footer>统计按 DOI 去重。一篇论文可包含多项争议。样本经过筛选，无法据此推断期刊政策或回复成功率。直接评价也可能保留疑虑，整轮认可和未再提及均不足以说明某一项已经解决。</footer>
</main>
<script type="application/json" id="data">/*CASE_DATA*/</script>
<script>
"use strict";
const $=id=>document.getElementById(id),data=JSON.parse($("data").textContent),all=data.items;
$("data").remove();
const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(cls)n.className=cls;n.textContent=text;parent.append(n);return n};
const names={publication:"正文",author_response:"作者信",peer_review:"审稿文件",decision_letter:"编辑信"};
const kinds={comment:"原意见",response:"作者回复",feedback:"后续评价",publication:"发表版核对"};
const filters=["discipline","journal","article_type","study","topic","feedback","strategy"];
const basis={manual:"人工确认",inferred:"模型推断",provisional:"试标",source:"来源自带",unlabelled:"未标注"};
const options=(x,id)=>id==="strategy"?x.strategies:id==="discipline"?x.disciplines:[x[id]];
for(const x of all){x.journal=x.journal||"未知期刊";x.article_type=x.article_type||"未知类型";
 if(!x.disciplines.length)x.disciplines=["未标注"];if(!x.study)x.study="未注明研究设计";
 x.terms=[x.title,x.id,x.doi,x.article,x.study,x.journal,...x.disciplines,basis[x.discipline_basis],x.claim,x.possible_concern,x.first_check,x.remaining,x.actor,...x.strategies,...x.events.flatMap(e=>[e.summary,e.phrase])].join(" ").toLowerCase()}
for(const id of filters){
 const values=new Set(all.flatMap(x=>options(x,id))),sel=$(id);
 sel.add(new Option("全部",""));
 for(const v of Array.from(values).sort((a,b)=>a.localeCompare(b,"zh-CN"))){
 const title=id==="topic"?v+" · "+data.topics[v]:id==="feedback"?data.feedback[v]:v;sel.add(new Option(title,v))}
 sel.onchange=filter
}
let visible=[],selected="",page=0;
const size=12;
function show(x,move){
 const area=$("detail");area.replaceChildren();selected=x?x.key:"";
 if(!x){add(area,"h2","没有匹配的争议");add(area,"p",all.length?"试试减少筛选条件，或换一个关键词。":"待复核材料不会显示在此页。请先查看语料清单。");return}
 const meta=add(area,"div","","meta");add(meta,"span",x.id,"badge");add(meta,"span",data.topics[x.topic]);
 add(meta,"span",data.feedback[x.feedback],x.feedback==="followup"?"badge warn":"badge");
 add(area,"h2",x.title);add(area,"div",[x.journal,x.article_type,x.published.slice(0,4),x.doi].filter(Boolean).join(" · "),"minor");
 add(area,"div","学科　"+x.disciplines.join("、")+(x.discipline_basis==="unlabelled"?"":"（"+basis[x.discipline_basis]+"）"),"minor");
 add(area,"div",x.article,"title");if(x.study)add(area,"div",x.study,"minor");
 const note=add(area,"section","","block callout");
 for(const [field,label] of [["claim","这项意见涉及的判断"],["possible_concern","可能的顾虑 · 维护者解读"],["first_check","建议先核对"]]){
   add(note,"h3",label);add(note,"p",x[field])}
 const trail=add(area,"section","","trail");add(trail,"h3","逐轮记录 · 据原文转述");
 let replies=0;
 for(const e of x.events){
   const step=add(trail,"div","",e.label==="followup"?"step follow":"step");
   let label=kinds[e.kind];
   if(e.kind==="response"&&++replies>1)label="作者再答";
   if(e.label)label=data.feedback[e.label];
   const actor=["author","paper"].includes(e.speaker)?"":e.speaker;
   add(step,"strong",[label,actor,e.version,e.partial?"部分核实":""].filter(Boolean).join(" · "));
   add(step,"div",e.summary||"补充定位，见上一条核对。");
   const ref=add(step,"small","");
   const title=names[e.role]+" 第 "+e.pages+" 页";
   if(e.link){const a=add(ref,"a",title);a.href=e.link;a.target="_blank";a.rel="noopener noreferrer"}else add(ref,"span",title);
   add(ref,"span","　检索 ");add(ref,"code",e.phrase);
 }
 if(x.feedback==="unknown")add(area,"p",replies?"没有匹配到这条回复的后续评价。":"没有匹配到作者回复及后续评价。","minor");
 const limits=add(area,"section","","block");
 if(x.strategies.length){add(limits,"h3","回应策略 · 跨轮整理");add(limits,"p",x.strategies.join("、"))}
 add(limits,"h3","仍需注意");add(limits,"p",x.remaining);
 const back=add(area,"button","返回争议列表","back");back.onclick=()=>$("side").scrollIntoView();
 for(const b of $("list").children)b.setAttribute("aria-pressed",String(b.dataset.key===selected));
 if(move){location.hash=x.key;area.focus({preventScroll:true});if(matchMedia("(max-width:860px)").matches||area.getBoundingClientRect().top<0)area.scrollIntoView()}
}
function render(preferred){
 const list=$("list"),first=page*size,part=visible.slice(first,first+size);list.replaceChildren();
 $("range").textContent=visible.length?(first+1)+"–"+(first+part.length)+" / "+visible.length:"0";
 $("progress").textContent=visible.length?(page+1)+" / "+Math.ceil(visible.length/size):"无结果";
 $("prev").disabled=page<=0;$("next").disabled=first+size>=visible.length;
 for(const x of part){
  const b=add(list,"button","");b.dataset.key=x.key;add(b,"small",x.id+" · "+data.topics[x.topic]);
  add(b,"b",x.title);add(b,"small",x.journal+" · "+data.feedback[x.feedback]);b.onclick=()=>show(x,true)
 }
 if(!part.length)add(list,"p","无匹配记录","minor").id="empty";
 list.scrollTop=0;show(part.find(x=>x.key===preferred)||part[0],false)
}
function filter(){
 const terms=$("search").value.trim().toLowerCase().split(/\s+/);
 const chosen=filters.map(id=>[id,$(id).value]).filter(a=>a[1]);
 visible=all.filter(x=>chosen.every(([k,v])=>options(x,k).includes(v))&&terms.every(t=>x.terms.includes(t)));
 const facts=$("facts");facts.replaceChildren();
 for(const [label,n] of [["篇论文",new Set(visible.map(x=>x.doi)).size],["条争议",visible.length],["条继续追问",visible.filter(x=>x.feedback==="followup").length],["条直接评价",visible.filter(x=>x.feedback==="specific").length]]){
  const cell=add(facts,"span","");add(cell,"b",n.toLocaleString("zh-CN"));add(cell,"span",label)}
 add(facts,"div","数字随筛选更新，点击案例查看原页。","tip minor");
 page=0;render("")
}
function locate(){
 const key=location.hash.slice(1),at=visible.findIndex(x=>x.key===key);
 if(at>=0&&key!==selected){page=Math.floor(at/size);render(key);if(matchMedia("(max-width:860px)").matches)$("detail").scrollIntoView()}
}
$("prev").onclick=()=>{page--;render("")};$("next").onclick=()=>{page++;render("")};
$("search").oninput=filter;$("clear").onclick=()=>{for(const k of filters)$(k).value="";$("search").value="";filter()};
window.addEventListener("hashchange",locate);filter();locate();
</script></body></html>'''
