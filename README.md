# Hearthmakers 简体中文补丁（社区汉化）

[![GitHub stars](https://img.shields.io/github/stars/SITong-Ash/Hearthmakers-zh-CN?style=flat-square&color=yellow)](https://github.com/SITong-Ash/Hearthmakers-zh-CN/stargazers) [![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2B%20MIT-blue?style=flat-square)](LICENSE) [![Game build](https://img.shields.io/badge/game%200.1.10-a40fe9ab-informational?style=flat-square)]() [![Strings](https://img.shields.io/badge/strings-3946%2F3946-brightgreen?style=flat-square)]() [![Platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)]()

[Hearthmakers](https://hearthmakers.the-gearfinder.org)（The Gearfinder Studios）的简体中文汉化项目。

游戏当前版本 **0.1.10**（游戏内容 commit `a40fe9ab`），界面原本只有 English / Português (Brasil)，
本项目通过游戏自己的多语言机制追加第三套语言 `zh-CN`，**不修改游戏程序、不修改存档、不联网**。

> 覆盖率：**3946 / 3946 条可见文案（100%）**，实机验证见 [docs/screenshots](docs/screenshots)。

![主菜单](docs/screenshots/01-main-menu.png)

## 为什么仓库里没有游戏文件

游戏本体是启动器下载到这个位置的、按内容寻址的私有副本：

```
%APPDATA%\Hearthmakers\game\installed.json     清单（路径 -> sha256, size）
%APPDATA%\Hearthmakers\game\files\<sha256>     文件内容
```

主界面文案全部硬编码在 `assets/index-CY7Tnx7_.js` 里。**这个文件和游戏 exe 的版权属于
The Gearfinder Studios，本仓库不分发它们**。仓库只包含：

- 我们自己写的**中文译文**（`data/zh-CN.json`）；
- **注入脚本**（`tools/build_patch.py`），在你自己的游戏副本上生成补丁；
- 原始字符串的**偏移表**（`data/leaves.json`，只有偏移量，没有英文原文）；
- 安装/卸载脚本与文档。

英文原文由 `tools/export_source.py` 从你自己机器上的游戏文件里现场导出来（`work/`，不进仓库），
供翻译和校对使用。

## 使用（Windows）

需要 Python 3.8+，游戏已启动过一次（`%APPDATA%\Hearthmakers\game\installed.json` 存在）。

```bat
git clone https://github.com/SITong-Ash/Hearthmakers-zh-CN
cd Hearthmakers-zh-CN
python tools\build_patch.py         :: 在你的游戏副本上生成 installer\patch\
installer\install.bat               :: 安装（自动备份，可卸载）
```

`build_patch.py` 会校验你的游戏主程序 sha256，版本不对就拒绝生成（避免白屏）。

安装后双击桌面 **「Hearthmakers 中文版」** 快捷方式开始游戏。换语言：`选项 → 通用 → 语言`。

卸载：`installer\uninstall.bat`。

## 目录

```
data/
  zh-CN.json      3946 条译文：路径 -> 中文（模板串为片段数组）
  leaves.json     英文文案在 bundle 中的偏移表（不含原文）
  coverage.json   分模块覆盖率
  glossary.md     术语表（译名统一用）
tools/
  build_patch.py  生成补丁（核心）
  export_source.py导出英文原文到 work/（供翻译校对）
  upload_github.py发布本仓库到 GitHub（无需安装 git，走 API）
  lex.py          JS 字面量词法分析器
installer/
  install.ps1 / uninstall.ps1 / *.bat   安装与还原
docs/
  translation_report.md   覆盖率、未翻译清单、验证记录、已知问题
  screenshots/            实机截图
DISCLAIMER.md             免责声明（完整版，中英文）
LICENSE                   许可（译文 CC BY-NC-SA 4.0 / 代码 MIT）
```

## 参与翻译

1. `python tools\export_source.py` 导出 `work/source-en.tsv`（`路径<TAB>英文`）。
2. 编辑 `data/zh-CN.json`：
   - 普通词条：字符串；
   - 含变量的模板串：与英文片段等长的数组，`${x}` 变量位置用 `""` 占位，**不要**把变量写进译文；
   - 保留 `{name}`、`<item>`、`%s` 等占位符与 HTML 标签。
3. `python tools\build_patch.py` 自检通过后提 PR。

术语统一见 `data/glossary.md`。

## 已知问题

1. 游戏自带字体没有中文字形，中文回退到系统字体（微软雅黑等），风格不完全统一。
2. 内部日志、加载失败提示前缀、服务端下发文本仍是英文。
3. 联机时每位玩家看到自己语言；NPC 语音朗读只支持 en / pt-BR。
4. 游戏更新后需为新版本重新生成补丁（偏移会变）。

## 制作说明与致谢

- **发起与维护**：玩家社区（本仓库维护者）。需求、体验测试与最终取舍由维护者负责。
- **译文与工具链**：在 **AI 编码助手（DeepSeek Harness 智能体）** 的协助下完成 ——
  译文初稿、注入脚本、偏移表提取、安装器与验证流程均由 AI 生成，
  再由维护者在使用中校对与修正。所有译文以 `data/zh-CN.json` 为准，
  欢迎人工逐条校对并提 PR 改进。
- **事实性说明**：本项目不含任何游戏素材，补丁在本地生成；AI 未获得游戏的任何授权，
  本项目也不主张任何官方地位。
- **致谢**：感谢 The Gearfinder Studios 做出 Hearthmakers，以及社区里帮忙测试的玩家。

## 免责声明

完整版见 [DISCLAIMER.md](DISCLAIMER.md)。摘要：

- **非官方、未获授权**：与 The Gearfinder Studios 无隶属、合作或背书关系；本项目未取得版权方许可。
- **不含游戏文件**：不包含、不分发游戏 exe、asar、资源或存档；补丁由使用者在自己持有的副本上本地生成。
- **非商业**：完全免费，无广告、无捐赠、无付费版本，禁止二次售卖。
- **按"现状"提供**：安装脚本自动备份、可还原，但使用风险自担；不对无法启动、存档、联机或更新后失效等问题负责。
- **不绕过任何验证**：无破解、无 DRM 规避、无作弊、不改数值与逻辑，只改界面文本。
- **不影响联机平衡**：仅改变本机显示语言。
- **版权方异议即下架**：请提 issue，确认后立即删除相关内容。
- **隐私**：不收集、不上传任何数据，全部本地运行。

## 许可

- `data/` 译文与文档：CC BY-NC-SA 4.0
- `tools/`、`installer/` 代码：MIT

---

## English

Community Simplified-Chinese patch for *Hearthmakers* 0.1.10. The repo ships **no game files**:
`tools/build_patch.py` injects `data/zh-CN.json` into *your own* copy of `assets/index-CY7Tnx7_.js`
(verified by sha256) and writes a patch blob + patched `installed.json`. Install with
`installer\install.bat`, uninstall with `installer\uninstall.bat`. 3946/3946 UI strings translated.

Unofficial fan work, **not affiliated with or authorized by The Gearfinder Studios**,
non-commercial, provided as-is; it contains no game assets and circumvents no DRM.
Translations and tooling were produced with the help of an AI coding agent
(DeepSeek Harness) and are open for human review. Full terms: [DISCLAIMER.md](DISCLAIMER.md).

