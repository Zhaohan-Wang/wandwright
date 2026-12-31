# 安装 Wandwright，做一根自己的魔杖

先把技能装进 Codex，试写一份制杖手记。准备生成三维网页和打印工程时，再检查本机的建模与切片工具。

## 1. 在 Codex 里安装

复制下面一行，发到支持本地技能的 Codex 对话里。

```text
请用 $skill-installer 安装 https://github.com/Zhaohan-Wang/wandwright/tree/main/skills/wandwright
```

安装完成后新开一个对话，输入 `$wandwright`。如果还看不到「杖匠 · 量身制杖」，重启 Codex 再试。安装原理和技能目录见 [OpenAI 的技能指南](https://developers.openai.com/codex/skills/)。

**已经安装成功就跳到第 2 步。** 如果无法直接从 GitHub 安装，使用下方的手动方法。

<details>
<summary>备选方法 · 下载 ZIP 后手动安装</summary>

[下载完整仓库 ZIP](https://github.com/Zhaohan-Wang/wandwright/archive/refs/heads/main.zip)，解压后在包含 `install.py` 的目录打开终端。安装脚本只需 Python 3.10 或更新版本。

macOS 或 Linux

```bash
python3 install.py --check-only
python3 install.py
```

Windows PowerShell

```powershell
py -3 install.py --check-only
py -3 install.py
```

第一条命令检查文件、常见程序路径和当前 Python 环境，不会安装依赖或连接打印机。第二条命令将技能复制到用户目录 `~/.agents/skills/wandwright/`。也可以手动把解压后的整个 `skills/wandwright` 文件夹复制到 `~/.agents/skills/` 下，确认 `wandwright/SKILL.md` 存在。

若只想给某一项目安装，指定技能的**父目录**。例如在 macOS 或 Linux 上执行以下命令，先把路径改成实际项目位置。

```bash
python3 install.py --dest "$HOME/Projects/my-project/.agents/skills"
```

脚本遇到同名文件、目录或链接会停止，保留原内容。更新前先确认旧版位置，把定制内容备份到技能目录之外，避免同时保留两个同名副本。

</details>

## 2. 第一次试用

先试一次不需要打印机的文字设计。

```text
$wandwright 请根据当前可用的对话，替我选一根魔杖。
不用问卷。看不同事情里反复出现的取舍，别只看最近做的项目。
先给出杖木、杖芯、长度、柔韧度和一段制杖手记，这次只写文字。
```

如果能收到一组明确的属性与手记，说明技能已经可以使用。实际可见的历史取决于当前应用和权限。新对话没有足够上下文时，可以回到一段已有的对话中使用，或补充两三个不同场景中的选择。只想限定范围时，直接写「只参考本次对话」。安装脚本不会读取聊天记录。

## 3. 准备三维展示和打印

| 想完成的事情 | 本机需要的工具 |
| --- | --- |
| 生成参数化模型、组装离线网页 | [Python 3.10+](https://www.python.org/downloads/) |
| 渲染整杖与握柄，检查网格自交 | [Blender](https://www.blender.org/download/) |
| 按机型生成工程并验证切片 | [Bambu Studio](https://bambulab.com/zh-cn/download/studio)，安装包需含对应的 BBL 原厂配置 |
| 验证无 AMS 榫接件和试片 | NumPy 与 Manifold3D，NumPy 也用于生成动画轻量网格 |
| 批量导出分享图，可选 | Node.js、Playwright 和本机 Chromium。也可直接在网页「图集」中逐张保存 |

技能安装完成后，以上程序仍需单独准备。只浏览别人生成的离线网页时，用支持 WebGL 的浏览器即可。

需要榫接件时，在解压后的仓库根目录建立独立环境。若通过 `$skill-installer` 安装，可另行[下载仓库](https://github.com/Zhaohan-Wang/wandwright/archive/refs/heads/main.zip)获取依赖清单，无需再安装技能。

macOS 或 Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python install.py --check-only
```

Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe install.py --check-only
```

让 Codex 使用刚创建的 Python 环境运行制杖脚本。如果诊断找不到 Blender 或 Bambu Studio，提供对应的可执行文件路径。诊断只看文件与包信息，是否能切片还要以实际工程为准。

## 4. 从手记到可打印的工程

在刚才的对话里接着发送下面的请求。

```text
$wandwright 沿用刚才的四项属性，用两种 PLA 设计魔杖。
生成带三维预览的离线网页和可编辑的拓竹 3MF 工程。
打印页让我自己选机型和 AMS。无 AMS 时按颜色拆件，用防转榫拼装。
请检查模型并在本地切片，标明未验证的地方，不要发送到打印机。
```

打开生成的 HTML，依次检查「魔杖」「三维」「打印」。打印页选实际机型和供料方式，只有当前生成并通过检查的方案可用。项目提供 A1、P1S、X1 Carbon、H2C 的 0.4 mm 配置。

- **使用 AMS** 时下载整杖多色工程。
- **不用 AMS** 时可下载已验证的分色装配包。无 AMS 需要沿接缝分色，图谱中的 06、11、18、42、48 可直接作为起点。鳞脊等浮雕分色无法原样拆件。双色版分两盘，每盘只放一种颜色。先查看包内的 `Assembly.txt`。有试片时可先检查接口松紧。

在 Bambu Studio 中按工程打开 3MF，核对机型、喷嘴、料槽、板材与支撑后重新切片并查看预览。切片结果不保证实物配合。首次制作可查阅[本地制作流程](../skills/wandwright/references/run.md)和[分色榫接说明](../skills/wandwright/references/joinery.md)。

## 从工作台继续制作

下载[参数工作台](https://github.com/Zhaohan-Wang/wandwright/releases/download/v0.3.0/Wandwright-Studio.html)，用支持 WebGL 的浏览器打开本地 HTML。工作台本身可离线使用，不读取聊天。点击款式后切换杖身与辅色部位，拖动参数，点「保存配方」。将 JSON 作为附件交给已安装的技能。

```text
请用 $wandwright 按这份配方生成拓竹 3MF，按我的设备重新切片。使用 A1 和 AMS，不启动打印。
```

把最后一句的机型与供料方式换成自己的设备。生成环境和命令见[从配方重建](../skills/wandwright/references/make_recipe.md)。已有旧版时先备份个人改动，更新整个技能目录，重启 Codex。网页里的配方依赖这版的新模块与完整编号库。
