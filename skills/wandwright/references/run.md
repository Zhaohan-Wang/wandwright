# 本地制作

**生成个人展示页只需 Python 3.10+ 标准库。** SK 为已安装的 `SKILL.md` 所在目录，所有网页素材由脚本相对自身位置读取。无需获取仓库根目录、另装前端或启动服务器。缺少打印工具时，完成选材、造型、比对和双语文案后直接到[展示页](#展示页)，保留复核和网页检查。

NumPy 可选，供动画使用轻量网格索引。分色榫接和试片还需要 Manifold3D。后台渲染与自交检查使用 Blender。切片使用本地 Bambu Studio 安装目录的 BBL 原厂配置和独立临时目录。macOS 示例里 SK 指向技能目录，W 指向本次可写的工作目录，OUT 是交付目录。三个目录请使用绝对路径，先建好 W 和 OUT。每轮使用新的渲染目录和交付文件名。

## 先辨认输入

- **量身新作** 从下面的适配度和四稿流程开始。54 款是观察和重组结构的材料，编号只留在工作区。
- **指定款号或网页配方** 先按[图册编号](collection.md)核对选择。只有款号时可写一份最小配方，例如 `{"base":"06"}`。直接制杖走[配方制杖](make_recipe.md)，只交付检查通过的 `print/` 内容。若还需网页或局部修改，按[配方还原与重组](remix.md)先恢复完整造型。保留要求不变的部分，即使与原款相似也无需消除相似性。沿用指定材料或另按委托补写设定，不从编号推测人格。复做跳过新作查重与登记。
- **已有完整造型 JSON** 可以直接作为 `design.json` 进入建模。若用户明确要求由它启发一件全新作品，再把它与其他候选单独比对。

以下示例用 A1 演示一次配方还原。实际机型按委托选取。原配方采用平接且用户不用 AMS 时，第二条命令加 `--no-ams`。两个命令按所需产物任选其一。

```bash
python3 -B "$SK/scripts/remix.py" --recipe "$W/recipe.json" "$W/design.json" --check --model A1
python3 -B "$SK/scripts/make_recipe.py" "$W/recipe.json" "$W/build" --model A1
```

## 先比较适配度

先看[取舍与色样核对](rationale.md)。选定木与芯后运行 palette.py，再把选定色值带入四稿。

创作前先按[选材方法](materials.md)比较。已有明确最优组合，直接使用它。只有几个方案难分高下时，才把最高适配的类型一起传给脚本。四种类型分别为官网木芯组合 `indexed`，新木 `wood`，新芯 `core`，两者都另选 `both`。以下两条命令是两个独立情形的演示，每根杖只选对应的一条，写入本轮 W 的同一个文件。

```bash
# 新芯最适合。结果始终为 core。
python3 -B "$SK/scripts/wandlore.py" "$W/material-plan.json" --best core
# 仅在四类同样匹配时传入四类。
python3 -B "$SK/scripts/wandlore.py" "$W/material-plan.json" --best indexed wood core both
```

只有一类时不产生随机数。常规与扩展并列才按 65% 和 35% 分配，扩展组同时有单双项时分别为总数的 30% 和 5%。同类有多种候选不增加权重。只有扩展并列时先选少改的组合。计划仅存类型和必要的随机数。同一需求重跑、试模型或调页面均复用，勿反复抽取。用户指定材料或明确改变需求时，按新条件重新比较并使用新的工作目录。确认成品的选材类型匹配后再制页。

## 为新作画四种结构

按[造型意图](compose.md)写 `brief.json`，再读[自由放样与接枝](sculpting.md)。默认前三稿分别从握柄、杖尾和杖肩的实体起伏选色，第四稿采用平接。若只用单料打印机分盘拼装，或同一根杖同时交付整杖与分件版，给生成命令加 `--no-ams`。复做时用 `replay.json` 和原有命令行选项。

```bash
python3 -B "$SK/scripts/compose.py" "$W/brief.json" "$W/candidates"
```

看一次[图册](collection.md)，按行为证据调整四稿。可以按[重组说明](remix.md)另出一份中间稿，再重画关键截面。例如这条命令用 21 的尾与柄、25 的杖身和 29 的色值。辅色沿曲竹的三处膨节与浅槽走。重组后对照实际层号和截面编号，再按[随形分色](fabrication.md)检查背面与根部。正式候选须恢复本次选定的长度与色值，并与底稿逐区比较。单纯拼接后只有杖身变化时，继续改动有依据的第二处结构。选用[有机轮廓](botany.md)或[立体尾饰](terminals.md)时同样复核。

```bash
python3 -B "$SK/scripts/remix.py" 21 "$W/trial.json" --shaft 25 --feature node:5+8+11 --feature layer:1 --width 0.37 --colors 29 --grip 1.03 --length 298.45 --check --model A1
```

## 比对剪影和截面

把调整后的四稿保存在候选目录的 `01.json` 至 `04.json`。先按相同轴长输出正侧剪影，再按[造型复核](distinct.md)两两比较，并对照 15 份结构习作、54 款图册和本机已交付的轮廓。下例的 `CATALOG` 指向可持续使用的私有目录，若不可写可改用工作区的私有路径。库只存匿名几何量，不放入交付包。

```bash
CATALOG="$HOME/.wandwright/shapes.json"
python3 -B "$SK/scripts/profiles.py" "$W"/candidates/0?.json --out "$W/profiles.svg"
python3 -B "$SK/scripts/distinct.py" "$W"/candidates/0?.json --studies --collection --catalog "$CATALOG"
```

缩小画面，遮住最抢眼的部位，再看握柄收放和杖身走向。若某一对在尾、柄、肩、身四区中只有一处显著变化，保留适配度更高的一根，重新构思另一根。不能只变色、改长度、挪相机或抽取新种子。修改后另存剪影图，重跑复核。选定一根，精修后保存为 `design.json`，再次执行单根复核。

```bash
python3 -B "$SK/scripts/distinct.py" "$W/design.json" --studies --collection --catalog "$CATALOG"
```

等成品完成下文的网格和打印检查后，才在上条命令末尾加 `--record` 登记一次。只做文字、补打、改色、原样还原配方时均跳过。

## 选择方案并建模

1. 按 [跨项目复核](method.md) 和 [几何说明](fabrication.md) 形成 W 里的 evidence.json、design.json、story.json。设计文件只含形状与颜色。不要把审计记录链接给成品页。
2. 比较候选可用下方的 Blender 渲染命令，传不同的 design.json 和输出目录，快速试样把 2000 改成 1100。为每个机型分别生成 0.4 mm 工程。A1 使用匹配的供料系统，P1S 与 X1C 分别使用各自的机器和耗材配置，P1S 共用原厂兼容的 X1C 工艺。H2C 使用双标准流量喷嘴。其他机型需在匹配的原厂预设下重切和复核，不能改字符串冒充。
3. 例如在 macOS 下运行以下命令。非 macOS 环境可传入合适的可执行文件，要求安装目录可找到 BBL 配置。模型名用属性，勿加用户姓名。

```bash
BLENDER='/Applications/Blender.app/Contents/MacOS/blender'
STUDIO='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
python3 -B "$SK/scripts/audit.py" "$W/evidence.json"
"$BLENDER" -b -t 6 --factory-startup --python-exit-code 1 -P "$SK/scripts/studio_render.py" -- "$W/design.json" "$W/render" 2000 seal
for machine in A1 P1S X1C H2C
do
  python3 -B "$SK/scripts/forge.py" "$W/design.json" --model "$machine" --studio "$STUDIO" --work "$W/ams/$machine" --out "$W/ams/$machine/wand-$machine-AMS.3mf"
  "$BLENDER" -b -t 4 --factory-startup --python-exit-code 1 -P "$SK/scripts/inspect_mesh.py" -- "$W/ams/$machine/wand-$machine-AMS.3mf"
done
```

在 forge 输出的 Local checks 目录检查 check.json、slice.log 和 sliced/result.json。单一闭合连通体、无退化面、有足够的接地并且树支撑、外沿和目标色都实际出现在切片中。检查 Blender 未检测到非相邻面相交。出错则改形后重新运行，切勿忽略异常并交付旧件。

H2C 的 Bambu Studio 02.09.02.62 命令行可能对原厂启动 T1001、结束 T65535 和 T65279 报 Invalid T command。核对本机原厂模板和对应日志，若只是这些原厂命令、return_code 为 0、warning_message 为空且完整路径实际生成，可说明限制后交付可编辑工程。不可宣称毫无诊断或实机打印成功。不要改写机器模板，不要交付切片目录的 G-code。缺少切片器时，可为原本单色的造型给 forge 加 `--geometry-only` 作为中间件。多色稿按下文生成造型版网页，明确尚未切片。

## 机型和供料

仅在 `rings` 或 `slant` 多色设计需要分件时，按[分色榫接](joinery.md)生成对应的 joints 目录，逐一检查清单和卯眼。`structure` 和明确复做的旧表面图案只能列入已核验的 AMS 整杖选项。把一体版各自独立的 check.json 从上一步输出的 wand-* 子目录复制到各机型工程旁。以下命令在本轮全新目录执行，确保每个机型只有一份切片报告。只列全部检查通过的机型。仅有一体版时省略该行的 manual 字段，未验证的选择不可用。

```bash
for machine in A1 P1S X1C H2C
do
  cp "$W/ams/$machine"/wand-*/check.json "$W/ams/$machine/check.json"
done
```

将下面的结构保存为 W 中的 printers.json。相对路径以这个 JSON 文件所在目录为准。内部键 X1C 在页面上显示为 X1 Carbon。

```json
{
  "A1":{"project":"ams/A1/wand-A1-AMS.3mf","check":"ams/A1/check.json","manual":"joints/A1/manifest.json"},
  "P1S":{"project":"ams/P1S/wand-P1S-AMS.3mf","check":"ams/P1S/check.json","manual":"joints/P1S/manifest.json"},
  "X1C":{"project":"ams/X1C/wand-X1C-AMS.3mf","check":"ams/X1C/check.json","manual":"joints/X1C/manifest.json"},
  "H2C":{"project":"ams/H2C/wand-H2C-AMS.3mf","check":"ams/H2C/check.json","manual":"joints/H2C/manifest.json"}
}
```

## 展示页

先完成[解释与精修](editing.md)。story.json 包含 en、zh、source 与 mode。完整的中英文示例见[选杖结果输入](example-story.json)，对应 298.45 毫米的[镂空握柄](lyre.json)。仅供联调，不要把它的搭配或文案当作新访客的默认结果。

- `mode` 用 `ollivander` 或 `custom`。前者核对[四项索引](attributes.json)，后者允许择优替换一项或两项材料。两种模式都核对已知材料译名、索引柔韧度、模型实长和短文。中文为本地译法。若保持官网材料，只补充合理的个人解读，仍用 ollivander。
- `source` 内填短标题 zh、en 与 HTTPS 地址 url。常规搭配优先使用**已实际打开并核对四项的公开结果页**，若未找到可靠的完整链接就用对应制杖档案，例如 https://www.harrypotter.com/writing-by-jk-rowling/wand-woods 。扩展材料链接一则可核验的制作传统、器物或材料依据。脚本比对 URL 字段，不会联网核实正文。不要把网址可用说成官方为此人匹配。
- 两种语言的 `wood` 用完整中文名、官网英文词条名。英文不附加 Wood。扩展素材如竹可设 `en.woody` 为 false。`core` 英文用 Phoenix、Dragon、Unicorn 或扩展名称，中文如凤凰羽毛，不加杖芯或 Core。`flex` 与索引相同。`filaments` 依照模型颜色顺序。长度自动换算。
- `story` 为四段网页正文，依次写杖木、杖芯、长度、柔韧度。用 `\n\n` 分段。中文可用单个 `\n` 指定手机语义断行，建议每行不超过 18 字，每项约 5–7 行。桌面按自然段排版。英文用自然短句。每项各有相关来源，保持第三人称。允许推断，不把个人解释写成官方引语。
- 量身新作必填 `zh.notes` 与 `en.notes` 各填四个独立字符串，顺序与 `story` 相同。每则另补一个能解释选择的行为，中文建议 45–85 字。个人展示必须同时提供。只在非个人的工艺样张中一起省略，此时以 `--study` 替代 `--review` 和 `--evidence`，入口会隐藏。不能复用正文。
- `caption` 标出实体握柄的一处细节。`cardCore` 和 `cardWood` 分别另写一至三行图集短句，须比网页说明精简。常规封面采用官网所引的奥利凡德短句。custom 需另给一句短的 `tagline`，不得伪托原著。

制页时 `check_copy` 检查中英文标题、正文、手记、短句、图注、颜色名和来源标题。遇到过程性词语会指出字段与从零开始的序号。回到选择本身重写，不要把技术名词换成代称后继续转述。成品和独立配文仍需人工通读。

先为量身新作完成复核，再按可用条件从下方两种制页方式中选一种。只有非个人工艺样张可用 `--study`。

```bash
python3 -B "$SK/scripts/rationale.py" --design "$W/design.json" --story "$W/story.json" --intent "$W/intent.json" --evidence "$W/evidence.json" --out "$W/review.json"
```

### 造型版

没有经过验证的工程、尚未准备打印工具或只需看造型时，用下面的命令。它会从同一模型绘制封面与握柄图，嵌入三维网格、双语解读、手记及图集。第三页「造型」可保存本次设计参数。用户后续如需打印，沿用这份造型和手记制作打印版。不要给 `--preview` 传入 `--render`、`--project`、`--printers` 或 `--check`。

```bash
python3 -B "$SK/scripts/gallery.py" --preview --review "$W/review.json" --evidence "$W/evidence.json" --design "$W/design.json" --story "$W/story.json" --material-plan "$W/material-plan.json" --out "$OUT/wand.html"
```

### 打印版

用本轮 studio_render.py 在同一目录生成的 wand.png、grip.png 和 render.json。渲染清单记录网格、涂色次序、颜色和两张图的校验值。缺失或不匹配时重渲，不能填充默认图或复用旧图。选一份已切片工程作为几何核对基准。例子用 A1，若未提供 A1 则换用其余已验证机型。网页仍然等待访客选择。

```bash
python3 -B "$SK/scripts/gallery.py" --review "$W/review.json" --evidence "$W/evidence.json" --design "$W/design.json" --story "$W/story.json" --render "$W/render" --project "$W/ams/A1/wand-A1-AMS.3mf" --printers "$W/printers.json" --material-plan "$W/material-plan.json" --check "$W/ams/A1/check.json" --out "$OUT/wand.html"
```

该命令会核对渲染清单与工程的顶点、三角面、涂色、机型和包络，并在 HTML 中嵌入各工程及同一根魔杖的 WebGL 模型。选择分色装配后下载 ZIP，含每盘单色工程及双语 Assembly.txt。

### 检查并打开成品

两种方式成功后都会输出 HTML 绝对路径和已转义的 `file://` 地址。应用内浏览器可用时，在完成下列检查后用该地址打开可见标签，停在中文首页。若使用系统浏览器，在最终一次制页命令末尾加 `--open`，不重复打开。用户要求不打开、环境受限或远程运行时只给成品链接。无论能否自动打开，都在回复开头放指向交付文件的 Markdown 链接，例如 `[打开我的魔杖](/实际交付目录/wand.html)`。勿把安装目录、空模板、临时服务地址或工作底稿交给访客。

先断开网络，核对内嵌的走廊、四项图标、杖盒和原著引文，以及中文字体的许可文本。系统英文字体会因设备而略有不同。

- 依次检查「魔杖」「三维」及「打印」或「造型」三页。用底部页码、滚轮或画布外滑动翻页。单屏看完一页，保留[展示规范](presentation_research.md)中魔杖店走廊的明暗与笔触。点击首图进入三维页。核对三个页面之间六个方向的过渡、放大和旋转后的切换、连续反向点击、窗口改变大小与系统减少动态效果。禁用 WebGL 后应回退到同一模型的静态渲染图。
- 用窄手机、常规手机、平板和桌面宽度，逐个点击四项，用左右方向键、Home 和 End 切换，移开鼠标和切换语言后再核对同一项。应只有一条居中标线，四个图标都可见，无重影、裁切或横向溢出，文字未偏离自身格子。检查长杖芯名与多行标签。
- 中英文逐项读完手记，检查新增信息、字距、换行、可滚动范围及关闭后的选项。没有手记时确认入口消失。核对英文引句、两行出处和折角边框，短屏从「原著引文」打开再关闭，应回到同一项。
- 核对整杖、握柄、杖颈、尾印与自转。拖动旋转，双指缩放或平移，桌面用 Ctrl 加滚轮缩放。双击或轻点两次复位。
- 造型版切换到第三页，检查长度、杖尖直径、色数和当前模型一致。「保存造型参数」应得到能重新建模的 JSON，不能混入任何工作笔记。核实切片提示清晰，不显示打印机或 3MF 下载。以下打印检查仅用于打印版。
- 初次打开打印页必须未指定机型及供料，耗时与重量留空，下载不可用。选定机型和方式，切换语言、往返三页再核对。无 AMS 的榫头应随分件展开。逐个机型下载并解压，与每盘切片所用 3MF 比较文件字节。核实盘数、各色名称、累计耗时、材料重量、装配说明与诊断。
- 核对各项资料入口和「打印详情」的选材链接，检查浏览器前进与后退。成品离线可读。下载到的 3MF 必须与本次切片验证的工程逐字节一致。

## 导出小红书竖图

按页面当前语言打开「图集」，依次保存封面、杖芯与握柄特写、整杖与杖木特性。三张 1440 × 1920 PNG 分别使用封面句、cardCore 和 cardWood。缩到手机宽度，检查字距、断行、主图和留白，图内不带网页按钮。

另写随图配文时，依照[解释与精修](editing.md)独立校对。打包后解压再读一遍，确保旧稿没有混入交付。

批量导出可用 Node.js、Playwright 和本地 Chromium。若无法直接加载 playwright，将环境变量 PLAYWRIGHT_MODULE 设为其模块绝对路径。末尾语言参数可选 zh 或 en，省略为 zh。脚本将三张图片写为 01.png 至 03.png，已存在同名文件时停止。

```bash
node "$SK/scripts/export_cards.cjs" "$OUT/wand.html" "$OUT/cards"
```
