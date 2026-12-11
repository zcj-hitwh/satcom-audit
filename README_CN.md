# satcom-audit

[English](README.md) · [技能入口](skills/satcom-audit/SKILL.md) · [完整审计示例](examples/sample_audit_report.md) · [MIT 许可](LICENSE)

一个只读的卫星通信论文、技术报告与仿真实验审计技能。它沿着一条具体声明，核对文稿采用的物理假设、实际参与比较的样本和记录中的结果。覆盖低轨卫星（LEO）、非地面网络（NTN）、卫星直连终端和多星协同。

三星曲线低于双星完全可能。看到这样的结果，先检查两个点是否使用了相同的终端布局、轨道历元、功率口径和可见性窗口。报告会分别列出已核实的事实、能定位的差异，以及现有材料回答不了的问题。

## 安装

**已有本地仓库时**，在需要使用 skill 的项目里运行以下命令。将示例路径替换为仓库的真实位置，可以只保留自己使用的客户端。

~~~sh
npx skills add "/path/to/satcom-audit" --list
npx skills add "/path/to/satcom-audit" --skill satcom-audit -a claude-code cursor codex gemini-cli
~~~

**从 GitHub 安装**，在你的项目目录中运行以下命令。

~~~sh
npx skills add zcj-hitwh/satcom-audit --skill satcom-audit
~~~

[skills CLI](https://github.com/vercel-labs/skills) 负责客户端的目录适配。手动进行项目级安装时，将整个 `skills/satcom-audit` 目录复制到 Claude Code 的 `.claude/skills/`，或支持共享路径的 Cursor、Codex、Gemini CLI 的 `.agents/skills/`。保留 SKILL.md 旁边的 references 和 scripts。技能无需 API 密钥、外部服务、第三方 Python 包或 MATLAB 许可证。可选计算脚本要求 Python 3.9 或以上。安装器使用 Node/npm，安装后计算脚本可离线运行。

## 触发示例

- “帮我审一下这条 LEO 链路的频率平坦假设。区分绝对传播时延与补偿后路径时差，列出算式和假设。”
- “三星曲线降了。先用网络、时隙、随机实现和可见性规则核对两份 CSV，再判断能否归因于干扰。”
- “对照这篇 NTN 稿件与计时日志，哪些实时性结论能由实测关键路径支持，哪些需要时延分布？”

### 修改前后对比

| 原声明 | 有证据支撑的写法 |
|---|---|
| “两颗星各自满足 10 W，因此也满足全组 14 W 限额。” | “每星实际使用 9 W，同时发射共 18 W，超过全组上限 4 W。” |
| “有效速率为 5 Mbit/s。” | “按文中定义逐次求乘积后平均，有效速率为 (4 × 1 + 12 × 0.25)/2 = 3.5 Mbit/s。” |
| “双星在所有星座中最优。” | “在所测星座规模下，双星和三星的均值分别为 3.4 和 3.1 Mbit/s。其他密度与协同星数未经测试。” |

以上读数全部为合成示例。可对照阅读[完整 LaTeX 样例](examples/synthetic_draft_snippet.tex)与[带证据位置的审计报告](examples/sample_audit_report.md)。

## 运行计算脚本

从仓库根目录运行下列命令，可复现上面的有效速率问题。

~~~sh
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json metric --raw-mbps 4 12 --completion 1 0.25 --claimed-mbps 5
~~~

预期规则 `M1` 返回 `FAIL`，其中 `mean_product_mbps = 3.5`、`product_means_mbps = 5`。此例退出码 1 表示成功发现错误。改为 `--claimed-mbps 3.5` 即可得到通过对照。用 `--help` 查看六个子命令。`--json` 放在子命令之前。

| 子命令 | 检查内容 |
|---|---|
| `geometry` | 由斜距计算单程光行时下界，并考虑声明的舍入容差 |
| `power` | 在相同参考面上，分别检查同时发射的每星功率和全组功率 |
| `waveform` | 检查全带宽相对相移、循环前缀余量和归一化残余频偏 |
| `pairs` | 核对缺失或重复样本键，以及几何与可见性规则标签差异 |
| `metric` | 复算给定等权有效速率定义中的逐次乘积均值 |
| `timing` | 对比串行计算耗时和从观测到下发指令的控制截止期 |

智能体按[六维清单](skills/satcom-audit/references/audit_checklist.md)审阅论文，CLI 只处理显式输入的参数与 CSV。通过某个边界检查仅说明该条件成立，不能据此认证整套系统符合 3GPP、满足射频性能或可部署。[3GPP 参数速查](skills/satcom-audit/references/ntn_3gpp_cheatsheet.md)提供版本、条款和原始链接。

**退出码。** 0 表示仅含 PASS 或 INFO，1 表示至少一项声明被证据反驳，2 表示输入无效，3 表示存在待解释差异或证据不足、且没有 FAIL。只有论文而无原始数据时，报告单列可核的算术关系与缺失证据。

## 测试与贡献

~~~sh
python -B -m unittest discover -s skills/satcom-audit/scripts -p "test_*.py" -v
~~~

若已有 pytest，可运行 `python -m pytest skills/satcom-audit/scripts/test_physics_check.py -q`。测试包括明确反例、应予放行的正常样本，以及示例 CSV 的重放。

提交新规则时，请说明物理假设、单位、能推翻声明的反例、应通过的对照样本和作判断所需的最小证据。只分享合成数据或有开放许可的数据。请勿在 issue 或 PR 中放入保密稿件、审稿往来、未发表的实验记录或含身份信息的路径。
