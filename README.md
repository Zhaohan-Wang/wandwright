![Wandwright 量身制杖](docs/media/hero.png)

# Wandwright · 杖匠

一个为 Codex 制作的中文 Skill。它从当前能看到的对话里，找出一个人做不同事情时反复出现的选择，再把这些选择变成一根魔杖的形状。

有人总会留几条路一起试，直到最后才肯收成一条。那根杖的两支细枝可以在掌根处并拢，往前只留一道脊。有人会把一件成品里最巧妙的一步带去做下一件事。那道细棱也可以在握柄上消失，隔了一段，又在杖身上出现。

[安装教程](docs/INSTALL.md) · [十五份造型参数](skills/wandwright/references/studies/) · [如何自由建模](skills/wandwright/references/sculpting.md) · [打印与分件](skills/wandwright/references/joinery.md)

## 在 Codex 中安装

把这一行发给支持本地技能的 Codex。

```text
请用 $skill-installer 安装 https://github.com/Zhaohan-Wang/wandwright/tree/main/skills/wandwright
```

新开对话，如果还找不到技能，重启 Codex 再试。输入下面这段话即可开始。

```text
$wandwright 按我平时做事的习惯，设计一根能打印的魔杖。
别只看最近一个项目。先比较不同造型，最后只给最适合的一根。
做成双色，给出展示页和拓竹 3MF。打印机和 AMS 由我自己选。
```

选杖与手记可以先做。完整生成还需要 Python 3.10+、Blender、Bambu Studio、NumPy 与 Manifold3D。技能安装不会自动安装这些程序。详见[依赖检查、手动安装与第一次试用](docs/INSTALL.md)。

## 同一种木头也能长成不同的样子

![十五种杖尾与握柄渲染](docs/media/lineup.png)

这些是用同一套建模工具生成的习作。图下的字指出局部结构。每次正式选杖只写杖木、杖芯、长度和柔韧度。

- **先看习惯。** 跨场景对照，再拿掉最显眼的项目复核一次。可读范围由当前应用和权限决定。历史不足时只做有依据的推断。
- **从截面起稿。** 同长度、同配色先试四种轮廓。其中一款从头画截面，最多 48 个位置分别控制宽、厚、转角和偏心，还可以接出真正分开的枝杈或回钩。
- **遮住颜色再比较。** 正侧剪影和 64 个横截面共同检查形状。杖尾、握柄、杖肩、杖身至少两个区域要有显著差异。随附 15 款两两比较共 105 对，全部通过。检查范围限于提供的参照和本机保存的匿名轮廓，无法排除其他设备上的巧合。
- **用同一张网格交付。** 展示页含中英文解读、翻页联动的三维预览、机型选择和下载。生成网页前逐项核验打印工程的顶点、三角面和分色。

<details><summary>查看同色杖柄剪影</summary>

![统一颜色后对照截面与轮廓](docs/media/clay.png)

</details>

## 准备打印

可选 A1、P1S、X1 Carbon、H2C 的 0.4 mm 配置。使用 AMS 时可生成整杖多色工程。无 AMS 的双色版按分色面拆成四件，每色一盘，用 D 形防转榫拼合。单色整杖无需 AMS。只开放已经生成并通过检查的选项。

这批 15 款示例均已在 A1 配置下本地切片，并用 Blender 检查网格自交。鸟首与缠藤还验证了分色榫接、两盘切片和装配干涉。实物配合、支撑拆除和握感仍要试打。工程需要在 Bambu Studio 核对机型、喷嘴、板材与实际装料。本项目不会向打印机发送任务。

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
