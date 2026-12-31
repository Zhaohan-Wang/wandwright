# 用配方重组一根魔杖

在技能目录运行以下命令。输出是新的造型 JSON，可以继续渲染、切片和制页。脚本只用 Python 标准库和技能内的模块。已有文件不会被覆盖。

## 还原网页下载的配方

```bash
python3 -B scripts/remix.py --recipe 配方.json 造型.json --check --model A1
```

`--recipe` 可简写为 `-r`。配方只需指定底稿，例如 `{"base":"21"}`。下面的例子沿用 01 的握柄，换上 02 的杖身，让浅金色只进入盘面刻槽和肩部隆起。

```json
{
  "base": "01",
  "shaft": "02",
  "paint": {"style": "structure", "features": ["layer:1", "node:14"], "width": 0.52},
  "colors": ["#112233", "#CCA988"],
  "length": 298.45,
  "grip": 1,
  "bend": 0,
  "curve": "straight",
  "section": "round",
  "crest": 1
}
```

还可以指定下文的 `carve` 修改实体雕刻。这十一项是配方允许的全部字段。除 `base` 外均可省略。`base` 和 `shaft` 只接受 `"01"` 到 `"54"` 的两位字符串，到技能内的 `references/collection` 读取。配方内不接受文件路径、重复字段、空值或额外指令。使用配方时只可同时指定输出位置、`--check` 和 `--model`。还原后如要手调，再把完整造型 JSON 用作底稿。

## 换杖身后，按实体重新选择分色部位

```bash
python3 -B scripts/remix.py 21 造型.json --shaft 25 --feature node:5+8+11 --feature layer:1 --width 0.37 --colors 29 --grip 1.03 --length 298.45 --check --model A1
python3 -B scripts/remix.py 造型.json 第二稿.json --feature node:5+8+11 --width 0.51 --check --model A1
python3 -B scripts/remix.py 41 饰冠稿.json --shaft 43 --finial antler --crest 1.03 --feature graft --feature crown --check --model A1
```

第一条用 21 的尾印和握柄、25 的杖身与 29 的耗材颜色。沿曲竹的三处膨节和两道浅槽分色。第二条保留三处膨节的辅色，扩大到节点两侧，浅槽改回主色。第三条更换接枝饰冠，沿鹿角接边和肩上凸纹分色。

普通命令行模式的底稿、`--shaft` 和 `--colors` 均可指定款号或本地完整设计文件。颜色可直接填写，例如 `--colors '#35271E' '#CA945C'`。分色必须选择本件上真实存在的结构。不要将款号、其他造型文件或独立图案传给 `--paint`。

- **01 至 40** 是自由放样。两份设计在全长的 43% 至 50% 之间平滑过渡，插值半径、截面指数、旋转和轴偏移。原握柄的雕刻延伸到 47%，新杖身的雕刻从 46% 起接入。保留原有螺距，截面超过 48 个时优先精简对外形影响最小的点。拼接后雕刻超过 12 层时，先按[放样方法](compose.md)精简图层。
- **41 至 54** 使用原生握柄和接枝饰冠。换杖身时保留握柄的雕刻风格和饰冠。两个类型都会从杖身取弯曲方式、弯曲量、截面、纹样延伸比例、旋转圈数及尖端直径。不能把自由放样直接拼接到原生握柄。两类都可以借用其他款的颜色。分色使用各自的结构。

## 可调范围

| 选项 | 含义与范围 |
| --- | --- |
| `--length` | 全长 250 至 330 毫米。缩短时必要的最小调整会把杖肩往杖尖方向移，保留至少 40 毫米的握柄分界间距。若空间仍不足，增加长度或缩短原稿的 `crown`。 |
| `--grip` | 握柄粗细乘数 0.85 至 1.15。多次修改后的 `grip_scale` 也须在此范围内。仅调整第一处分界后 14.5 毫米到第二处分界前 4 毫米的掌心段，尾印和三个接口保持原样。 |
| `--curve`、`--bend` | 取 `straight`、`arc`、`wave`、`crook` 或 `helix`。弯曲量为 0 至 10 毫米。直线须为 0，其余曲线须大于 0。单独指定正值时，直线转成弧线。单独指定 0 时恢复直线。切换到曲线且缺少原弯曲量时取 3 毫米。弯曲叠加在放样原有中线上。 |
| `--section` | 可选 `round`、`triad`、`diamond`、`nodes` 或 `reed`。仅影响杖身的截面变化。 |
| `--crest`、`--finial` | 接枝饰冠比例为 0.85 至 1.15。仅原生握柄可以换饰冠，安装时关闭尾孔。选 `native` 取消接枝。其他名称可运行 `python3 scripts/remix.py --help` 查阅。 |
| `--relief` | 浮雕乘数 0.5 至 1.5。自由放样各层最终高度须在 −2.2 至 2.2 毫米内，原生浮雕最终参数为 0.25 至 1.25。此项和 `--finial` 仅供普通命令行与 Python 使用。 |

## 调整分色

| 参数 | 用法 |
| --- | --- |
| `--feature` | 指定一项，可再传一次指定第二项。传入后替换原有部位列表。只调 `--width` 时保留原有部位。可选值见[结构对照表](fabrication.md)。 |
| `--width` | 0.10–0.95，未指定时沿用底稿，缺省 0.56。调大时降低浮雕取色的深度阈值，节点色也会向两侧扩大。完整接枝、端印和孔内壁按构造边界取色。 |
| `--colors` | 两到三个不同的六位色值。双色时两项共用辅色。三色必须选两项，依次给它们分配第二色和第三色，检查两项均有可打印的色面。 |
| `--paint` | 选 `structure` 时按本件结构着色，指定 `--feature` 即可进入此模式。需要沿实体接缝分色时选 `rings`，斜接用 `slant`。接缝模式不能传 `--feature` 或 `--width`，切换后按[分件工艺](joinery.md)重新检查轮廓。 |

**按最后一次建模的结构取色。** 换杖身会截短、拼接浮雕层，有时还会精简截面表。`layer:1` 总是指最终 `loft.layers` 中第二层，`node:14` 则是最终 `loft.stations` 第十五行对应的局部膨起。先确认序号仍指向原先的纹路或节点。若雕刻已删去、孔已封闭、尾饰已换回实心，重新选部位。不要用固定位置的图案代替。

想让色纹多出一股，改对应雕刻的股数。想让饰色转向，改真实棱线的扭转或截面转角。改完后重建网格，在同一视角下切换素色与双色，核对高光、刻槽、接边和色界能否对应。复做用户明确提供的旧配方时才保留其原有独立图案。只有款号时以当前目录里的版本为准。

## Python 调用

在 `scripts` 可导入的环境下运行。普通接口接收底稿和供体字典，`paint` 仅接收分色对象，`colors` 接收色值列表。没有改动时返回与原输入相等的独立副本，保留原稿中省略的默认字段。

```python
from remix import from_recipe, load_design, remix, verify_design

original = from_recipe({"base": "21"})
design = remix(original, shaft=load_design("25"),
               paint={"style":"structure", "features":["node:5+8+11","layer:1"], "width":0.37},
               colors=load_design("29")["colors"],
               length=298.45, grip=1.03)
report = verify_design(design, model="A1")
```

`--check` 会实际生成网格，核对打印空间、闭合、退化面、用色和首层接触，检查通过后才写新文件。检查空间用的 `--model` 默认 P1S，可选 A1、X1C、H2C。它不替访客预选打印机。输出仍须按[本地制作](run.md)重新渲染、检查非相邻面自交、生成对应工程并逐台切片。

## 同时修改雕刻与它的分色

把 08 号的五根窗柱改成八根，在同一层上转四分之一圈。颜色仍沿着这八根立体窗柱走。这里的圈数、朝向、深度和重复数会改变实体网格，导出前重新切片。

```bash
python3 -B scripts/remix.py 08 八柱.json --layer 0 --count 8 --turns 0.25 --depth 1.1 --feature layer:0 --check --model A1
```

等价的简短配方可直接交给 make_recipe.py。

```json
{"base":"08","carve":{"layer":0,"count":8,"turns":0.25,"depth":1.1},"paint":{"style":"structure","features":["layer:0"],"width":0.71}}
```

只适用于自由放样。换杖身后按拼合稿的 `loft.layers` 从零数起。`count` 为 1–16 的整数，`turns` 为 −6 至 6 圈，`phase` 为 −360 至 360 度，`depth` 在 −2.2 至 2.2 毫米内，正值凸雕，负值下切。被选中的层不能零深度。先看实物尺寸下相邻凸纹是否分开，再确认切片里还能辨认每条色边。
