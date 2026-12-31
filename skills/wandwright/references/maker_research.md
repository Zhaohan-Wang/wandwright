# 制杖案例与建模方法

左栏是作者记录，右栏是本技能可以试用的设计手法。打印条件只适用于作者的样件。借鉴构成方法，不随技能分发他人的网格、图案或脚本。

| 有出处的做法 | 可以怎样用 |
|---|---|
| [DIYWizard 的模块化伸缩杖](https://makerworld.com/en/models/2493227-customisable-collapsing-magic-wand-harry-potter)将柄、杆、首尾饰件分开选择。[Adafruit 的项目介绍](https://blog.adafruit.com/2026/03/19/customisable-collapsing-magic-wand-3dthursday-3dprinting/)与[作者实印说明](https://www.youtube.com/watch?v=ohVWoO6FeXk)列出构成及试过的 A1 mini、P1S 和 H2D。 | 把尾饰、握柄、过渡和杖身设为独立的设计变量。成品仍可一体打印。同一主题只选一处做视觉重心，其余部位用形状呼应。 |
| [wookets 的 Wizard Wands](https://www.printables.com/model/570498-wizard-wands)用 OpenSCAD 生成匹配的螺接零件，作者特别提醒直立印的接头容易沿层断裂。 | 一体杖优先试斜放。若改分件，让接缝藏在粗颈的环带内，先印短截面试配，并对比侧印加支撑的方案。 |
| [Light-up Harry Potter Wand 实作](https://www.instructables.com/Glow-Tip-Harry-Potter-Wand/)的作者用黑色 PLA、0.2 mm 层高，竖印手柄，杆身两片以内侧贴床。 | 小热床可评估沿长轴剖分，换来较大贴床面，也会留下长接缝。该样件免支撑的经验不能套给一体圆杆。 |
| [Axminster 手雕杖](https://www.axminstertools.com/ideas-advice/hand-carving-how-to-wizards-wand/)保留握柄树皮，在拇指、食指处削平，颈部以浅刻和三角切面分区。 | 让脊线在两块指腹接触区渐浅，靠近杖颈再汇合。触感和握持方向本身就能成为识别特征。 |
| [John Hawkswell 的拼木杖](https://woodworkersinstitute.com/handle-turning/)将斜切木片成对拼合，使 V 纹逐级收窄，手柄采用偏心车削。 | 让同一纹样的间距和振幅朝尖端同步衰减。用同色浅浮雕表现密集纹理，把第二色留给较大连续区。 |
| [Canadian Woodworking 的木杖](https://canadianwoodworking.com/project/magic-wands/)在锥段前半保留厚度，末端收圆，并按手型调整柄径。 | 把握径、收细起点、末端半径分开控制。微调杖长时保留握持尺度和钝尖，避免等比缩小所有细节。 |

## 参数化实现

- [CadQuery 的放样示例](https://cadquery.readthedocs.io/en/stable/examples.html#making-lofts)演示不同截面间的过渡。先定义各站点位置、长短轴、偏心量与转角，再连接截面。只看黑色剪影，先确认能认出尾饰、掌心、颈与锥杆，再开始加纹。
- [OpenSCAD 的 BOSL2 扫掠示例](https://github.com/BelfrySCAD/BOSL2/wiki/skin.scad)展示沿路径缩放和扭转截面，也展示了曲率过大造成的自交。为藤、缎带或羽脊分别控制节距和起伏。弯道缩小截面，检查自交、重叠壳与悬空起点。
- [laird2 的参数化杖](https://cults3d.com/en/3d-model/game/parametric-magic-wand)公开了用偏心截面扭转拉伸、分开控制节长与摆幅的思路。作者注明当时尚未试印，仅作算法参考。对绕自身中心旋转的正圆，单改扭角不会改变轮廓。

## 把观察转成可以重做的几何

[官方商店的角色魔杖目录](https://harrypottershop.com/collections/character-wands)可用于并排观察。比较时先遮掉角色名字与配色，记下最粗处、轴线、截面、透空和纹理的起止位置。以下只取造型原则，凭持杖人的取舍另画新轮廓。

- [曲柄与木纹](https://harrypottershop.com/products/hbo-series-albus-dumbledore-wand)可以拆成缓慢改变的中心线、略有不等的两轴半径，以及与曲线同向的浅槽。粗细与弯曲各用一条曲线控制。
- [光滑握柄与粗糙杆身](https://harrypottershop.com/products/hbo-series-severus-snape-wand)提示留白也可以放在手指接触区。先单独做截面过渡，再把起伏限制在离开掌心的区段。
- [冠饰与镶嵌](https://harrypottershop.com/products/the-diadem-of-ravenclaw-wand)显示立体尾饰可以成为轮廓重心。做自己的分杈、扁面或接枝，环绕装饰要考虑指腹、支撑与拆除空间。

把这些观察带到[高级造型指南](sculpting.md)，分别做正面和侧面剪影。不要提取商品网格、复刻标记或复用商品照片。
