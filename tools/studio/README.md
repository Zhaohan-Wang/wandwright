# 重建离线工作台

用户可直接下载[独立 HTML](https://github.com/Zhaohan-Wang/wandwright/releases/download/v0.4.0/Wandwright-Studio.html)。维护者从仓库根目录开始，使用 Python 3.10+、requirements.txt 的两个依赖及 Pillow。另需 Blender、Bambu Studio 和本地 A1 预设，参见[制作流程](../../skills/wandwright/references/run.md)。

先在新目录中逐个制备 01–54 的素材。下方示例使用 Bash，BLENDER 与 STUDIO 分别指向两个可执行文件。所有切片仅在本地验证。

```bash
set -eu
SK="$PWD/skills/wandwright"
W="$PWD/work/studio"
for n in {01..54}; do
  spec="$SK/references/collection/$n.json"
  out="$W/proofs/$n"
  mkdir -p "$out"
  "$BLENDER" -b -t 2 --factory-startup --python-exit-code 1 -P "$SK/scripts/studio_render.py" -- "$spec" "$out/art" 1120
  python3 -B "$SK/scripts/forge.py" "$spec" --model A1 --studio "$STUDIO" --out "$out/$n-A1.3mf" --work "$out/checks"
  "$BLENDER" -b -t 2 --factory-startup --python-exit-code 1 -P "$SK/scripts/inspect_mesh.py" -- "$out/$n-A1.3mf" > "$out/mesh.log"
  python3 -B -c 'import hashlib,sys,pathlib; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$spec" > "$out/source.sha256"
done
python3 -B tools/studio/mesh.py --work "$W"
python3 -B tools/studio/build.py --work "$W" --out "$W/Wandwright-Studio.html"
```

预览中每个三角面存一个部位标记。低位对应第一处，次低位对应第二处，交叠处保留两位。部位显示名见 parts.json，顺序必须与配方 features 一致。预览时保留网格上的标记，避免用世界坐标重画图案。

网页内仅打包预览网格、渲染图、参数、统计与授权。收藏编号依赖本版造型文件。更换造型后更新 index.json、轮廓库和图谱，重跑验证，已发布编号应保持兼容。浏览器的轻量预览通过截面估计组合效果。制作用原始设计重新计算，详见[配方处理](../../skills/wandwright/references/make_recipe.md)。

## 复核原型

每次调整模型，重新渲染和切片，重建低模。用无色剪影检查形态，再对照双色成品复核 reasons.json 的 habit、form、accent、contrast。分别写明取舍、轮廓、分色和换掉关键结构后的损失。每个辅色部位要与 parts.json 一致。修改前后不要批量重签旧说明。

逐款审读通过后，fingerprint 为对应造型 JSON 排序、紧凑编码的 SHA-256。stamp 为按顺序排列的 [fingerprint, habit, form, accent, contrast] 紧凑编码的 SHA-256。两者都用 UTF-8，保留汉字。构建前用 tests/test_studio_reasons.py 检查索引、结构和说明。交互中任一改动都要清空旧文，恢复原配方后再显示。
