# 源码构建与历史复现

只想安装 Mod 的玩家请看[安装说明](README.md#安装)，或[下载最新版](https://github.com/JZQT/wukong-super-dasheng/releases/latest)。

## 源码导航

| 内容 | 文件 |
| --- | --- |
| 套装词条与激活件数 | [fustsuit.py](scripts/fustsuit.py) |
| 青田葫芦容量 | [equipattr.py](scripts/equipattr.py) |
| 四件披挂的独门妙用 | [equipdesc.py](scripts/equipdesc.py) |
| 龙膏酒效、状态栏图标与简体中文说明 | [loong_balm.py](scripts/loong_balm.py) · [loong_balm_text.py](scripts/loong_balm_text.py) |
| 22 种人间丹药的随身上限 | [medicine.py](scripts/medicine.py) |
| 不空的携带效果及简体中文说明 | [non_void.py](scripts/non_void.py) |
| 四件珍玩的属性、天赋与八行简体中文说明 | [curios.py](scripts/curios.py) |
| 构建与离线校验 | [rebuild.py](rebuild.py) · [build.py](scripts/build.py) · [verify_v210.py](scripts/verify_v210.py) |

[版本记录](CHANGELOG.md) · [本版构建清单](build-lock.json) · [正式包 SHA-256](releases.sha256)

## 从源码构建

使用 Python 3.10 或更高版本，构建与复核只需标准库。已在 Windows 上使用 Python 3.12 复现。

1. 准备与 [build-lock.json](build-lock.json) 中 `inputs` 对应的本地原版文件。将文件按原名平铺在仓库根目录的 `orig/` 中。也可以加 `--orig "你的基线目录"`，直接使用已有的原版数据目录。
2. 在仓库根目录运行下面的命令。复核模式使用独立临时目录，不会改动现有成品。常规构建输出到 `dist/`，覆盖其中同名的本地成品。

```powershell
python -I rebuild.py --check
python -I rebuild.py
```

输入文件缺失或版本不一致时会在构建前停止。v2.14 共需 10 个原版文件，沿用 v2.13.1 的输入清单。`rebuild.py` 从脚本里的补丁定义生成临时 JSON，调用该版本的打包脚本，再从包内读回文件。`--check` 还会核对历史文件名、大小与完整 SHA-256。只想改效果时，请编辑 `scripts/` 中相应模块的补丁定义，再执行常规构建。

构建时先写入龙膏说明，再根据 `ConsumeDesc.ConsumeType = 4` 找出 22 种人间丹药，在同一份 `ItemDesc.data` 中将对应的 `CarryMax` 乘以 10。离线校验会按独立的物品编号清单核对每一项，排除同名丹方、酒品及泡酒物。

不空的六个等级对应三档携带效果。`non_void.py` 保留受击回气力，在 `TalentSDesc` 中按档合并百足虫、青冉冉与地狼的 `AddBuffIDs`，并添加黑脸鬼的 `PassiveSkillIDs`。`SoulSkillDesc` 只改不空的携带说明，随后在已包含龙膏说明的 `Game.locres` 上更新对应的共享文本。

最后，`curios.py` 按 `GROUPS` 的顺序读取四组珍玩。每组首件保留自身效果，合入后七件的属性、完整被动和触发增益。日月套装加成仍由原版套装表处理。珍玩沿用原版图标，整张图标表与 v2.13.1 相同。

四件珍玩的说明同步写入 `EquipDesc` 和简体中文 `Game.locres`。琥珀念珠的富文本和纯文本原本共用一条记录，新增关键词高亮后分开存储。离线校验逐组检查属性、被动、触发增益和两种说明。

## 复核历史

在包含完整历史的分支上运行以下命令。第一条列出开发记录，第二条用同一份原版数据逐个复核已归档的提交，不会切换工作区分支。

```powershell
git log --reverse --oneline --decorate
python -I tools/check_history.py --tags
```

例如，运行 `git diff v2.10.2 v2.11 -- scripts/equipdesc.py` 可查看臂甲与腿甲的改动。运行 `git diff v2.9 v2.10 -- scripts/` 可查看龙膏简体中文说明的引入过程。

如本地未拉取标签，可省略 `--tags`，按提交历史和 `releases.sha256` 检查。需要复现单版时，可在新的工作树中检出对应标签，再用 `--orig` 指定基线。请勿将不同版本生成的包同时放入游戏。

## 归档说明

- 这是一次追溯建仓。作者日期取自早期交付或构建记录、后续版本元数据的修改时间。提交日期为实际导入时间。原始项目没有 Git 提交号。
- 最初试打包、v1.0、v2.0 依据早期源码及编辑记录恢复。v2.1 起的正式版采用各版项目快照。脚本保留各版逻辑，统一文本换行，版本说明按变更重新整理。
- 龙膏文案的三次预览使用后续正式版的构建框架复现，试作元数据为归档补写。它们没有独立发行编号。两次数值稿以同一次任务结束时间记档，顺序按构建记录排列。
- `rebuild.py`、`tools/check_history.py`、清单及本说明由归档时补充。`build-lock.json` 和正式版哈希用于核对构建产物，不能代替游戏内实测。
- 本库仅追踪超级大圣主包。单独试验过的干和烧包没有并入主包历史。Git 历史中不收录原版表、生成的完整 JSON、成品 PAK、存档或本机配置。各正式版的 PAK 作为 [Release 附件](https://github.com/JZQT/wukong-super-dasheng/releases) 单独提供。
- `scripts/b1pak.py` 使用 Kintaro 的 MIT 授权，见 [独立许可证](scripts/LICENSE.b1pak.txt)。此许可仅指对应工具。游戏及相关素材权利归原权利人所有。
