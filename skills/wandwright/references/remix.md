# 用配方重组一根魔杖

在技能目录运行以下命令。输出是新的造型 JSON，可以继续渲染、切片和制页。脚本只用 Python 标准库和技能内的模块。已有文件不会被覆盖。

## 还原网页下载的配方

```bash
python3 -B scripts/remix.py --recipe 配方.json 造型.json --check --model A1
```

`--recipe` 可简写为 `-r`。配方只需指定底稿，例如 `{"base":"21"}`。下面的例子沿用 01 的握柄，换上 02 的杖身，再让五片浅金色花瓣从蓝黑色握柄上展开。

```json
{
  "base": "01",
  "shaft": "02",
  "paint": {"style": "petal", "start": 0.04, "stop": 0.26, "repeat": 5},
  "colors": ["#112233", "#CCA988"],
  "length": 298.45,
  "grip": 1,
  "bend": 0,
  "curve": "straight",
  "section": "round",
  "crest": 1
}
```

以上十项是配方允许的全部字段。除 `base` 外均可省略。`base` 和 `shaft` 只接受 `"01"` 到 `"54"` 的两位字符串，到技能内的 `references/collection` 读取。配方内不接受文件路径、重复字段、空值或额外指令。使用配方时只可同时指定输出位置、`--check` 和 `--model`。还原后如要手调，再把完整造型 JSON 用作底稿。

## 从四根杖各取一个部分

```bash
python3 -B scripts/remix.py 21 造型.json --shaft 25 --paint 27 --colors 29 --grip 1.03 --length 298.45 --check
python3 -B scripts/remix.py 造型.json 第二稿.json --paint vine --start 0.07 --stop 0.38 --repeat 5 --turns 0.32 --check
python3 -B scripts/remix.py 41 饰冠稿.json --shaft 43 --finial antler --crest 1.03 --check --model A1
```

第一条用 21 的尾印和握柄、25 的杖身、27 的分色图案与 29 的耗材颜色。第二条直接读取第一条的输出。第三条演示更换接枝饰冠。普通命令行模式的底稿、`--shaft`、`--paint` 和 `--colors` 均可指定款号或本地完整设计文件。分色还可指定样式名，颜色可直接填写，例如 `--colors '#35271E' '#CA945C'`。

- **01 至 40** 是自由放样。两份设计在全长的 43% 至 50% 之间平滑过渡，插值半径、截面指数、旋转和轴偏移。原握柄的雕刻延伸到 47%，新杖身的雕刻从 46% 起接入。保留原有螺距，截面超过 48 个时优先精简对外形影响最小的点。拼接后雕刻超过 12 层时，先按[放样方法](compose.md)精简图层。
- **41 至 54** 使用原生握柄和接枝饰冠。换杖身时保留握柄的雕刻风格和饰冠。两个类型都会从杖身取弯曲方式、弯曲量、截面、纹样延伸比例、旋转圈数及尖端直径。不能把自由放样直接拼接到原生握柄。分色和颜色可以跨类型选取。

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

`--paint` 直接填样式名时按该样式的默认值起步。只传位置或密度时沿用底稿图案。配方里的参数写在 `paint` 对象内，去掉命令行的双短横线。

- 表面涂色有 `cuff`、`petal`、`wave`、`flame`、`key`、`vine`、`flute`、`braid`、`lattice`、`pearl`、`scale`、`arches`、`star`、`leaf`、`crown`、`seal`。这些样式适合带 AMS 的整杖。
- `rings` 和 `slant` 按三处接缝分色。两者只接受 `style`，需要分件时另按[分色榫接](joinery.md)验证。切换到接缝分色会改变接口周围的实体轮廓。

| 选项 | 含义与范围 |
| --- | --- |
| `--start`、`--stop` | 从杖尾开始计的长度比例。起点为 0 至 0.92，终点为 0.02 至 1，至少相距 0.026。 |
| `--repeat`、`--width` | 重复数为 1 至 10 的整数，宽度比例为 0.12 至 0.88。 |
| `--turns`、`--phase` | 扭转 −3 至 3 圈，起始角 −360 至 360 度。 |
| `--cap`、`--rim` | 尾部色块占全长的 0 至 0.27。边缘色带宽 0 至 4 毫米。 |
| `--colors` | 分色设计使用两至三种互不相同的六位色值。三色表面涂色须保留至少 1 毫米的边缘色带。若底稿用 `rim=0`，切到三色时另传 `--rim 1.65`。 |

## Python 调用

在 `scripts` 可导入的环境下运行。普通接口接收底稿和供体字典，`paint` 仅接收分色对象，`colors` 接收色值列表。没有改动时返回与原输入相等的独立副本，保留原稿中省略的默认字段。

```python
from remix import from_recipe, load_design, remix, verify_design

original = from_recipe({"base": "21"})
design = remix(original, shaft=load_design("25"),
               paint=load_design("27")["paint"], colors=load_design("29")["colors"],
               length=298.45, grip=1.03)
report = verify_design(design, model="A1")
```

`--check` 会实际生成网格，核对打印空间、闭合、退化面、用色和首层接触，检查通过后才写新文件。检查空间用的 `--model` 默认 P1S，可选 A1、X1C、H2C。它不替访客预选打印机。输出仍须按[本地制作](run.md)重新渲染、检查非相邻面自交、生成对应工程并逐台切片。
