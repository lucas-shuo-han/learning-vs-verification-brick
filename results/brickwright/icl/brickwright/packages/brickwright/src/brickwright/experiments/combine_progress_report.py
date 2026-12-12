"""Update experiment one only, after all visual judgments have completed."""

import hashlib
import json
from datetime import datetime
from statistics import mean

from .combine_archive import dump
from .combine_data import ROOT
from .combine_eval_core import EVAL, freeze_manifest
from .combine_evaluate import summarize
from .combine_runner import receipts


def pct(value):
    return f"{value:.1%}"


def write_report():
    summary = summarize()
    assert summary["vqa_done"] == summary["vqa_total"] == 37
    assert summary["blind_votes_done"] == summary["blind_votes_total"] == 68
    manifest = freeze_manifest()
    latest = {(r["pair_id"], r["condition"]): r for r in receipts()}
    assert len(latest) == 40
    vqa = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (EVAL / "vqa").glob("*/*.json")
    ]
    by_condition = {
        c: [r for r in latest.values() if r["condition"] == c]
        for c in ["0shot", "2shot"]
    }
    successful = {
        c: [r for r in rows if r["accepted"]] for c, rows in by_condition.items()
    }
    means_all = {c: mean(r["turns"] for r in rows) for c, rows in by_condition.items()}
    means_success = {
        c: mean(r["turns"] for r in rows) for c, rows in successful.items()
    }
    means_paired = {
        c: mean(latest[p, c]["turns"] for p in manifest["paired"]) for c in by_condition
    }
    means_no_pilot = {
        c: mean(r["turns"] for r in rows if r["pair_id"] != "pair-001")
        for c, rows in by_condition.items()
    }
    target = ROOT / "PROGRESS_SUM.md"
    original = target.read_text(encoding="utf-8")
    first_heading = "## 1. 实验一：Brickwright + DeepSeek-v4-flash API——ICL 组合生成"
    second_heading = "## 2. 实验二：Brickwright + Qwen3.5-2B——Agent 能力蒸馏"
    before, remainder = original.split(first_heading, 1)
    first, after = remainder.split(second_heading, 1)
    thought_start = first.index("### 实验思路")
    if "### 2. 实验方法" in first:
        thought_end = first.index("### 2. 实验方法")
    else:
        thought_end = first.index("### 实验结果")
    thought = first[thought_start:thought_end]
    methods = """### 2. 实验方法

#### 2.1 ICL pair 的选择

示例取自 BrickBench 公开的 **Astra + Brickwright / Model** 结果，而非 Alt-Build 或 BrickAgent 风格示例。固定选取 **40 个不同来源作品，组成20对**；来源均通过本地构建、验证和渲染，代码保持公开版本原样。Model 要求每件作品不超过400个零件，因此源示例与组合任务均采用这一约束。

配对依据是两个作品能否形成明确的新交互或结构关系，例如“角色坐上另一作品的王座”“角色骑乘另一作品的载体”“把物体形态融入车辆或机械”。从两份示例中选取任务需要的关键实体、属性和结构，重写为一个具有明确空间关系的组合目标；不要求保留来源的全部细节，也不把两个完整模型简单并排。20个pair及目标描述在生成前冻结，两种条件使用相同的pair和造型目标，不依据生成效果重新挑选。

例如 pair-001 使用“蓝甲牛角骑士与铲子”和“由剑刃构成的王座”，新目标要求骑士坐上王座、铲子靠着扶手，王座下保留石台与三级台阶。pair-002 则将“持锤企鹅”和“骑士骑乘绿色团块”中的企鹅、锤子与骑乘载体结构组合起来。

完整列表与来源：[pairs.json](output/icl-combine-model/pairs.json)、[源示例与原始代码](output/icl-combine-model/examples/)、[本地源示例验证](output/icl-combine-model/example_validation.json)。

#### 2.2 提示词与运行流程

两种条件共用 Brickwright 原生系统说明及工具定义，再追加相同的实验约束：不超过400个零件，调用验证、渲染并将当前版本图像送入后续模型请求后，才能最终导出。该追加说明与外层验收是本实验的改动，因此本实验的zero-shot不是未经修改的原仓库默认配置。原生的零件探索、代码编辑、结构检查、渲染和导出仍沿用原实现；本批关闭子agent。

提示词组织为：

```text
Zero-shot:
  system: 原生说明、工具使用说明与共同实验约束
  user:   新的组合目标描述

Two-shot ICL:
  system: 同上
  user:   来源A的原始描述
  assistant: 来源A完整的Brickwright Python代码
  user:   来源B的原始描述
  assistant: 来源B完整的Brickwright Python代码
  user:   相同的新组合目标描述
          + 明确要求参考并利用两个示例，复用和改造相关结构
```

因此，对比的是“无示例”与“两个完整代码示例加显式复用指令”的效果，不能把差异单独归因于示例代码。来源图片不作为ICL输入；生成过程中的渲染图会返回给模型。完整实际提示词可查看 [pair-001 zero-shot](output/icl-combine-model/pairs/pair-001/prompt_0shot.json) 和 [two-shot](output/icl-combine-model/pairs/pair-001/prompt_2shot.json)；每轮实际请求也保存在对应轨迹中。

模型请求别名为 `deepseek-v4-flash`，每次响应保留实际返回的模型标识。首组试点两种条件均最多200轮，其余19组每个条件最多100轮；每任务最多50次验证、约2美元的估算费用上限。一次“轮次”指一次模型决策，可以包含多个工具调用，不是一次完整作品生成。

5个two-shot任务因内存分配、OpenBLAS或Windows资源异常而重跑：pair-007、011、013、014、015。旧轨迹保留，新尝试使用相同任务、模型与100轮限制；未对达到轮数上限或模型验收失败的作品重抽样。原始生成结果与重跑审查见 [RETRY_REVIEW.md](output/icl-combine-model/RETRY_REVIEW.md)。

### 3. 实验结果

#### 3.1 平均与比较方法

- **是否完成**：以20个固定任务为每种条件的分母。成功执行finalize、通过原生结构验证及1–400零件检查、最终代码对应渲染图已送入后续成功请求，才计为完成；达到上限仍未导出的任务保留在分母中。系统异常重跑后采用最新尝试，不把异常旧尝试当成额外任务。
- **平均轮数**：主表对每种条件全部20个任务取算术平均，包含达到100轮的失败；同时报告成功导出作品均值，以及双方都成功的同一17组配对均值。只用最新有效尝试的轮数，系统异常旧尝试另行归档，不混入主表资源均值。
- **是否按要求完成**：按照BrickBench的DSG式VQA流程，将描述拆成实体、属性、关系的Yes/No问题图，展示8个视角。仅当本问题及其依赖都回答yes时得分。先对每件作品计算问题满足比例，再对作品做宏平均，不按问题数量加权。另报告“全部问题均满足”的严格完成数。无最终作品的3项不伪造视觉评分，但在全部20个任务的严格完成率中不计成功。
- **两种方法胜率**：仅比较双方有最终作品的17组。分别问“哪个更符合描述”和“哪个设计更好”，设计比较不提供目标描述。每组均匿名交换A/B顺序评两次。胜率按两次投票折算，每组等权；两次都选few-shot计1，都选zero-shot计0，交换顺序后选择不同计0.5。后者是顺序不一致，不是评委主动给出的平局。

评测使用DeepSeek替换论文的Gemma评委，使用本项目固定相机与渲染器；问题图由描述单独生成并冻结，而非人工标注。因此属于依据BrickBench方法的本地评测，不能直接当作官方分数或官方ELO。详细协议、原始回复及双向匿名顺序映射见 [evaluation/METHOD.md](output/icl-combine-model/evaluation/METHOD.md)。

#### 3.2 指标结果

##### a. 是否完成生成与最终导出

| 条件 | 已结束任务 | 完成生成与机械验收 | 完成率 |
|---|---:|---:|---:|
"""
    for c, label in [("0shot", "Zero-shot"), ("2shot", "Two-shot ICL")]:
        count = len(successful[c])
        methods += f"| {label} | 20/20 | {count}/20 | {pct(count / 20)} |\n"
    methods += "\n系统异常重跑后，two-shot的20项均完成；zero-shot有3项在100轮内未最终导出。该结果表示框架内生成流程完成，不等同于完全符合描述。\n\n##### b. 平均运行轮数\n\n| 统计口径 | Zero-shot | Two-shot ICL |\n|---|---:|---:|\n"
    for label, values, denominators in [
        ("全部任务", means_all, (20, 20)),
        (
            "成功导出作品",
            means_success,
            (len(successful["0shot"]), len(successful["2shot"])),
        ),
        ("双方均成功的同一17组", means_paired, (17, 17)),
    ]:
        methods += f"| {label} | {values['0shot']:.2f}（n={denominators[0]}） | {values['2shot']:.2f}（n={denominators[1]}） |\n"
    methods += f"\n排除200轮上限的首组试点后，其余19组的全部任务均值为：zero-shot **{means_no_pilot['0shot']:.2f}轮**，two-shot **{means_no_pilot['2shot']:.2f}轮**。这些结果衡量模型决策次数，不等于实际耗时；一次决策中的输出长度和工具开销可能不同。\n\n##### c. 是否按描述要求完成\n\n| 指标 | Zero-shot | Two-shot ICL |\n|---|---:|---:|\n"
    conditions = summary["conditions"]
    strict = {
        c: sum(r["all_requirements_met"] for r in vqa if r["condition"] == c)
        for c in by_condition
    }
    methods += f"| 已评分的最终作品 | 17/20 | 20/20 |\n| 可用最终作品的平均gated VQA | {conditions['0shot']['gated_vqa_mean']:.3f}（n=17） | {conditions['2shot']['gated_vqa_mean']:.3f}（n=20） |\n"
    paired_vqa = summary["matched_vqa"]
    methods += f"| 同一17组配对平均gated VQA | {paired_vqa['0shot']['gated_mean']:.3f} | {paired_vqa['2shot']['gated_mean']:.3f} |\n"
    methods += f"| 全部要求满足且已导出 / 全部任务 | {strict['0shot']}/20（{pct(strict['0shot'] / 20)}） | {strict['2shot']}/20（{pct(strict['2shot'] / 20)}） |\n"
    methods += "\n平均VQA表示描述要求的满足比例；“全部要求满足”则要求问题图每一项均通过。两者均由视觉评委判定，与程序物理检查分开。前一行可用作品均值的分母不同，条件间比较应优先参考同一17组配对均值。\n\n##### d. 匿名比较胜率\n\n| 比较维度 | 配对数 | Two-shot双顺序均胜 | Zero-shot双顺序均胜 | 顺序不一致 | Two-shot折算胜率 | Zero-shot折算胜率 |\n|---|---:|---:|---:|---:|---:|---:|\n"
    for rubric, label in [("align", "符合描述"), ("design", "设计质量（不给描述）")]:
        row = summary["pairwise"][rubric]
        assert row["paired_n"] == 17
        share = row["few_shot_vote_share"]
        methods += f"| {label} | 17 | {row['few_shot_wins']} | {row['zero_shot_wins']} | {row['order_disagreements']} | {pct(share)} | {pct(1 - share)} |\n"
    methods += f"\n就本批任务而言，two-shot的机械完成率高于zero-shot（100%对85%）；双方成功的17组中，平均轮数分别为{means_paired['2shot']:.2f}与{means_paired['0shot']:.2f}，配对平均VQA分别为{paired_vqa['2shot']['gated_mean']:.3f}与{paired_vqa['0shot']['gated_mean']:.3f}。匿名比较的two-shot折算胜率为：符合描述{pct(summary['pairwise']['align']['few_shot_vote_share'])}，设计质量{pct(summary['pairwise']['design']['few_shot_vote_share'])}。这些指标分别衡量完成、效率、语义和设计，不能相互替代。\n"
    methods += "\n每个维度共有34次原始判断，共68次；同一组的两次判断相关，不能当成34个独立作品。未导出的3个zero-shot作品不进入视觉盲测，其生成失败已在a项单独体现。\n\n这批数据区分了“能完成生成”“用了多少轮”“是否覆盖描述”“设计是否更好”四件事，不能只凭机械完成率推出视觉质量提升。样本仅20组，评委与生成器来自同一模型系列，且缺少独立人工复核，结论限于本批任务与当前协议。\n\n### 示例：两个来源作品 → 一个组合结果\n\n来源A：持有大型木锤的蓝色企鹅。来源B：骑士骑乘绿色团块的结构。来源图片仅供展示，未进入ICL输入。\n\n| 来源A | 来源B |\n|---|---|\n| ![来源A：持锤企鹅](output/progress_sum/icl_source_a.png) | ![来源B：骑士与绿色团块](output/progress_sum/icl_source_b.png) |\n\n目标：穿红色服装、戴红帽的蓝色企鹅骑乘绿色团块，并举起木锤；团块有眼睛和红色笑脸。\n\n![pair-002 two-shot白底高清展示图](output/icl-combine-model/evaluation/renders/pair-002/2shot/hero.png)\n\n![pair-002 two-shot正侧上三视图](output/icl-combine-model/evaluation/renders/pair-002/2shot/three_views.png)\n\n图：同一最终模型的真实几何渲染，白底展示图3072×3072；正、侧、上为2048×2048正交视图，合成三视图6144×2112。未通过生成式修图改变积木结构。该定性示例不替代上述全体统计。\n\n结果与复现：[逐任务生成CSV](output/icl-combine-model/results.csv)、[VQA逐作品结果](output/icl-combine-model/evaluation/vqa_results.csv)、[匿名比较结果](output/icl-combine-model/evaluation/pairwise_results.csv)、[评测汇总](output/icl-combine-model/evaluation/RESULTS.md)、[白底高清图包](output/icl-combine-model/evaluation/high_resolution_images.zip)、[全部轨迹与实验说明](output/icl-combine-model/README.md)。\n\n"
    updated = (
        before + first_heading + "\n\n" + thought + methods + second_heading + after
    )
    # Do not rewrite the user-preserved idea or any of experiment two.
    assert thought in updated
    assert updated.split(second_heading, 1)[1] == after
    backup = (
        ROOT
        / "temp"
        / f"PROGRESS_SUM.before-experiment1-{datetime.now():%Y%m%d-%H%M%S}.md"
    )
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_text(original, encoding="utf-8")
    target.write_text(updated, encoding="utf-8")
    dump(
        EVAL / "progress_report_receipt.json",
        {
            "path": str(target),
            "backup": str(backup),
            "updated": datetime.now().isoformat(),
            "thought_sha256": hashlib.sha256(thought.encode()).hexdigest(),
            "experiment_two_sha256": hashlib.sha256(after.encode()).hexdigest(),
            "means_all": means_all,
            "means_success": means_success,
            "means_paired": means_paired,
            "strict_completion": strict,
            "summary": summary,
        },
    )


if __name__ == "__main__":
    write_report()
