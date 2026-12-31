# 从网页配方生成拓竹 3MF

先在网页下载配方 JSON。进入包含 `SKILL.md` 和 `scripts` 的技能目录，使用 Python 3.10 或更新版本运行。脚本会读取本机的 Bambu Studio 和 Blender，生成可在 Bambu Studio 里重新切片的工程。它不会连接打印机或发送打印任务。

## 使用 AMS

把命令中的配方文件换成实际路径，最后的机型按设备选择。输出目录须尚未创建。

```bash
python3 -B scripts/make_recipe.py "配方.json" "本次制杖" --model A1
```

可选机型为 `A1`、`P1S`、`X1C` 和 `H2C`，使用 0.4 毫米喷嘴。需要本机 Bambu Studio 自带对应的 BBL 机型、工艺和 PLA Basic 预设。X1 Carbon 使用 `X1C`。命令未指定机型时不会自行选择。

## 不使用 AMS

另需同一个 Python 环境里的 NumPy 和 Manifold3D。无 AMS 只支持配方本来就沿实体接缝分色的款式。保留所选外形和色界，每种颜色分别打印一盘，最后按 D 形榫口拼合。

```bash
python3 -B scripts/make_recipe.py "分件配方.json" "分件制杖" --model A1 --no-ams
```

例如，将 `{"base":"06"}` 保存为 `分件配方.json` 即可复用第 06 款原有的平肩分界。`rings` 对应平肩，`slant` 对应斜肩。若配方用 `structure` 沿浮雕、棱线或接枝分色，或明确还原旧表面图案，无 AMS 模式会停止并说明原因。切换到接缝分色会改变外形和色界，需要在[重组设计](remix.md)中另作选择。

## 找不到本机软件时

脚本会查找系统命令和 macOS 常用应用目录。也可以通过 `--studio` 和 `--blender` 指定本机可执行文件的路径。路径含空格时保留引号。在 macOS 上还可以直接指定应用包。

```bash
python3 -B scripts/make_recipe.py "配方.json" "另一次制杖" --model P1S \
  --studio "/Applications/BambuStudio.app" --blender "/Applications/Blender.app"
```

Windows 和 Linux 使用各自机器上的实际可执行文件。配方仅接受网页支持的款号和参数，不从中读取程序路径。若手中已有完整的造型 JSON，按[本地制作](run.md)直接建模。

## 检查结果

- **`print/` 用于交付。** 只有本次全部检查通过后才会出现。AMS 版含一份整杖 3MF。无 AMS 版按颜色提供多份 3MF，另附 `Assembly.txt`，列明每盘的色值和零件。如果出现已知的 Bambu Studio 模板诊断，另附 `Diagnostics.txt`。
- **`work/` 留在本机。** 内有本轮 `design.json`、切片日志、检查报告和本地切片缓存。里面可能包含临时 G-code，分享时只取 `print/`。若命令中途失败，按终端提示查看日志，修复后改用新的输出目录。

整杖由 `forge.py` 生成并切片，再用 Blender 对写入工程的网格检查非相邻面自交。分件由 `joinery.py` 逐盘调用网格检查和切片程序，另核对零件干涉、单色零换料和卯眼支撑。脚本不会跳过检查来交付失败的工程。

打开 3MF 时选择导入整个项目，确认机型、喷嘴、打印板和实际耗材映射。重新切片并检查首层和支撑预览。切片通过不代表已实机试打。无 AMS 版装配前参阅[分色榫接](joinery.md)中的试装及间隙说明。
