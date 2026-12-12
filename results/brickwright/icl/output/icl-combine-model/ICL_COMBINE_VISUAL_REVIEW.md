# ICL 组合实验：示例、提示词与三视图对照

固定20组任务，每组展示两个来源示例，以及 two-shot 和 zero-shot 的生成结果。

- **示例图**：展示公开 `hero-1024.avif` 原图的无损PNG解码副本，兼容Markdown与论文排版；AVIF原文件仍保留，不是本地重新渲染。示例图片没有作为ICL输入，two-shot实际收到的是两份描述和完整Python代码。
- **提示词**：每组给出来源A/B的原始描述，以及两个条件实际保存的末条任务提示词。完整系统说明、示例代码、工具定义请打开“实际首次请求”；正文不重复展开数百行源码。
- **结果图**：每个最终作品同时展示白底正、侧、上三视图与白底高清展示图。三视图每个视角2048×2048，合图6144×2112；略俯视、略侧视的展示图3072×3072。点击图片下的链接可打开原尺寸。
- **未最终导出**：zero-shot的pair-004、pair-007、pair-012达到100轮。明确标注缺少最终三视图，不用过程图冒充最终作品；过程图另给链接。

[评测结果](evaluation/RESULTS.md) · [完整方法](evaluation/METHOD.md) · [高清图包](../../ARCHIVES.md)

## 分组索引

| 组别 | 示例A | 示例B | Two-shot | Zero-shot |
|---|---|---|---|---|
| [pair-001](#pair-001) | model-002 | model-005 | 已导出 · 163轮 | 已导出 · 101轮 |
| [pair-002](#pair-002) | model-007 | model-010 | 已导出 · 46轮 | 已导出 · 71轮 |
| [pair-003](#pair-003) | model-006 | model-009 | 已导出 · 65轮 | 已导出 · 80轮 |
| [pair-004](#pair-004) | model-035 | model-039 | 已导出 · 72轮 | 未导出 · 100轮 |
| [pair-005](#pair-005) | model-011 | model-012 | 已导出 · 37轮 | 已导出 · 72轮 |
| [pair-006](#pair-006) | model-013 | model-019 | 已导出 · 50轮 | 已导出 · 57轮 |
| [pair-007](#pair-007) | model-014 | model-093 | 已导出 · 97轮 | 未导出 · 100轮 |
| [pair-008](#pair-008) | model-017 | model-018 | 已导出 · 79轮 | 已导出 · 89轮 |
| [pair-009](#pair-009) | model-021 | model-029 | 已导出 · 58轮 | 已导出 · 68轮 |
| [pair-010](#pair-010) | model-022 | model-027 | 已导出 · 24轮 | 已导出 · 96轮 |
| [pair-011](#pair-011) | model-024 | model-030 | 已导出 · 69轮 | 已导出 · 80轮 |
| [pair-012](#pair-012) | model-023 | model-066 | 已导出 · 43轮 | 未导出 · 100轮 |
| [pair-013](#pair-013) | model-051 | model-059 | 已导出 · 36轮 | 已导出 · 64轮 |
| [pair-014](#pair-014) | model-052 | model-054 | 已导出 · 63轮 | 已导出 · 66轮 |
| [pair-015](#pair-015) | model-053 | model-067 | 已导出 · 76轮 | 已导出 · 60轮 |
| [pair-016](#pair-016) | model-057 | model-058 | 已导出 · 76轮 | 已导出 · 81轮 |
| [pair-017](#pair-017) | model-031 | model-048 | 已导出 · 41轮 | 已导出 · 91轮 |
| [pair-018](#pair-018) | model-043 | model-072 | 已导出 · 32轮 | 已导出 · 69轮 |
| [pair-019](#pair-019) | model-071 | model-076 | 已导出 · 36轮 | 已导出 · 96轮 |
| [pair-020](#pair-020) | model-069 | model-070 | 已导出 · 78轮 | 已导出 · 74轮 |

---

## pair-001

### 两个来源示例

| 示例A：model-002 | 示例B：model-005 |
|---|---|
| ![来源示例 model-002](examples/model-002/hero-public.png) | ![来源示例 model-005](examples/model-005/hero-public.png) |

**示例A原始描述**

```text
A squat knight in bright-blue armor wears a helmet with two large ivory horns. He grips a broad shovel like a sword, with one foot planted on a small mound of dirt containing a red gem.
```

[原始代码](examples/model-002/build.py) · [公开原图](examples/model-002/hero-1024.avif)

**示例B原始描述**

```text
A dark metal throne stands on a low stone dais. Its tall back is a fan of overlapping sword blades, and more swords form the armrests and legs. Three shallow steps lead up to the empty seat.
```

[原始代码](examples/model-005/build.py) · [公开原图](examples/model-005/hero-1024.avif)

### 组合任务的造型目标

```text
A squat knight in bright-blue armor sits on a dark metal throne whose tall back, armrests, and legs are formed from overlapping sword blades. His helmet has two large ivory horns, and a broad shovel rests against one armrest like a sword. Three shallow stone steps lead up to the low dais below the throne.
```

### Two-shot：实际任务提示词

```text
A squat knight in bright-blue armor sits on a dark metal throne whose tall back, armrests, and legs are formed from overlapping sword blades. His helmet has two large ivory horns, and a broad shovel rests against one armrest like a sword. Three shallow stone steps lead up to the low dais below the throne.
Refer to and use BOTH preceding examples: example A (model-002) and example B (model-005). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-001/2shot/attempt-01/records/20261121-165052-a-squat-knight-in-d4e7c8c9/requests/0001/request.json) · [运行回执](runs/pair-001/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **163轮**。

![pair-001 Two-shot 正侧上三视图](evaluation/renders/pair-001/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-001 Two-shot 白底高清展示图](evaluation/renders/pair-001/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-001/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-001/2shot/hero.png) · [最终代码](runs/pair-001/2shot/attempt-01/records/20261121-165052-a-squat-knight-in-d4e7c8c9/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A squat knight in bright-blue armor sits on a dark metal throne whose tall back, armrests, and legs are formed from overlapping sword blades. His helmet has two large ivory horns, and a broad shovel rests against one armrest like a sword. Three shallow stone steps lead up to the low dais below the throne.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-001/0shot/attempt-01/records/20261121-162342-a-squat-knight-in-5346957b/requests/0001/request.json) · [运行回执](runs/pair-001/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **101轮**。

![pair-001 Zero-shot 正侧上三视图](evaluation/renders/pair-001/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-001 Zero-shot 白底高清展示图](evaluation/renders/pair-001/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-001/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-001/0shot/hero.png) · [最终代码](runs/pair-001/0shot/attempt-01/records/20261121-162342-a-squat-knight-in-5346957b/build.py)

[返回分组索引](#分组索引)

---

## pair-002

### 两个来源示例

| 示例A：model-007 | 示例B：model-010 |
|---|---|
| ![来源示例 model-007](examples/model-007/hero-public.png) | ![来源示例 model-010](examples/model-010/hero-public.png) |

**示例A原始描述**

```text
A round blue penguin in a red fur-trimmed royal robe holds a wooden hammer larger than his entire body. He wears a red cap with a white pom-pom. One yellow foot is planted on a tiny overturned throne.
```

[原始代码](examples/model-007/build.py) · [公开原图](examples/model-007/hero-1024.avif)

**示例B原始描述**

```text
A tiny silver-armored knight rides a large smiling green blob. The rider raises a short sword and carries a yellow shield, while his boots dangle above the ground. The blob bulges outward beneath him, with two round eyes and a broad red smile.
```

[原始代码](examples/model-010/build.py) · [公开原图](examples/model-010/hero-1024.avif)

### 组合任务的造型目标

```text
A round blue penguin king in a red fur-trimmed robe and red cap with a white pom-pom rides a large smiling green blob. His yellow feet dangle above the ground, and he raises a wooden hammer larger than his body. The blob bulges beneath him with two round eyes and a broad red smile.
```

### Two-shot：实际任务提示词

```text
A round blue penguin king in a red fur-trimmed robe and red cap with a white pom-pom rides a large smiling green blob. His yellow feet dangle above the ground, and he raises a wooden hammer larger than his body. The blob bulges beneath him with two round eyes and a broad red smile.
Refer to and use BOTH preceding examples: example A (model-007) and example B (model-010). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-002/2shot/attempt-01/records/20261121-172048-a-round-blue-penguin-8488e5a9/requests/0001/request.json) · [运行回执](runs/pair-002/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **46轮**。

![pair-002 Two-shot 正侧上三视图](evaluation/renders/pair-002/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-002 Two-shot 白底高清展示图](evaluation/renders/pair-002/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-002/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-002/2shot/hero.png) · [最终代码](runs/pair-002/2shot/attempt-01/records/20261121-172048-a-round-blue-penguin-8488e5a9/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A round blue penguin king in a red fur-trimmed robe and red cap with a white pom-pom rides a large smiling green blob. His yellow feet dangle above the ground, and he raises a wooden hammer larger than his body. The blob bulges beneath him with two round eyes and a broad red smile.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-002/0shot/attempt-01/records/20261121-195316-a-round-blue-penguin-edb5c08e/requests/0001/request.json) · [运行回执](runs/pair-002/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **71轮**。

![pair-002 Zero-shot 正侧上三视图](evaluation/renders/pair-002/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-002 Zero-shot 白底高清展示图](evaluation/renders/pair-002/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-002/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-002/0shot/hero.png) · [最终代码](runs/pair-002/0shot/attempt-01/records/20261121-195316-a-round-blue-penguin-edb5c08e/build.py)

[返回分组索引](#分组索引)

---

## pair-003

### 两个来源示例

| 示例A：model-006 | 示例B：model-009 |
|---|---|
| ![来源示例 model-006](examples/model-006/hero-public.png) | ![来源示例 model-009](examples/model-009/hero-public.png) |

**示例A原始描述**

```text
A white duck with severe black eyebrows stands in a knightly fighting pose. It grips a green leek three times its height like a lance and holds a broad round leaf as a shield. The cut white end of the leek points forward in the direction the duck faces.
```

[原始代码](examples/model-006/build.py) · [公开原图](examples/model-006/hero-1024.avif)

**示例B原始描述**

```text
A tiny figure in a black cloak sits on a curved black bench, its white mask topped by two long horns. A nail-shaped sword longer than its body leans against the bench. An ornate streetlamp arches overhead, and pale mushrooms grow beside one bench leg.
```

[原始代码](examples/model-009/build.py) · [公开原图](examples/model-009/hero-1024.avif)

### 组合任务的造型目标

```text
A white duck knight with severe black eyebrows stands on a curved black bench beneath an ornate arched streetlamp. He holds a green leek three times his height as a forward-pointing lance and carries a broad round leaf shield. Pale mushrooms grow beside one bench leg.
```

### Two-shot：实际任务提示词

```text
A white duck knight with severe black eyebrows stands on a curved black bench beneath an ornate arched streetlamp. He holds a green leek three times his height as a forward-pointing lance and carries a broad round leaf shield. Pale mushrooms grow beside one bench leg.
Refer to and use BOTH preceding examples: example A (model-006) and example B (model-009). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-003/2shot/attempt-01/records/20261121-172048-a-white-duck-knight-dc162df0/requests/0001/request.json) · [运行回执](runs/pair-003/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **65轮**。

![pair-003 Two-shot 正侧上三视图](evaluation/renders/pair-003/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-003 Two-shot 白底高清展示图](evaluation/renders/pair-003/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-003/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-003/2shot/hero.png) · [最终代码](runs/pair-003/2shot/attempt-01/records/20261121-172048-a-white-duck-knight-dc162df0/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A white duck knight with severe black eyebrows stands on a curved black bench beneath an ornate arched streetlamp. He holds a green leek three times his height as a forward-pointing lance and carries a broad round leaf shield. Pale mushrooms grow beside one bench leg.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-003/0shot/attempt-01/records/20261121-195316-a-white-duck-knight-41ea1efe/requests/0001/request.json) · [运行回执](runs/pair-003/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **80轮**。

![pair-003 Zero-shot 正侧上三视图](evaluation/renders/pair-003/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-003 Zero-shot 白底高清展示图](evaluation/renders/pair-003/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-003/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-003/0shot/hero.png) · [最终代码](runs/pair-003/0shot/attempt-01/records/20261121-195316-a-white-duck-knight-41ea1efe/build.py)

[返回分组索引](#分组索引)

---

## pair-004

### 两个来源示例

| 示例A：model-035 | 示例B：model-039 |
|---|---|
| ![来源示例 model-035](examples/model-035/hero-public.png) | ![来源示例 model-039](examples/model-039/hero-public.png) |

**示例A原始描述**

```text
An elderly wizard sits hunched toward a large crystal ball on an ornate stand. His long white beard hangs toward the sphere, and one hand reaches over it as he gazes intently inside. Heavy hooded robes surround his seated body, framing the luminous orb directly in front of him.
```

[原始代码](examples/model-035/build.py) · [公开原图](examples/model-035/hero-1024.avif)

**示例B原始描述**

```text
A small yellow turtle wizard rides a wooden broom with a broad bundle of straw at the back. He wears blue robes, a pointed blue hat, and thick round glasses. One hand grips the broom while the other raises a golden wand topped with a red gem.
```

[原始代码](examples/model-039/build.py) · [公开原图](examples/model-039/hero-1024.avif)

### 组合任务的造型目标

```text
A small yellow turtle wizard wearing blue robes, a pointed blue hat, and thick round glasses sits astride a wooden broom beside a large crystal ball on an ornate stand. One hand grips the broom and the other points a golden wand with a red gem toward the ball. The broom's broad straw tail extends behind him, with discreet support beneath it.
```

### Two-shot：实际任务提示词

```text
A small yellow turtle wizard wearing blue robes, a pointed blue hat, and thick round glasses sits astride a wooden broom beside a large crystal ball on an ornate stand. One hand grips the broom and the other points a golden wand with a red gem toward the ball. The broom's broad straw tail extends behind him, with discreet support beneath it.
Refer to and use BOTH preceding examples: example A (model-035) and example B (model-039). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-004/2shot/attempt-01/records/20261121-172048-a-small-yellow-turtle-c9c57f7c/requests/0001/request.json) · [运行回执](runs/pair-004/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **72轮**。

![pair-004 Two-shot 正侧上三视图](evaluation/renders/pair-004/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-004 Two-shot 白底高清展示图](evaluation/renders/pair-004/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-004/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-004/2shot/hero.png) · [最终代码](runs/pair-004/2shot/attempt-01/records/20261121-172048-a-small-yellow-turtle-c9c57f7c/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A small yellow turtle wizard wearing blue robes, a pointed blue hat, and thick round glasses sits astride a wooden broom beside a large crystal ball on an ornate stand. One hand grips the broom and the other points a golden wand with a red gem toward the ball. The broom's broad straw tail extends behind him, with discreet support beneath it.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-004/0shot/attempt-01/records/20261121-195316-a-small-yellow-turtle-83ae7ebd/requests/0001/request.json) · [运行回执](runs/pair-004/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

**没有最终三视图。** 运行 **100轮**，结束原因：`max_turns`；未最终导出，不计为完成。

[返回分组索引](#分组索引)

---

## pair-005

### 两个来源示例

| 示例A：model-011 | 示例B：model-012 |
|---|---|
| ![来源示例 model-011](examples/model-011/hero-public.png) | ![来源示例 model-012](examples/model-012/hero-public.png) |

**示例A原始描述**

```text
A hamburger-shaped car with a sesame-seed bun, brown patty, yellow cheese, and green lettuce. Four thick green pickle slices serve as its wheels. A yellow sponge and a pink starfish sit side by side in an open cockpit cut into the top bun.
```

[原始代码](examples/model-011/build.py) · [公开原图](examples/model-011/hero-1024.avif)

**示例B原始描述**

```text
A giant yellow duck-shaped car with an orange beak and small wheels tucked beneath its body. Its back contains an open cockpit occupied by a short man wearing a black top hat. A black umbrella is mounted behind the seat.
```

[原始代码](examples/model-012/build.py) · [公开原图](examples/model-012/hero-1024.avif)

### 组合任务的造型目标

```text
A whimsical open-cockpit car has a sesame-seed hamburger bun body containing a brown patty, yellow cheese, and green lettuce. A giant yellow duck head with an orange beak forms the front, and four thick green pickle slices serve as wheels. A yellow sponge and a pink starfish sit side by side in the top-bun cockpit, with a black umbrella behind their seats.
```

### Two-shot：实际任务提示词

```text
A whimsical open-cockpit car has a sesame-seed hamburger bun body containing a brown patty, yellow cheese, and green lettuce. A giant yellow duck head with an orange beak forms the front, and four thick green pickle slices serve as wheels. A yellow sponge and a pink starfish sit side by side in the top-bun cockpit, with a black umbrella behind their seats.
Refer to and use BOTH preceding examples: example A (model-011) and example B (model-012). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-005/2shot/attempt-01/records/20261121-172048-a-whimsical-open-cockpit-9d880038/requests/0001/request.json) · [运行回执](runs/pair-005/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **37轮**。

![pair-005 Two-shot 正侧上三视图](evaluation/renders/pair-005/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-005 Two-shot 白底高清展示图](evaluation/renders/pair-005/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-005/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-005/2shot/hero.png) · [最终代码](runs/pair-005/2shot/attempt-01/records/20261121-172048-a-whimsical-open-cockpit-9d880038/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A whimsical open-cockpit car has a sesame-seed hamburger bun body containing a brown patty, yellow cheese, and green lettuce. A giant yellow duck head with an orange beak forms the front, and four thick green pickle slices serve as wheels. A yellow sponge and a pink starfish sit side by side in the top-bun cockpit, with a black umbrella behind their seats.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-005/0shot/attempt-01/records/20261121-195316-a-whimsical-open-cockpit-f149a18b/requests/0001/request.json) · [运行回执](runs/pair-005/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **72轮**。

![pair-005 Zero-shot 正侧上三视图](evaluation/renders/pair-005/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-005 Zero-shot 白底高清展示图](evaluation/renders/pair-005/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-005/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-005/0shot/hero.png) · [最终代码](runs/pair-005/0shot/attempt-01/records/20261121-195316-a-whimsical-open-cockpit-f149a18b/build.py)

[返回分组索引](#分组索引)

---

## pair-006

### 两个来源示例

| 示例A：model-013 | 示例B：model-019 |
|---|---|
| ![来源示例 model-013](examples/model-013/hero-public.png) | ![来源示例 model-019](examples/model-019/hero-public.png) |

**示例A原始描述**

```text
A bright-yellow submarine with a rounded hull, red-rimmed circular portholes, and a cluster of bent periscopes on top. A large propeller projects from the rear. An upper hatch stands open, with a long-haired man peering out.
```

[原始代码](examples/model-013/build.py) · [公开原图](examples/model-013/hero-1024.avif)

**示例B原始描述**

```text
A little green delivery spaceship has a rounded nose, a raised cockpit, and three red tail fins around its rear engine. A dark window strip crosses the cockpit. A short solid gray cradle supports the belly.
```

[原始代码](examples/model-019/build.py) · [公开原图](examples/model-019/hero-1024.avif)

### 组合任务的造型目标

```text
A bright-yellow delivery spaceship has the rounded hull of a submarine, red-rimmed circular portholes, and a cluster of bent periscopes on top. Three red tail fins surround its rear engine, and a large propeller projects from the back. A long-haired pilot peers from an open upper hatch. A short solid gray cradle supports the belly.
```

### Two-shot：实际任务提示词

```text
A bright-yellow delivery spaceship has the rounded hull of a submarine, red-rimmed circular portholes, and a cluster of bent periscopes on top. Three red tail fins surround its rear engine, and a large propeller projects from the back. A long-haired pilot peers from an open upper hatch. A short solid gray cradle supports the belly.
Refer to and use BOTH preceding examples: example A (model-013) and example B (model-019). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-006/2shot/attempt-01/records/20261121-172048-a-bright-yellow-delivery-641c98c9/requests/0001/request.json) · [运行回执](runs/pair-006/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **50轮**。

![pair-006 Two-shot 正侧上三视图](evaluation/renders/pair-006/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-006 Two-shot 白底高清展示图](evaluation/renders/pair-006/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-006/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-006/2shot/hero.png) · [最终代码](runs/pair-006/2shot/attempt-01/records/20261121-172048-a-bright-yellow-delivery-641c98c9/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A bright-yellow delivery spaceship has the rounded hull of a submarine, red-rimmed circular portholes, and a cluster of bent periscopes on top. Three red tail fins surround its rear engine, and a large propeller projects from the back. A long-haired pilot peers from an open upper hatch. A short solid gray cradle supports the belly.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-006/0shot/attempt-01/records/20261121-195316-a-bright-yellow-delivery-71aaef31/requests/0001/request.json) · [运行回执](runs/pair-006/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **57轮**。

![pair-006 Zero-shot 正侧上三视图](evaluation/renders/pair-006/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-006 Zero-shot 白底高清展示图](evaluation/renders/pair-006/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-006/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-006/0shot/hero.png) · [最终代码](runs/pair-006/0shot/attempt-01/records/20261121-195316-a-bright-yellow-delivery-71aaef31/build.py)

[返回分组索引](#分组索引)

---

## pair-007

### 两个来源示例

| 示例A：model-014 | 示例B：model-093 |
|---|---|
| ![来源示例 model-014](examples/model-014/hero-public.png) | ![来源示例 model-093](examples/model-093/hero-public.png) |

**示例A原始描述**

```text
A small red sailboat with a large horned lion-like head rising from its bow. The head has yellow horns and a white mane. A boy wearing a green cap stands beneath the white sail, holding a small conductor’s baton.
```

[原始代码](examples/model-014/build.py) · [公开原图](examples/model-014/hero-1024.avif)

**示例B原始描述**

```text
A slender red dragon with a pale belly stands beside a round golden gong. He holds a small mallet raised toward it, with his other hand gripping the gong’s rim. Two little antlers rise above his head, long whiskers curl from his snout, and his tail coils around his feet.
```

[原始代码](examples/model-093/build.py) · [公开原图](examples/model-093/hero-1024.avif)

### 组合任务的造型目标

```text
A slender red dragon with a pale belly stands on the deck of a small red sailboat whose bow has a large lion-like head with yellow horns and a white mane. Beside the white sail, the dragon holds a mallet raised toward a round golden gong, gripping its rim with his other hand. Two antlers and long whiskers frame his face, and his tail coils on the deck.
```

### Two-shot：实际任务提示词

```text
A slender red dragon with a pale belly stands on the deck of a small red sailboat whose bow has a large lion-like head with yellow horns and a white mane. Beside the white sail, the dragon holds a mallet raised toward a round golden gong, gripping its rim with his other hand. Two antlers and long whiskers frame his face, and his tail coils on the deck.
Refer to and use BOTH preceding examples: example A (model-014) and example B (model-093). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-007/2shot/attempt-02/records/20261122-172052-a-slender-red-dragon-a579c52c/requests/0001/request.json) · [运行回执](runs/pair-007/2shot/attempt-02/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **97轮**。

![pair-007 Two-shot 正侧上三视图](evaluation/renders/pair-007/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-007 Two-shot 白底高清展示图](evaluation/renders/pair-007/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-007/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-007/2shot/hero.png) · [最终代码](runs/pair-007/2shot/attempt-02/records/20261122-172052-a-slender-red-dragon-a579c52c/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A slender red dragon with a pale belly stands on the deck of a small red sailboat whose bow has a large lion-like head with yellow horns and a white mane. Beside the white sail, the dragon holds a mallet raised toward a round golden gong, gripping its rim with his other hand. Two antlers and long whiskers frame his face, and his tail coils on the deck.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-007/0shot/attempt-01/records/20261121-202339-a-slender-red-dragon-5987c8cc/requests/0001/request.json) · [运行回执](runs/pair-007/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

**没有最终三视图。** 运行 **100轮**，结束原因：`max_turns`；未最终导出，不计为完成。

[查看最后保存的过程图（非最终三视图）](runs/pair-007/0shot/attempt-01/records/20261121-202339-a-slender-red-dragon-5987c8cc/out/build.png)

[返回分组索引](#分组索引)

---

## pair-008

### 两个来源示例

| 示例A：model-017 | 示例B：model-018 |
|---|---|
| ![来源示例 model-017](examples/model-017/hero-public.png) | ![来源示例 model-018](examples/model-018/hero-public.png) |

**示例A原始描述**

```text
A squat green frog mech crouches on folded hind legs, with broad webbed feet. Two bulbous eyes sit above a wide mouth that opens into a cockpit. A pilot that is also a frog sits inside the mouth, and the mech’s small front arms are out in an asymmetric stance.
```

[原始代码](examples/model-017/build.py) · [公开原图](examples/model-017/hero-1024.avif)

**示例B原始描述**

```text
A red crab mech stands on six short mechanical legs. One arm ends in an enormous claw, while the other has a smaller claw holding a gray rock. A round cockpit sits between two eyes on short stalks.
```

[原始代码](examples/model-018/build.py) · [公开原图](examples/model-018/hero-1024.avif)

### 组合任务的造型目标

```text
A squat green frog mech stands on six short mechanical crab legs with broad webbed feet. Two bulbous eyes rise above its wide mouth cockpit, where a small frog pilot sits. One front arm ends in an enormous red crab claw; the other has a smaller claw holding a gray rock. The limbs form an asymmetric but supported stance.
```

### Two-shot：实际任务提示词

```text
A squat green frog mech stands on six short mechanical crab legs with broad webbed feet. Two bulbous eyes rise above its wide mouth cockpit, where a small frog pilot sits. One front arm ends in an enormous red crab claw; the other has a smaller claw holding a gray rock. The limbs form an asymmetric but supported stance.
Refer to and use BOTH preceding examples: example A (model-017) and example B (model-018). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-008/2shot/attempt-01/records/20261121-173746-a-squat-green-frog-124f56f6/requests/0001/request.json) · [运行回执](runs/pair-008/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **79轮**。

![pair-008 Two-shot 正侧上三视图](evaluation/renders/pair-008/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-008 Two-shot 白底高清展示图](evaluation/renders/pair-008/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-008/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-008/2shot/hero.png) · [最终代码](runs/pair-008/2shot/attempt-01/records/20261121-173746-a-squat-green-frog-124f56f6/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A squat green frog mech stands on six short mechanical crab legs with broad webbed feet. Two bulbous eyes rise above its wide mouth cockpit, where a small frog pilot sits. One front arm ends in an enormous red crab claw; the other has a smaller claw holding a gray rock. The limbs form an asymmetric but supported stance.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-008/0shot/attempt-01/records/20261121-204947-a-squat-green-frog-d44ac3fa/requests/0001/request.json) · [运行回执](runs/pair-008/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **89轮**。

![pair-008 Zero-shot 正侧上三视图](evaluation/renders/pair-008/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-008 Zero-shot 白底高清展示图](evaluation/renders/pair-008/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-008/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-008/0shot/hero.png) · [最终代码](runs/pair-008/0shot/attempt-01/records/20261121-204947-a-squat-green-frog-d44ac3fa/build.py)

[返回分组索引](#分组索引)

---

## pair-009

### 两个来源示例

| 示例A：model-021 | 示例B：model-029 |
|---|---|
| ![来源示例 model-021](examples/model-021/hero-public.png) | ![来源示例 model-029](examples/model-029/hero-public.png) |

**示例A原始描述**

```text
A red steam locomotive with a pale, grinning face and sharp teeth stands on eight long black spider legs. Its wheels are suspended above a short railway track. Two front legs reach forward, and black smoke rises from its chimney.
```

[原始代码](examples/model-021/build.py) · [公开原图](examples/model-021/hero-1024.avif)

**示例B原始描述**

```text
A long ochre diesel engine wears an angry gray face beneath two cab windows. A jointed metal arm rises from its roof and ends in a large two-pronged claw, held open above the front. Dark roof vents and black wheels line the body. The claw is supported by its rigid roof-mounted arm.
```

[原始代码](examples/model-029/build.py) · [公开原图](examples/model-029/hero-1024.avif)

### 组合任务的造型目标

```text
A red steam locomotive with a pale grinning face and sharp teeth stands on eight long black spider legs above a short railway track. A rigid jointed metal arm rises from its roof and ends in a large open two-pronged claw reaching over the front. Two spider legs reach forward and black smoke rises from the chimney.
```

### Two-shot：实际任务提示词

```text
A red steam locomotive with a pale grinning face and sharp teeth stands on eight long black spider legs above a short railway track. A rigid jointed metal arm rises from its roof and ends in a large open two-pronged claw reaching over the front. Two spider legs reach forward and black smoke rises from the chimney.
Refer to and use BOTH preceding examples: example A (model-021) and example B (model-029). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-009/2shot/attempt-01/records/20261121-173804-a-red-steam-locomotive-1a751cb0/requests/0001/request.json) · [运行回执](runs/pair-009/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **58轮**。

![pair-009 Two-shot 正侧上三视图](evaluation/renders/pair-009/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-009 Two-shot 白底高清展示图](evaluation/renders/pair-009/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-009/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-009/2shot/hero.png) · [最终代码](runs/pair-009/2shot/attempt-01/records/20261121-173804-a-red-steam-locomotive-1a751cb0/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A red steam locomotive with a pale grinning face and sharp teeth stands on eight long black spider legs above a short railway track. A rigid jointed metal arm rises from its roof and ends in a large open two-pronged claw reaching over the front. Two spider legs reach forward and black smoke rises from the chimney.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-009/0shot/attempt-01/records/20261121-210033-a-red-steam-locomotive-3aab4830/requests/0001/request.json) · [运行回执](runs/pair-009/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **68轮**。

![pair-009 Zero-shot 正侧上三视图](evaluation/renders/pair-009/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-009 Zero-shot 白底高清展示图](evaluation/renders/pair-009/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-009/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-009/0shot/hero.png) · [最终代码](runs/pair-009/0shot/attempt-01/records/20261121-210033-a-red-steam-locomotive-3aab4830/build.py)

[返回分组索引](#分组索引)

---

## pair-010

### 两个来源示例

| 示例A：model-022 | 示例B：model-027 |
|---|---|
| ![来源示例 model-022](examples/model-022/hero-public.png) | ![来源示例 model-027](examples/model-027/hero-public.png) |

**示例A原始描述**

```text
A square green creature with four short legs rides in a gray minecart. Behind it is a second minecart carrying a red-and-white cube. Both carts sit on a short track beside a blocky patch of grass.
```

[原始代码](examples/model-022/build.py) · [公开原图](examples/model-022/hero-1024.avif)

**示例B原始描述**

```text
A little blue engine with a cheerful face pulls one low wagon loaded with colorful toy blocks and a tiny teddy bear. The engine has a black chimney and a red lower frame. Engine and wagon sit in a straight line on a shared narrow base, with fixed decorative wheels underneath.
```

[原始代码](examples/model-027/build.py) · [公开原图](examples/model-027/hero-1024.avif)

### 组合任务的造型目标

```text
A little blue engine with a cheerful face, black chimney, and red lower frame pulls two gray minecarts on a shared straight railway base. A square green creature with four short legs rides in the first cart. The second carries a red-and-white cube, colorful toy blocks, and a tiny teddy bear. A blocky grass patch borders the track.
```

### Two-shot：实际任务提示词

```text
A little blue engine with a cheerful face, black chimney, and red lower frame pulls two gray minecarts on a shared straight railway base. A square green creature with four short legs rides in the first cart. The second carries a red-and-white cube, colorful toy blocks, and a tiny teddy bear. A blocky grass patch borders the track.
Refer to and use BOTH preceding examples: example A (model-022) and example B (model-027). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-010/2shot/attempt-01/records/20261121-173856-a-little-blue-engine-97e0e5f8/requests/0001/request.json) · [运行回执](runs/pair-010/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **24轮**。

![pair-010 Two-shot 正侧上三视图](evaluation/renders/pair-010/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-010 Two-shot 白底高清展示图](evaluation/renders/pair-010/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-010/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-010/2shot/hero.png) · [最终代码](runs/pair-010/2shot/attempt-01/records/20261121-173856-a-little-blue-engine-97e0e5f8/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A little blue engine with a cheerful face, black chimney, and red lower frame pulls two gray minecarts on a shared straight railway base. A square green creature with four short legs rides in the first cart. The second carries a red-and-white cube, colorful toy blocks, and a tiny teddy bear. A blocky grass patch borders the track.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-010/0shot/attempt-01/records/20261121-210348-a-little-blue-engine-4046253f/requests/0001/request.json) · [运行回执](runs/pair-010/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **96轮**。

![pair-010 Zero-shot 正侧上三视图](evaluation/renders/pair-010/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-010 Zero-shot 白底高清展示图](evaluation/renders/pair-010/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-010/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-010/0shot/hero.png) · [最终代码](runs/pair-010/0shot/attempt-01/records/20261121-210348-a-little-blue-engine-4046253f/build.py)

[返回分组索引](#分组索引)

---

## pair-011

### 两个来源示例

| 示例A：model-024 | 示例B：model-030 |
|---|---|
| ![来源示例 model-024](examples/model-024/hero-public.png) | ![来源示例 model-030](examples/model-030/hero-public.png) |

**示例A原始描述**

```text
A tiny red locomotive has a blue funnel, yellow boiler details, and a green circular front. A pink pig in a purple cap sits in the open cab. Four small wheels stand directly on the base, without rails, giving the engine the appearance of a miniature ride-on train.
```

[原始代码](examples/model-024/build.py) · [公开原图](examples/model-024/hero-1024.avif)

**示例B原始描述**

```text
A toy steam locomotive with a face on the front of its boiler and a tall, flared chimney pulls a small caboose. The locomotive has round wheels, but the caboose has four large square wheels, each resting on a flat edge.
```

[原始代码](examples/model-030/build.py) · [公开原图](examples/model-030/hero-1024.avif)

### 组合任务的造型目标

```text
A tiny red locomotive with a blue funnel, yellow boiler details, and a green circular front pulls a small caboose. A pink pig in a purple cap sits in the engine's open cab. The locomotive has four round wheels, while the caboose has four large square wheels resting on flat edges. Both vehicles stand on a shared base without rails.
```

### Two-shot：实际任务提示词

```text
A tiny red locomotive with a blue funnel, yellow boiler details, and a green circular front pulls a small caboose. A pink pig in a purple cap sits in the engine's open cab. The locomotive has four round wheels, while the caboose has four large square wheels resting on flat edges. Both vehicles stand on a shared base without rails.
Refer to and use BOTH preceding examples: example A (model-024) and example B (model-030). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-011/2shot/attempt-02/records/20261122-172052-a-tiny-red-locomotive-edc58727/requests/0001/request.json) · [运行回执](runs/pair-011/2shot/attempt-02/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **69轮**。

![pair-011 Two-shot 正侧上三视图](evaluation/renders/pair-011/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-011 Two-shot 白底高清展示图](evaluation/renders/pair-011/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-011/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-011/2shot/hero.png) · [最终代码](runs/pair-011/2shot/attempt-02/records/20261122-172052-a-tiny-red-locomotive-edc58727/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A tiny red locomotive with a blue funnel, yellow boiler details, and a green circular front pulls a small caboose. A pink pig in a purple cap sits in the engine's open cab. The locomotive has four round wheels, while the caboose has four large square wheels resting on flat edges. Both vehicles stand on a shared base without rails.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-011/0shot/attempt-01/records/20261121-210531-a-tiny-red-locomotive-c72d1633/requests/0001/request.json) · [运行回执](runs/pair-011/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **80轮**。

![pair-011 Zero-shot 正侧上三视图](evaluation/renders/pair-011/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-011 Zero-shot 白底高清展示图](evaluation/renders/pair-011/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-011/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-011/0shot/hero.png) · [最终代码](runs/pair-011/0shot/attempt-01/records/20261121-210531-a-tiny-red-locomotive-c72d1633/build.py)

[返回分组索引](#分组索引)

---

## pair-012

### 两个来源示例

| 示例A：model-023 | 示例B：model-066 |
|---|---|
| ![来源示例 model-023](examples/model-023/hero-public.png) | ![来源示例 model-066](examples/model-066/hero-public.png) |

**示例A原始描述**

```text
A toy locomotive and one little wagon are assembled from bold red, yellow, blue, and green geometric blocks. Rounded stacks form the boiler and chimney, while a square block becomes the cab. Both vehicles sit on a shared low base with decorative black wheels. The chunky shapes make it look like a wooden toddler toy rebuilt in bricks.
```

[原始代码](examples/model-023/build.py) · [公开原图](examples/model-023/hero-1024.avif)

**示例B原始描述**

```text
A small tree with a rounded green canopy bears three yellow money bags instead of fruit. Each bag has a narrow tied neck and hangs from a different branch. A little shovel rests beside a freshly dug hole at the base of the trunk.
```

[原始代码](examples/model-066/build.py) · [公开原图](examples/model-066/hero-1024.avif)

### 组合任务的造型目标

```text
A chunky toy locomotive and low wagon are built from bold red, yellow, blue, and green geometric blocks on a shared base with decorative black wheels. The wagon carries a small tree with a rounded green canopy bearing three yellow money bags instead of fruit. Each tied-neck bag hangs from a different branch, and a little shovel rests beside the tree trunk.
```

### Two-shot：实际任务提示词

```text
A chunky toy locomotive and low wagon are built from bold red, yellow, blue, and green geometric blocks on a shared base with decorative black wheels. The wagon carries a small tree with a rounded green canopy bearing three yellow money bags instead of fruit. Each tied-neck bag hangs from a different branch, and a little shovel rests beside the tree trunk.
Refer to and use BOTH preceding examples: example A (model-023) and example B (model-066). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-012/2shot/attempt-01/records/20261121-175122-a-chunky-toy-locomotive-d1e1ac75/requests/0001/request.json) · [运行回执](runs/pair-012/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **43轮**。

![pair-012 Two-shot 正侧上三视图](evaluation/renders/pair-012/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-012 Two-shot 白底高清展示图](evaluation/renders/pair-012/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-012/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-012/2shot/hero.png) · [最终代码](runs/pair-012/2shot/attempt-01/records/20261121-175122-a-chunky-toy-locomotive-d1e1ac75/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A chunky toy locomotive and low wagon are built from bold red, yellow, blue, and green geometric blocks on a shared base with decorative black wheels. The wagon carries a small tree with a rounded green canopy bearing three yellow money bags instead of fruit. Each tied-neck bag hangs from a different branch, and a little shovel rests beside the tree trunk.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-012/0shot/attempt-01/records/20261121-213237-a-chunky-toy-locomotive-a87e87c2/requests/0001/request.json) · [运行回执](runs/pair-012/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

**没有最终三视图。** 运行 **100轮**，结束原因：`max_turns`；未最终导出，不计为完成。

[查看最后保存的过程图（非最终三视图）](runs/pair-012/0shot/attempt-01/records/20261121-213237-a-chunky-toy-locomotive-a87e87c2/out/build.png)

[返回分组索引](#分组索引)

---

## pair-013

### 两个来源示例

| 示例A：model-051 | 示例B：model-059 |
|---|---|
| ![来源示例 model-051](examples/model-051/hero-public.png) | ![来源示例 model-059](examples/model-059/hero-public.png) |

**示例A原始描述**

```text
A small underground home is built into a grassy hill. A round green door sits beneath an arched brick surround, with small round windows on either side. Flowers border the path, and a little chimney emerges directly from the grass-covered roof.
```

[原始代码](examples/model-051/build.py) · [公开原图](examples/model-051/hero-1024.avif)

**示例B原始描述**

```text
A tiny rectangular house is built almost entirely from brown dirt blocks, with green grass covering its flat roof. A wooden door interrupts the otherwise crude facade. The open back reveals a red bed, a crafting table, and one wall-mounted torch packed beneath a ceiling barely higher than the occupant’s head.
```

[原始代码](examples/model-059/build.py) · [公开原图](examples/model-059/hero-1024.avif)

### 组合任务的造型目标

```text
A tiny underground home is built into a grassy hill with a round green door beneath an arched brick surround and small round windows on either side. Brown dirt blocks form the walls beneath the grass-covered roof and little chimney. The open back reveals a red bed, a crafting table, and a wall-mounted torch under a low ceiling. Flowers border the front path.
```

### Two-shot：实际任务提示词

```text
A tiny underground home is built into a grassy hill with a round green door beneath an arched brick surround and small round windows on either side. Brown dirt blocks form the walls beneath the grass-covered roof and little chimney. The open back reveals a red bed, a crafting table, and a wall-mounted torch under a low ceiling. Flowers border the front path.
Refer to and use BOTH preceding examples: example A (model-051) and example B (model-059). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-013/2shot/attempt-02/records/20261122-172052-a-tiny-underground-home-3554b75d/requests/0001/request.json) · [运行回执](runs/pair-013/2shot/attempt-02/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **36轮**。

![pair-013 Two-shot 正侧上三视图](evaluation/renders/pair-013/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-013 Two-shot 白底高清展示图](evaluation/renders/pair-013/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-013/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-013/2shot/hero.png) · [最终代码](runs/pair-013/2shot/attempt-02/records/20261122-172052-a-tiny-underground-home-3554b75d/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A tiny underground home is built into a grassy hill with a round green door beneath an arched brick surround and small round windows on either side. Brown dirt blocks form the walls beneath the grass-covered roof and little chimney. The open back reveals a red bed, a crafting table, and a wall-mounted torch under a low ceiling. Flowers border the front path.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-013/0shot/attempt-01/records/20261121-220140-a-tiny-underground-home-1b9437dc/requests/0001/request.json) · [运行回执](runs/pair-013/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **64轮**。

![pair-013 Zero-shot 正侧上三视图](evaluation/renders/pair-013/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-013 Zero-shot 白底高清展示图](evaluation/renders/pair-013/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-013/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-013/0shot/hero.png) · [最终代码](runs/pair-013/0shot/attempt-01/records/20261121-220140-a-tiny-underground-home-1b9437dc/build.py)

[返回分组索引](#分组索引)

---

## pair-014

### 两个来源示例

| 示例A：model-052 | 示例B：model-054 |
|---|---|
| ![来源示例 model-052](examples/model-052/hero-public.png) | ![来源示例 model-054](examples/model-054/hero-public.png) |

**示例A原始描述**

```text
A slender pink skyscraper widens abruptly into an enormous angular laboratory at the top. The upper structure has an open notch like the jaws of a wrench. Tall blue-green window strips run up the tower below the projecting roof.
```

[原始代码](examples/model-052/build.py) · [公开原图](examples/model-052/hero-1024.avif)

**示例B原始描述**

```text
A little doughnut shop is dwarfed by its rooftop mascot: a smiling boy with a sculpted quiff, blue overalls, and one arm raised. He holds an enormous ring-shaped doughnut above his head. Broad serving windows run beneath the oversized figure.
```

[原始代码](examples/model-054/build.py) · [公开原图](examples/model-054/hero-1024.avif)

### 组合任务的造型目标

```text
A tiny doughnut shop forms the ground floor of a slender pink skyscraper. Broad serving windows face the street, and a smiling boy mascot in blue overalls holds an enormous ring-shaped doughnut above the shop entrance. Blue-green window strips rise up the tower to an oversized angular laboratory at the top, with an open notch shaped like a wrench's jaws.
```

### Two-shot：实际任务提示词

```text
A tiny doughnut shop forms the ground floor of a slender pink skyscraper. Broad serving windows face the street, and a smiling boy mascot in blue overalls holds an enormous ring-shaped doughnut above the shop entrance. Blue-green window strips rise up the tower to an oversized angular laboratory at the top, with an open notch shaped like a wrench's jaws.
Refer to and use BOTH preceding examples: example A (model-052) and example B (model-054). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-014/2shot/attempt-02/records/20261122-172052-a-tiny-doughnut-shop-edeb8b50/requests/0001/request.json) · [运行回执](runs/pair-014/2shot/attempt-02/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **63轮**。

![pair-014 Two-shot 正侧上三视图](evaluation/renders/pair-014/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-014 Two-shot 白底高清展示图](evaluation/renders/pair-014/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-014/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-014/2shot/hero.png) · [最终代码](runs/pair-014/2shot/attempt-02/records/20261122-172052-a-tiny-doughnut-shop-edeb8b50/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A tiny doughnut shop forms the ground floor of a slender pink skyscraper. Broad serving windows face the street, and a smiling boy mascot in blue overalls holds an enormous ring-shaped doughnut above the shop entrance. Blue-green window strips rise up the tower to an oversized angular laboratory at the top, with an open notch shaped like a wrench's jaws.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-014/0shot/attempt-01/records/20261121-220718-a-tiny-doughnut-shop-d744b2c2/requests/0001/request.json) · [运行回执](runs/pair-014/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **66轮**。

![pair-014 Zero-shot 正侧上三视图](evaluation/renders/pair-014/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-014 Zero-shot 白底高清展示图](evaluation/renders/pair-014/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-014/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-014/0shot/hero.png) · [最终代码](runs/pair-014/0shot/attempt-01/records/20261121-220718-a-tiny-doughnut-shop-d744b2c2/build.py)

[返回分组索引](#分组索引)

---

## pair-015

### 两个来源示例

| 示例A：model-053 | 示例B：model-067 |
|---|---|
| ![来源示例 model-053](examples/model-053/hero-public.png) | ![来源示例 model-067](examples/model-067/hero-public.png) |

**示例A原始描述**

```text
A weathered cream-colored farmhouse stands alone on a flat patch of dry ground. It has a steep dark roof, a small front porch, and uneven wooden siding. A tall, spindly farm windmill stands beside it, emphasizing the emptiness around the house.
```

[原始代码](examples/model-053/build.py) · [公开原图](examples/model-053/hero-1024.avif)

**示例B原始描述**

```text
A twisting gray tornado narrows to a thin point above a patch of churning water. Three small sharks protrude from different heights of the funnel, their bodies tilted in different directions. White bellies, fins, and open jaws break up the spiraling gray bands, beneath a broad cap of storm clouds.
```

[原始代码](examples/model-067/build.py) · [公开原图](examples/model-067/hero-1024.avif)

### 组合任务的造型目标

```text
A weathered cream-colored farmhouse with a steep dark roof, small front porch, and uneven wooden siding stands on dry ground beside a tall spindly farm windmill. Nearby, a twisting gray waterspout rises from churning water beneath a broad cap of storm clouds. Three small sharks protrude at different heights and angles from the funnel, showing white bellies, fins, and open jaws.
```

### Two-shot：实际任务提示词

```text
A weathered cream-colored farmhouse with a steep dark roof, small front porch, and uneven wooden siding stands on dry ground beside a tall spindly farm windmill. Nearby, a twisting gray waterspout rises from churning water beneath a broad cap of storm clouds. Three small sharks protrude at different heights and angles from the funnel, showing white bellies, fins, and open jaws.
Refer to and use BOTH preceding examples: example A (model-053) and example B (model-067). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-015/2shot/attempt-02/records/20261122-172052-a-weathered-cream-colore-e2492635/requests/0001/request.json) · [运行回执](runs/pair-015/2shot/attempt-02/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **76轮**。

![pair-015 Two-shot 正侧上三视图](evaluation/renders/pair-015/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-015 Two-shot 白底高清展示图](evaluation/renders/pair-015/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-015/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-015/2shot/hero.png) · [最终代码](runs/pair-015/2shot/attempt-02/records/20261122-172052-a-weathered-cream-colore-e2492635/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A weathered cream-colored farmhouse with a steep dark roof, small front porch, and uneven wooden siding stands on dry ground beside a tall spindly farm windmill. Nearby, a twisting gray waterspout rises from churning water beneath a broad cap of storm clouds. Three small sharks protrude at different heights and angles from the funnel, showing white bellies, fins, and open jaws.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-015/0shot/attempt-01/records/20261121-220923-a-weathered-cream-colore-b1c86fbc/requests/0001/request.json) · [运行回执](runs/pair-015/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **60轮**。

![pair-015 Zero-shot 正侧上三视图](evaluation/renders/pair-015/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-015 Zero-shot 白底高清展示图](evaluation/renders/pair-015/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-015/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-015/0shot/hero.png) · [最终代码](runs/pair-015/0shot/attempt-01/records/20261121-220923-a-weathered-cream-colore-b1c86fbc/build.py)

[返回分组索引](#分组索引)

---

## pair-016

### 两个来源示例

| 示例A：model-057 | 示例B：model-058 |
|---|---|
| ![来源示例 model-057](examples/model-057/hero-public.png) | ![来源示例 model-058](examples/model-058/hero-public.png) |

**示例A原始描述**

```text
A black-clad spy hangs facedown on a thin cable inside a white computer vault. His body is stretched horizontally just above the tiled floor, with his arms extended to either side. The cable enters through an open ceiling hatch. A single computer terminal stands against the wall beyond his outstretched hands.
```

[原始代码](examples/model-057/build.py) · [公开原图](examples/model-057/hero-1024.avif)

**示例B原始描述**

```text
A narrow office has a ceiling so low that its employees must bend almost double. A man stoops in the doorway while a woman hunches behind a desk. Filing cabinets nearly touch the ceiling, and a hanging light leaves scarcely any room above the workers' heads. The open side reveals the room's absurdly compressed height.
```

[原始代码](examples/model-058/build.py) · [公开原图](examples/model-058/hero-1024.avif)

### 组合任务的造型目标

```text
A black-clad spy hangs facedown on a thin cable through an open hatch into an office with an absurdly low ceiling. His body stretches horizontally just above the white tiled floor toward a computer terminal. A man bends double in the doorway and a woman hunches behind a desk, with filing cabinets almost touching the ceiling. The front is open to show the scene.
```

### Two-shot：实际任务提示词

```text
A black-clad spy hangs facedown on a thin cable through an open hatch into an office with an absurdly low ceiling. His body stretches horizontally just above the white tiled floor toward a computer terminal. A man bends double in the doorway and a woman hunches behind a desk, with filing cabinets almost touching the ceiling. The front is open to show the scene.
Refer to and use BOTH preceding examples: example A (model-057) and example B (model-058). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-016/2shot/attempt-01/records/20261121-180234-a-black-clad-spy-086def9a/requests/0001/request.json) · [运行回执](runs/pair-016/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **76轮**。

![pair-016 Two-shot 正侧上三视图](evaluation/renders/pair-016/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-016 Two-shot 白底高清展示图](evaluation/renders/pair-016/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-016/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-016/2shot/hero.png) · [最终代码](runs/pair-016/2shot/attempt-01/records/20261121-180234-a-black-clad-spy-086def9a/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A black-clad spy hangs facedown on a thin cable through an open hatch into an office with an absurdly low ceiling. His body stretches horizontally just above the white tiled floor toward a computer terminal. A man bends double in the doorway and a woman hunches behind a desk, with filing cabinets almost touching the ceiling. The front is open to show the scene.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-016/0shot/attempt-01/records/20261121-221348-a-black-clad-spy-cac4b92a/requests/0001/request.json) · [运行回执](runs/pair-016/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **81轮**。

![pair-016 Zero-shot 正侧上三视图](evaluation/renders/pair-016/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-016 Zero-shot 白底高清展示图](evaluation/renders/pair-016/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-016/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-016/0shot/hero.png) · [最终代码](runs/pair-016/0shot/attempt-01/records/20261121-221348-a-black-clad-spy-cac4b92a/build.py)

[返回分组索引](#分组索引)

---

## pair-017

### 两个来源示例

| 示例A：model-031 | 示例B：model-048 |
|---|---|
| ![来源示例 model-031](examples/model-031/hero-public.png) | ![来源示例 model-048](examples/model-048/hero-public.png) |

**示例A原始描述**

```text
A small yellow, cube-bodied robot on black caterpillar tracks holds a worn brown boot with a green seedling growing from it. Its binocular-shaped eyes tilt down toward the plant, and one metal hand gently supports the boot’s toe.
```

[原始代码](examples/model-031/build.py) · [公开原图](examples/model-031/hero-1024.avif)

**示例B原始描述**

```text
A lava lamp has a tall clear chamber tapering toward a gray cap. Pink blobs occupy different heights inside, with a large mass at the bottom and a smaller rounded blob near the top. A narrow waist connects the chamber to a wide, flared gray base.
```

[原始代码](examples/model-048/build.py) · [公开原图](examples/model-048/hero-1024.avif)

### 组合任务的造型目标

```text
A small yellow cube-bodied robot on black caterpillar tracks holds a lava lamp carefully in both metal hands. His binocular eyes tilt toward its tall transparent chamber, where pink blobs float at different heights beneath a gray cap. The lamp has a narrow waist and wide flared gray base resting between the robot's hands.
```

### Two-shot：实际任务提示词

```text
A small yellow cube-bodied robot on black caterpillar tracks holds a lava lamp carefully in both metal hands. His binocular eyes tilt toward its tall transparent chamber, where pink blobs float at different heights beneath a gray cap. The lamp has a narrow waist and wide flared gray base resting between the robot's hands.
Refer to and use BOTH preceding examples: example A (model-031) and example B (model-048). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-017/2shot/attempt-01/records/20261121-182507-a-small-yellow-cube-e519f37a/requests/0001/request.json) · [运行回执](runs/pair-017/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **41轮**。

![pair-017 Two-shot 正侧上三视图](evaluation/renders/pair-017/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-017 Two-shot 白底高清展示图](evaluation/renders/pair-017/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-017/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-017/2shot/hero.png) · [最终代码](runs/pair-017/2shot/attempt-01/records/20261121-182507-a-small-yellow-cube-e519f37a/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A small yellow cube-bodied robot on black caterpillar tracks holds a lava lamp carefully in both metal hands. His binocular eyes tilt toward its tall transparent chamber, where pink blobs float at different heights beneath a gray cap. The lamp has a narrow waist and wide flared gray base resting between the robot's hands.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-017/0shot/attempt-01/records/20261121-221821-a-small-yellow-cube-83dbbe94/requests/0001/request.json) · [运行回执](runs/pair-017/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **91轮**。

![pair-017 Zero-shot 正侧上三视图](evaluation/renders/pair-017/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-017 Zero-shot 白底高清展示图](evaluation/renders/pair-017/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-017/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-017/0shot/hero.png) · [最终代码](runs/pair-017/0shot/attempt-01/records/20261121-221821-a-small-yellow-cube-83dbbe94/build.py)

[返回分组索引](#分组索引)

---

## pair-018

### 两个来源示例

| 示例A：model-043 | 示例B：model-072 |
|---|---|
| ![来源示例 model-043](examples/model-043/hero-public.png) | ![来源示例 model-072](examples/model-072/hero-public.png) |

**示例A原始描述**

```text
A bright-blue balloon-dog sculpture stands on a white plinth. Its rounded segments pinch together at the joints, with a long muzzle, two upright ears, and a raised tail.
```

[原始代码](examples/model-043/build.py) · [公开原图](examples/model-043/hero-1024.avif)

**示例B原始描述**

```text
A gray cat has a rectangular tan pastry body with pink frosting. Its short legs and tail stick out around the pastry. A six-color rainbow streams behind it, stepping down to support the cat above a small dark base dotted with white stars.
```

[原始代码](examples/model-072/build.py) · [公开原图](examples/model-072/hero-1024.avif)

### 组合任务的造型目标

```text
A bright-blue balloon dog has a rectangular tan pastry body topped with pink frosting. Rounded blue legs, a long muzzle, two upright ears, and a raised tail pinch together at the joints. A six-color rainbow streams behind it and steps down to support the sculpture above a small dark base dotted with white stars.
```

### Two-shot：实际任务提示词

```text
A bright-blue balloon dog has a rectangular tan pastry body topped with pink frosting. Rounded blue legs, a long muzzle, two upright ears, and a raised tail pinch together at the joints. A six-color rainbow streams behind it and steps down to support the sculpture above a small dark base dotted with white stars.
Refer to and use BOTH preceding examples: example A (model-043) and example B (model-072). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-018/2shot/attempt-01/records/20261121-182947-a-bright-blue-balloon-f219c7b8/requests/0001/request.json) · [运行回执](runs/pair-018/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **32轮**。

![pair-018 Two-shot 正侧上三视图](evaluation/renders/pair-018/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-018 Two-shot 白底高清展示图](evaluation/renders/pair-018/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-018/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-018/2shot/hero.png) · [最终代码](runs/pair-018/2shot/attempt-01/records/20261121-182947-a-bright-blue-balloon-f219c7b8/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A bright-blue balloon dog has a rectangular tan pastry body topped with pink frosting. Rounded blue legs, a long muzzle, two upright ears, and a raised tail pinch together at the joints. A six-color rainbow streams behind it and steps down to support the sculpture above a small dark base dotted with white stars.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-018/0shot/attempt-01/records/20261121-225538-a-bright-blue-balloon-f2261102/requests/0001/request.json) · [运行回执](runs/pair-018/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **69轮**。

![pair-018 Zero-shot 正侧上三视图](evaluation/renders/pair-018/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-018 Zero-shot 白底高清展示图](evaluation/renders/pair-018/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-018/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-018/0shot/hero.png) · [最终代码](runs/pair-018/0shot/attempt-01/records/20261121-225538-a-bright-blue-balloon-f2261102/build.py)

[返回分组索引](#分组索引)

---

## pair-019

### 两个来源示例

| 示例A：model-071 | 示例B：model-076 |
|---|---|
| ![来源示例 model-071](examples/model-071/hero-public.png) | ![来源示例 model-076](examples/model-076/hero-public.png) |

**示例A原始描述**

```text
A pelican riding a bicycle.
```

[原始代码](examples/model-071/build.py) · [公开原图](examples/model-071/hero-1024.avif)

**示例B原始描述**

```text
A bright-green frog rides a red unicycle with its long feet resting on opposite pedals. Its round eyes rise above a broad smiling mouth, and its bent arms reach forward for balance. The single black wheel touches a small base, with a short clear brace securing the frame so the frog remains upright.
```

[原始代码](examples/model-076/build.py) · [公开原图](examples/model-076/hero-1024.avif)

### 组合任务的造型目标

```text
A pelican rides a red unicycle with its feet on opposite pedals and its wings extended for balance. The single black wheel touches a small base and a discreet clear brace supports the frame. A bright-green frog with round raised eyes stands beside the unicycle on the same base, looking up at the rider.
```

### Two-shot：实际任务提示词

```text
A pelican rides a red unicycle with its feet on opposite pedals and its wings extended for balance. The single black wheel touches a small base and a discreet clear brace supports the frame. A bright-green frog with round raised eyes stands beside the unicycle on the same base, looking up at the rider.
Refer to and use BOTH preceding examples: example A (model-071) and example B (model-076). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-019/2shot/attempt-01/records/20261121-185323-a-pelican-rides-a-da77ad06/requests/0001/request.json) · [运行回执](runs/pair-019/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **36轮**。

![pair-019 Two-shot 正侧上三视图](evaluation/renders/pair-019/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-019 Two-shot 白底高清展示图](evaluation/renders/pair-019/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-019/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-019/2shot/hero.png) · [最终代码](runs/pair-019/2shot/attempt-01/records/20261121-185323-a-pelican-rides-a-da77ad06/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A pelican rides a red unicycle with its feet on opposite pedals and its wings extended for balance. The single black wheel touches a small base and a discreet clear brace supports the frame. A bright-green frog with round raised eyes stands beside the unicycle on the same base, looking up at the rider.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-019/0shot/attempt-01/records/20261121-225615-a-pelican-rides-a-7555a1a7/requests/0001/request.json) · [运行回执](runs/pair-019/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **96轮**。

![pair-019 Zero-shot 正侧上三视图](evaluation/renders/pair-019/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-019 Zero-shot 白底高清展示图](evaluation/renders/pair-019/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-019/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-019/0shot/hero.png) · [最终代码](runs/pair-019/0shot/attempt-01/records/20261121-225615-a-pelican-rides-a-7555a1a7/build.py)

[返回分组索引](#分组索引)

---

## pair-020

### 两个来源示例

| 示例A：model-069 | 示例B：model-070 |
|---|---|
| ![来源示例 model-069](examples/model-069/hero-public.png) | ![来源示例 model-070](examples/model-070/hero-public.png) |

**示例A原始描述**

```text
A fleshy purple sea anemone grips a low piece of coral rock. Rounded pink tentacles crowd its upper surface, bending outward around a small orange clownfish tucked between them.
```

[原始代码](examples/model-069/build.py) · [公开原图](examples/model-069/hero-1024.avif)

**示例B原始描述**

```text
A blue dolphin leaps above a brilliant turquoise sea, its pale belly turned away from the rainbow. A bright rainbow arches behind its back between soft white clouds. The dolphin’s tail curves back toward a little burst of white spray, while gentle blue waves fill the space beneath the rainbow.
```

[原始代码](examples/model-070/build.py) · [公开原图](examples/model-070/hero-1024.avif)

### 组合任务的造型目标

```text
A blue dolphin with a pale belly leaps over a fleshy purple sea anemone attached to a low coral rock. Rounded pink tentacles curl around a small orange clownfish beneath the dolphin. A bright rainbow arches behind the dolphin between soft white clouds, with gentle turquoise waves and a little burst of white spray supporting the scene.
```

### Two-shot：实际任务提示词

```text
A blue dolphin with a pale belly leaps over a fleshy purple sea anemone attached to a low coral rock. Rounded pink tentacles curl around a small orange clownfish beneath the dolphin. A bright rainbow arches behind the dolphin between soft white clouds, with gentle turquoise waves and a little burst of white spray supporting the scene.
Refer to and use BOTH preceding examples: example A (model-069) and example B (model-070). Use their Python implementations as starting references; reuse and adapt the relevant structures and construction techniques from each to build this new combined model. Modify their geometry, placement and connections to realize the target relationships; do not simply place the two unchanged models side by side.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-020/2shot/attempt-01/records/20261121-185514-a-blue-dolphin-with-f1e9be03/requests/0001/request.json) · [运行回执](runs/pair-020/2shot/attempt-01/receipt.json)

前文依次包含：示例A描述 → 示例A完整代码 → 示例B描述 → 示例B完整代码。

### Two-shot：三视图

已最终导出并通过程序验证；运行 **78轮**。

![pair-020 Two-shot 正侧上三视图](evaluation/renders/pair-020/2shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-020 Two-shot 白底高清展示图](evaluation/renders/pair-020/2shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-020/2shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-020/2shot/hero.png) · [最终代码](runs/pair-020/2shot/attempt-01/records/20261121-185514-a-blue-dolphin-with-f1e9be03/build.py)

[返回分组索引](#分组索引)

### Zero-shot：实际任务提示词

```text
A blue dolphin with a pale belly leaps over a fleshy purple sea anemone attached to a low coral rock. Rounded pink tentacles curl around a small orange clownfish beneath the dolphin. A bright rainbow arches behind the dolphin between soft white clouds, with gentle turquoise waves and a little burst of white spray supporting the scene.
Use at most 400 parts. Validate, render and inspect, then finalize.
```

[实际首次请求：含完整上下文及工具](runs/pair-020/0shot/attempt-01/records/20261121-225855-a-blue-dolphin-with-af7097af/requests/0001/request.json) · [运行回执](runs/pair-020/0shot/attempt-01/receipt.json)

### Zero-shot：三视图

已最终导出并通过程序验证；运行 **74轮**。

![pair-020 Zero-shot 正侧上三视图](evaluation/renders/pair-020/0shot/three_views.png)

**白底高清展示图（3072×3072）**

![pair-020 Zero-shot 白底高清展示图](evaluation/renders/pair-020/0shot/hero.png)

[原尺寸三视图](evaluation/renders/pair-020/0shot/three_views.png) · [白底高清展示图](evaluation/renders/pair-020/0shot/hero.png) · [最终代码](runs/pair-020/0shot/attempt-01/records/20261121-225855-a-blue-dolphin-with-af7097af/build.py)

[返回分组索引](#分组索引)
