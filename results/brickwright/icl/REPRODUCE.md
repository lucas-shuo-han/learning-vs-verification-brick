# 核对与复现

## 1. 无API核对（推荐先做）

`python tools/recompute_results.py --root .`只用标准库，按回执目录定位文件，不依赖原始Windows绝对路径。它重新计算40个采用运行的完成率/轮数、37个作品的依赖门控VQA，以及17组双顺序偏好；随后与保存的汇总逐项比较。

`python tools/verify_bundle.py --root .`验证仓库正文的文件SHA256；附上`--archive-dir`可校验外部ZIP。脚本不会发起模型请求。

## 2. 原生运行环境

原实验使用Windows、Conda `brick`环境、RTX 4060 8GB。具体Python/依赖以`provenance/environment.json`和`requirements-snapshot.txt`为准。现有实验批处理和渲染互斥锁使用Windows的`msvcrt`，不能宣称未经适配就在Linux上运行。

先恢复SDK运行资产，再安装本地两个包：

```bash
python tools/restore_archives.py --archive-dir ../raw_archives --kind sdk --output .
python -m pip install -r requirements-snapshot.txt
python -m pip install -e brickwright/packages/bricklayer -e brickwright/packages/brickwright
```

LDraw零件库体积较大，未重复打包；按`brickwright/setup_rendering.ps1`和框架README取得零件库，并设置`LDRAW_LIBRARY_PATH`。运行模型时在自己的环境变量中设置`DS_API`，不把密钥写进文件或仓库。并发前将`OPENBLAS_NUM_THREADS`、`OMP_NUM_THREADS`、`MKL_NUM_THREADS`、`NUMEXPR_NUM_THREADS`均设为1。

## 3. 代码入口

- `brickwright/.../experiments/combine_data.py`：冻结配对和任务文本。
- `combine_prepare.py`：来源示例准备、原生验证。
- `combine_runtime.py`、`driver/loop.py`：ICL初始化、原生agent闭环、400零件和当前版本看图验收。
- `combine_archive.py`：完整轨迹、图片与代码状态归档。
- `combine_runner.py`、`combine_retry.py`：原生成与系统异常恢复；正式模型失败/轮数上限不重抽样。
- `combine_eval_core.py`、`combine_evaluate.py`：问题图、VQA、匿名判断与统计。
- `combine_eval_render.py`：白底原生高分辨率渲染。
- `combine_progress_report.py`：实验报告生成；本仓库的论文报告入口是`EXPERIMENT_1.md`。

这些名称位于`brickwright/packages/brickwright/src/brickwright/experiments/`下。历史JSON原样保留了当时的部分绝对路径，原生续跑脚本并未全面重定位；离线核对工具不依赖这些路径。重新生成请在独立工作副本中准备新的输出目录，并检查ROOT/OUTPUT配置，避免覆写已发表结果。已有回执和缓存会跳过已完成任务；不要把“跳过旧结果”误认为一次新的复现实验。

代码快照是打包时工作树，不是每一轮框架代码的历史冻结；当时的实际请求、工具状态和生成源码以原始ZIP为证。云模型别名可能更新，temperature在DeepSeek thinking模式下不生效，不能保证逐位复现。

测试从`brickwright/`运行；SDK资产需先恢复。离线统计核对已经在交付包中执行并保存输出，不能把这个校验当作在全新机器上再次跑过全部API实验。
