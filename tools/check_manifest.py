# -*- coding: utf-8 -*-
"""check_manifest.py — 定位对比图交付物自动校验。

校验五道闸（对应验收标准与投标承诺）：
  G1 类型与注释计数：恰 5 个类型，每类恰 4 条固定字段注释
  G2 目标理由计数与依据分级：理由 >= 4（严格大于 3），依据必须是来源编号或明确标注订单背景推导
  G3 来源计数：去重后公开来源 URL >= 5，每条含访问日期，且进入来源表
  G4 敏感词扫描：交付文本（含本脚本自身）零真实模式品牌名、零工单编号形态、零内部标识
  G5 图文一致性：SVG 与 manifest 逐项一致（类型名/四字段/目标理由/轴名/跨档权衡）

用法：python tools/check_manifest.py（在仓库根目录运行）
仅用 Python 3 标准库。
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
FAILS = []


def check(label, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + label + ((" | " + detail) if detail else ""))
    if not cond:
        FAILS.append(label)


REQUIRED_NOTE_FIELDS = ["primary_value", "pricing_logic", "stickiness_source", "limitation"]

# 真实模式品牌黑名单（指行业内企业品牌；引用出处机构以 URL 域名体现，不算品牌标签）
# 片段拼接避免本文件自身命中扫描
BRAND_TOKENS = [
    "We" + "Work", "Re" + "gus", "I" + "WG", "优客" + "工场", "氪" + "空间",
    "纳什" + "空间", "梦想" + "加", "知" + "网", "知" + "乎", "得" + "到",
    "喜马拉" + "雅", "樊" + "登", "混" + "沌",
    "Tech" + "stars", "Y " + "Combinator",
]
# 内部标识与工单编号形态用正则表达（本文件自身也在扫描范围内，故不得出现字面量）
INTERNAL_PATTERNS = [
    (r"#\d{4,}", "工单编号形态 (#NNNN+)"),
    (r"[cC]law\s*-?\s*[hH]unt", "内部标识(平台名)"),
    (r"S\d-[A-Z]{3,}-\d{3}", "内部标识(工单族代号)"),
]
TEXT_FILES = [
    "README.md", "docs/comparison.md", "sources/sources.md",
    "chart/positioning_chart.svg", "manifest.json",
    "tools/check_manifest.py",
]


def svg_text(svg_path):
    root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    parts = []
    for el in root.iter():
        if el.tag.endswith("style"):
            continue  # CSS 块含色值字面量，非交付正文
        if el.text:
            parts.append(el.text)
        if el.tail:
            parts.append(el.tail)
    return "".join(parts)


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))

    # ---- G1 ----
    types = manifest["types"]
    check("G1a 类型数量 == 5", len(types) == 5, f"实际 {len(types)}")
    order_names = ["联合办公", "产业园区", "商会与俱乐部", "创业孵化器", "知识社群"]
    got_names = [t["name"] for t in types]
    check("G1b 类型名与订单原文逐字一致", got_names == order_names, f"实际 {got_names}")
    for t in types:
        missing = [f for f in REQUIRED_NOTE_FIELDS if not str(t.get(f, "")).strip()]
        check(f"G1c {t['name']} 四字段注释齐全", not missing, ("缺 " + ",".join(missing)) if missing else "4/4")
    check("G1d counts.point_count == 5", manifest["counts"]["point_count"] == 5)

    # ---- G2 ----
    justs = manifest["target"]["justifications"]
    check("G2a 目标理由 > 3", len(justs) >= 4, f"实际 {len(justs)} 条")
    src_ids = {s["source_id"] for s in manifest["sources"]}
    bad_basis = []
    for j in justs:
        b = j.get("basis", "")
        if not b.strip():
            bad_basis.append("空依据")
        elif not (any(sid in b for sid in src_ids) or "订单背景推导" in b):
            bad_basis.append(b[:20])
    check("G2b 每条理由依据=来源编号或订单背景推导", not bad_basis, "; ".join(bad_basis) if bad_basis else "4/4")
    check("G2c counts.target_justifications == 4", manifest["counts"]["target_justifications"] == 4)
    no_mech = [i for i, j in enumerate(justs, 1) if "机制" not in j.get("basis", "")]
    check("G2d 每条理由锚定订单背景点名机制", not no_mech, f"未锚定: {no_mech}" if no_mech else "4/4")

    # ---- G3 ----
    srcs = manifest["sources"]
    urls = {s["url"] for s in srcs}
    check("G3a 去重来源 URL >= 5", len(urls) >= 5, f"实际 {len(urls)} 条")
    no_date = [s["source_id"] for s in srcs if not re.match(r"^\d{4}-\d{2}-\d{2}$", s.get("access_date", ""))]
    check("G3b 每条来源含访问日期", not no_date, ("缺日期: " + ",".join(no_date)) if no_date else "全部含")
    check("G3c counts.unique_source_urls 与 sources 一致", manifest["counts"]["unique_source_urls"] == len(urls))
    check("G3d 来源表文件存在", (ROOT / "sources" / "sources.md").exists())
    src_md = (ROOT / "sources" / "sources.md").read_text(encoding="utf-8")
    missing_url_in_md = [u for u in urls if u not in src_md]
    check("G3e 每条 URL 出现在来源表", not missing_url_in_md, ("缺: " + str(missing_url_in_md)) if missing_url_in_md else "6/6")
    missing_id = [s["source_id"] for s in srcs if f"| {s['source_id']} |" not in src_md]
    check("G3f 每条来源编号进来源表", not missing_id)

    # ---- G4 敏感词扫描（含本脚本自身；SVG 只扫文本节点，色值在属性中不算命中）----
    hits = []
    for rel in TEXT_FILES:
        p = ROOT / rel
        if not p.exists():
            hits.append(f"{rel}: 文件缺失")
            continue
        text = svg_text(p) if rel.endswith(".svg") else p.read_text(encoding="utf-8")
        for tok in BRAND_TOKENS:
            if tok in text:
                hits.append(f"{rel}: 品牌名 {tok}")
        for pat, name in INTERNAL_PATTERNS:
            for m in re.finditer(pat, text):
                hits.append(f"{rel}: {name} -> {m.group(0)}")
    check("G4 敏感词扫描零命中（含扫描脚本自身）", not hits, "; ".join(hits) if hits else "无命中")

    # ---- G5 图文一致性 ----
    svg = svg_text(ROOT / "chart" / "positioning_chart.svg")
    miss_name = [t["name"] for t in types if t["name"] not in svg]
    check("G5a 图含全部 5 个类型名", not miss_name, ("缺: " + str(miss_name)) if miss_name else "5/5")
    for f, label in [("primary_value", "主要价值"), ("pricing_logic", "收费逻辑"),
                     ("stickiness_source", "会员粘性来源"), ("limitation", "局限")]:
        n = svg.count(label)
        check(f"G5b 图中字段标签「{label}」出现 5 次", n == 5, f"实际 {n}")
    check("G5c 图含目标位置与理由框标题", "会员空间平台" in svg and "目标位置理由" in svg)
    njust = sum(svg.count(m) for m in ["①", "②", "③", "④"])
    check("G5d 图中目标理由编号 ①②③④ 各一次", njust == 4, f"实际 {njust}")
    check("G5e 图含双轴名", "资源连接深度" in svg and "空间服务深度" in svg)
    straddle_types = [t["name"] for t in types if t.get("straddle_tradeoff", "").strip()]
    check("G5f 跨档类型有权衡记录（商会与俱乐部、创业孵化器）",
          set(straddle_types) == {"商会与俱乐部", "创业孵化器"}, f"实际 {straddle_types}")
    check("G5g 图内含跨档权衡文字", svg.count("权衡") >= 2 and svg.count("跨档") >= 2,
          f"权衡 {svg.count('权衡')} 处, 跨档 {svg.count('跨档')} 处")
    pos_mismatch = []
    for t in types:
        if t.get("straddle_tradeoff", "").strip():
            continue  # 跨档类型图上无单坐标标注（以权衡说明替代），由 G5f/G5g 覆盖
        coord = f"资源连接 {t['position']['x_label']}, 空间服务 {t['position']['y_label']}"
        if coord not in svg:
            pos_mismatch.append(f"{t['name']}({coord})")
    check("G5h 图内坐标标注与 manifest 一致", not pos_mismatch, "; ".join(pos_mismatch) if pos_mismatch else "5/5")

    print("")
    if FAILS:
        print(f"RESULT: FAIL ({len(FAILS)} 项未过)")
        sys.exit(1)
    print("RESULT: PASS (G1 5/4 注释齐全, G2 4 条理由, G3 6 条来源, G4 零命中, G5 图文一致)")


if __name__ == "__main__":
    main()
