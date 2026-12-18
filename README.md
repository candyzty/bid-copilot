# Bid Copilot · 投标协作助手

面向软件和信息系统技术标的 Codex 技能。将采购条款、业务场景、表字段、原型截图和验收用例按编号关联，保留每一轮的审阅范围与修改意见。

**版本 0.1.0**　SkillHub 发布标识为 `bid-copilot-cn`，本地 Codex 调用名为 `$bid-copilot`。　仓库仅存放技能源码、构建工具和虚构测试。实际项目请在仓库外单独建立。

## 快速开始

从仓库根目录执行以下命令，将技能安装到本机 Codex。若已安装，命令会保留原版本，请先比较修改再更新。

```sh
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
test ! -e "$dest/bid-copilot" && cp -R skills/bid-copilot "$dest/"
```

## 在 Codex 中使用

安装单元为 [skills/bid-copilot](skills/bid-copilot)，入口为 [SKILL.md](skills/bid-copilot/SKILL.md)。将整个技能目录复制到个人技能目录或目标项目的 .agents/skills 下。已有同名安装时先比对本地修改。新开会话后调用。

1. 在项目目录放入 01-采购依据 和 02-参考资料。
2. 发送「$bid-copilot 启动项目，先给我看需求、评分风险和建议目录」。
3. 确认后依次评审代表业务、数据与原型、各模块和章节。下一次发送「$bid-copilot 继续上次工作，先核对同事修改」。
4. 从 03-技术标成果/本轮交接.md 接续，交付前复核未决项、印刷页码、签章栏和真实证明。

脚本需要 Python 3.9 或以上。PDF 文本和 XLSX 提取分别可选 PyMuPDF 和 openpyxl。扫描件需要另外安排本地 OCR 或人工核读。脚本负责结构化和检查，方案撰写、原型实现和最终复核由模型与项目负责人协作完成。

## 维护

| 位置 | 用途 |
|---|---|
| [业务与数据](skills/bid-copilot/references/design.md) | 状态转换、数据血缘、表和接口设计 |
| [原型与图件](skills/bid-copilot/references/prototype.md) | 可操作场景、截图和回归 |
| [协作规则](skills/bid-copilot/references/rounds.md) | 跨会话交接、增量归档与恢复 |
| [采购与交付](skills/bid-copilot/references/delivery.md) | 评分证据和版面核查 |
| [脚本](skills/bid-copilot/scripts) | 输入清点、追踪矩阵、轮次管理 |
| [构建工具](tools/build.py) | 按白名单打包，向副本注入 SkillHub 专用字段 |

维护以仓库内的源码为准。本机安装与旧项目模板是独立副本，更新后需按需同步。修改字段、轮次记录结构时保留旧项目读取能力，先添加虚构测试。禁止将客户原文、截屏、日志、令牌或真实样本提交到仓库。

## 测试和本地打包

在仓库根目录执行。构建与测试只需 Python 标准库。最后一行使用本机 SkillHub CLI 进行离线元数据预检。

```sh
python3 -m unittest discover -s tests -v
python3 tools/build.py
skillhub --skip-self-upgrade publish "dist/bid-copilot-cn-$(cat VERSION).zip" --dry-run --json
```

升级时修改 VERSION，补充 CHANGELOG.md。新增技能文件时同步更新 tools/build.py 中的 FILES 清单。dist 下的 ZIP 和 SHA-256 校验文件由本地生成，未纳入 Git。构建不会修改 Codex 源文件，也不会上传发布包。

## 发布维护

核实所有权和许可范围，检查依赖、敏感内容、版本号和社区名称可用性。用全新项目验证安装和跨会话恢复。得到明确发布授权后再按 [SkillHub 官方指南](https://www.skillhub.cn/tutorials) 提交。仓库没有自动发布任务，预检成功不代表社区审核通过。
