![Wandwright 量身制杖](docs/media/hero.png)

# Wandwright · 杖匠

一个为 Codex 制作的中文 Skill。它从当前能看到的对话里，找出一个人做不同事情时反复出现的选择，再把这些选择变成一根魔杖的形状。

有人总会留几条路一起试，直到最后才肯收成一条。那根杖的两支细枝可以在掌根处并拢，往前只留一道脊。有人会把一件成品里最巧妙的一步带去做下一件事。那道细棱也可以在握柄上消失，隔了一段，又在杖身上出现。

[安装教程](docs/INSTALL.md) · [参数化造型图谱](skills/wandwright/references/collection.md) · [下载离线参数工作台](https://github.com/Zhaohan-Wang/wandwright/releases/download/v0.4.0/Wandwright-Studio.html) · [如何自由建模](skills/wandwright/references/sculpting.md) · [打印与分件](skills/wandwright/references/joinery.md)

## 在 Codex 中安装

把这一行发给支持本地技能的 Codex。

```text
请用 $skill-installer 安装 https://github.com/Zhaohan-Wang/wandwright/tree/main/skills/wandwright
```

新开对话，如果还找不到技能，重启 Codex 再试。输入下面这段话即可开始。

```text
$wandwright 为我设计一根专属魔杖。
```

**展示页随技能一起安装。** Codex 会生成并打开一份独立的 HTML，聊天里也会留下链接。点杖木读手记，转动魔杖看细节，或在「图集」里保存三张竖图。页面可离线查看，无需另装工作台。环境不允许弹窗时，点链接即可打开。

生成这份网页只需 Python 3.10+。已验证切片的版本还可以选机型、切换 AMS 并下载打印文件。没有打印工具时，第三页可以保存造型参数。详见[安装与打印准备](docs/INSTALL.md)。

## 颜色沿着实体结构走

![同一模型从独立图案改为沿结构分色](docs/media/registration.webp)

08 的金色从立体窗柱上起落，21 沿竹节的鼓包和凹槽取色，26 每片鳞的亮边跟着鳞脊弯曲。飞羽和莲瓣的边界则来自枝冠的实际接合面。变更雕刻数量、朝向和弯曲时，颜色与曲面一起更新。可选一个部位，或让一对部位共用一种辅色。

## 为什么这样刻

[经典示例](skills/wandwright/references/lyre.json)用胡桃木、凤凰羽毛杖芯，长 11¾ 英寸，柔韧。握柄上有几道棱，经过拇指时隐去，手掌另一头又能摸到。它写的是一种做法，上一件事里用得顺手的办法，隔了很久，在另一件事里又有了用处。深棕留给胡桃木，香槟金落在水滴形杖尾与杖肩，呼应凤凰羽色。

工作台每款原型都有自己的造型说明。换掉杖身、比例或分色，原说明随即收起。量身新作会把四项设定逐一对回实际模型，连同木色、杖芯饰色和双语手记一起[复核](skills/wandwright/references/rationale.md)。图册供起稿与重组，仍可以从头画新的截面与曲线。

## 试一段不同的杖身

[下载离线工作台](https://github.com/Zhaohan-Wang/wandwright/releases/download/v0.4.0/Wandwright-Studio.html)，保存 HTML 后用浏览器打开。挑一根，切到「握柄」，再按「同色看形」，转到背面看收腰和棱线。换杖身时，列表只显示能和这根握柄拼接的款式。

![18 款握柄和整杖对照](docs/media/series-01.webp)

<details><summary>继续看 19–54 号的自然形态和立体雕饰</summary>

![草木与潮汐](docs/media/series-02.webp)

![曲线与雕饰](docs/media/series-03.webp)

</details>

**试一组搭配。** 选 26 的握柄，换成 25 的杖身，再把「辅色部位」从「两处」改成「鳞脊」。这样浅色就只保留在鳞片凸起的边缘。保存配方，把 JSON 交给 Codex。

```text
请用 $wandwright 读取附件配方，按 A1、0.4 mm 喷嘴、AMS 重建。
保留选定的结构和分色，检查自交与切片，再给出 3MF。不要启动打印。
```

- **可以重组哪些部分？** 01–40 用截面放样，41–54 用原生握柄接出立体杖尾。组内可换杖身，跨组可借用耗材颜色，分色由本件的结构决定。1,796 种握柄与杖身搭配均通过参数检查，包含 54 种原配。工作台的轻量网格近似显示调整结果。组合后仍要重建和切片。
- **想让雕刻也跟着变？** 试试[重组参数](skills/wandwright/references/remix.md)里的 08 号例子。把五根窗柱改为八根，扭转四分之一圈。无需再画另一张色图。旧工作台导出的独立图案配方仍可以[原样重建](skills/wandwright/references/make_recipe.md)。
- **如何判断轮廓差得够远？** 固定长度，忽略颜色，每根取 64 个截面。54 款两两比较，1,415 对在四区都有差异，16 对有三区达到阈值。这个检查用来筛查近似造型，最后仍需看实物比例和不同视角。

## 同一种木头也能长成不同的样子

![十五种杖尾与握柄渲染](docs/media/lineup.png)

这些是用同一套建模工具生成的习作。图下的字指出局部结构。每次正式选杖只写杖木、杖芯、长度和柔韧度。

- **先看习惯。** 跨场景对照，再拿掉最显眼的项目复核一次。可读范围由当前应用和权限决定。历史不足时只做有依据的推断。
- **从截面起稿。** 同长度、同配色先试四种轮廓。其中一款从头画截面，最多 48 个位置分别控制宽、厚、转角和偏心，还可以接出真正分开的枝杈或回钩。
- **遮住颜色再比较。** 正侧剪影和 64 个横截面共同检查形状。杖尾、握柄、杖肩、杖身至少两个区域要有显著差异。另附[15 份早期习作](skills/wandwright/references/studies/)，用于补充对照。检查范围限于提供的参照和本机保存的匿名轮廓，无法排除其他设备上的巧合。
- **用同一张网格交付。** 展示页含中英文解读、翻页联动的三维预览、机型选择和下载。生成网页前逐项核验打印工程的顶点、三角面和分色。

<details><summary>查看同色杖柄剪影</summary>

![统一颜色后对照截面与轮廓](docs/media/clay.png)

</details>

## 准备打印

可选 A1、P1S、X1 Carbon、H2C 的 0.4 mm 配置。使用 AMS 时可生成整杖多色工程。无 AMS 的双色版需要沿实体接缝分色，再拆成四件，每色一盘，用 D 形防转榫拼合。单色整杖无需 AMS。只开放已经生成并通过检查的选项。

54 款双色整杖均已通过 Blender 自交检查与 A1 本地切片。图谱中的 06、11、18、42、48 另有无 AMS 双盘验证。其余 49 款按浮雕、轮廓或接枝分色，双色整杖需要 AMS。若想改成分件，请先改用平接环，重新检查连接位置和装配。

沿细密雕刻分色可能增加换料次数。工作台显示每款 A1 双色整杖的切片估算。以 06 为例，A1 切片估算整杖约 10 小时 31 分钟、135 克，分盘约 3 小时 40 分钟、30 克。实物配合、支撑拆除和握感仍要试打。工程需要在 Bambu Studio 核对机型、喷嘴、板材与实际装料。本项目不会向打印机发送任务。

## 进一步修改

| 想调整的内容 | 从这里开始 |
| --- | --- |
| 性格依据与措辞 | [跨项目复核](skills/wandwright/references/method.md) · [制杖手记](skills/wandwright/references/editing.md) |
| 杖木、杖芯与创作边界 | [选材方法](skills/wandwright/references/materials.md) · [资料索引](skills/wandwright/references/lore.md) |
| 结构和新造型 | [起稿](skills/wandwright/references/compose.md) · [放样与接枝](skills/wandwright/references/sculpting.md) · [差异检查](skills/wandwright/references/distinct.md) |
| 参数、切片和网页 | [完整本地流程](skills/wandwright/references/run.md) · [发布素材](skills/wandwright/references/sharing.md) |

安装脚本不读取聊天。工作记录、原话和个人信息不进入展示页或打印包。公开仓库不含私人对话、原始参考工程或官方商店图片。项目为独立创作，与原作、网站及设备厂商无官方关联。

## 许可

本项目使用 [MIT + No Capture 1.1](LICENSE)（`LicenseRef-MITNC-1.1`），属于有使用限制的源码可用许可，区别于标准 MIT。第 2 节根据具体行为和例外条件界定受限主体，不直接点名 Anthropic。文本采用 [The Shop 的这一版](https://github.com/the-shop/mitnc/blob/ae1b101db4b537710ae8634c95a265a903932d22/LICENSE)。中文说明仅供阅读，适用条款见所附英文全文。字体等第三方内容的独立许可见[来源说明](skills/wandwright/references/NOTICE.md)。
