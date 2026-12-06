# 逐闸校验日志

环境：Windows 11（win32），Python 3.13.14（main, Jun 11 2026, 04:04:46）[MSC v.1944 64 bit (AMD64)]；脚本仅用 Python 标准库，无第三方依赖。

## 闸 1-5：计数、理由、来源、敏感词与图文一致性（G1 类型与注释 / G2 目标理由 / G3 来源计数 / G4 敏感词 / G5 图文一致）

命令：python tools/check_manifest.py

原始输出：
```
PASS G1a 类型数量 == 5 | 实际 5
PASS G1b 类型名与订单原文逐字一致 | 实际 ['联合办公', '产业园区', '商会与俱乐部', '创业孵化器', '知识社群']
PASS G1c 联合办公 四字段注释齐全 | 4/4
PASS G1c 产业园区 四字段注释齐全 | 4/4
PASS G1c 商会与俱乐部 四字段注释齐全 | 4/4
PASS G1c 创业孵化器 四字段注释齐全 | 4/4
PASS G1c 知识社群 四字段注释齐全 | 4/4
PASS G1d counts.point_count == 5
PASS G2a 目标理由 > 3 | 实际 4 条
PASS G2b 每条理由依据=来源编号或订单背景推导 | 4/4
PASS G2c counts.target_justifications == 4
PASS G2d 每条理由锚定订单背景点名机制 | 4/4
PASS G3a 去重来源 URL >= 5 | 实际 6 条
PASS G3b 每条来源含访问日期 | 全部含
PASS G3c counts.unique_source_urls 与 sources 一致
PASS G3d 来源表文件存在
PASS G3e 每条 URL 出现在来源表 | 6/6
PASS G3f 每条来源编号进来源表
PASS G4 敏感词扫描零命中（含扫描脚本自身） | 无命中
PASS G5a 图含全部 5 个类型名 | 5/5
PASS G5b 图中字段标签「主要价值」出现 5 次 | 实际 5
PASS G5b 图中字段标签「收费逻辑」出现 5 次 | 实际 5
PASS G5b 图中字段标签「会员粘性来源」出现 5 次 | 实际 5
PASS G5b 图中字段标签「局限」出现 5 次 | 实际 5
PASS G5c 图含目标位置与理由框标题
PASS G5d 图中目标理由编号 ①②③④ 各一次 | 实际 4
PASS G5e 图含双轴名
PASS G5f 跨档类型有权衡记录（商会与俱乐部、创业孵化器） | 实际 ['商会与俱乐部', '创业孵化器']
PASS G5g 图内含跨档权衡文字 | 权衡 2 处, 跨档 3 处
PASS G5h 图内坐标标注与 manifest 一致 | 5/5

RESULT: PASS (G1 5/4 注释齐全, G2 4 条理由, G3 6 条来源, G4 零命中, G5 图文一致)
```
退出码：0

## 来源链接可达性实测

命令：curl -s -o /dev/null -w "%{http_code}" -m 25 -L -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" <URL>（逐条执行）

原始输出（HTTP 状态码 + URL）：
```
200 https://www.most.gov.cn/xxgk/xinxifenlei/fdzdgknr/fgzc/gfxwj/gfxwj2018/201812/t20181229_144404.html
200 https://www.ndrc.gov.cn/xwdt/xwfb/201803/t20180302_954221.html
200 https://www.iimedia.cn/103762.html
200 https://report.iimedia.cn/repo156-0/46645.html
200 https://www.acfic.org.cn/
200 https://chinanpo.mca.gov.cn/
```

执行日期：2026-12-06（与 sources/sources.md 访问日期一致）

## 图文件核验

PNG 尺寸读取命令：python -c（struct.unpack 解析 PNG IHDR）

原始输出：
```
chart/positioning_chart.png 尺寸: 3120 x 2390 像素
```

SVG 解析命令：python -c（xml.etree.ElementTree 解析 chart/positioning_chart.svg）

原始输出：
```
chart/positioning_chart.svg XML 解析通过（well-formed）
```

