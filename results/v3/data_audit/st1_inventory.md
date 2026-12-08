generations 1535; gurobi ok 905, not ok 69 {None: 905, 'unstable': 66, 'checker_error': 3}; conn+eos 974
rejections 77264 {'unsupported': 56103, 'collision': 20625, 'out_of_bounds': 512, 'dims': 15, 'format': 9}; log step mismatches 0; prefix rebuild mismatches vs raw 0
recovered steps 18164; by seed {0: 4685, 1: 4693, 2: 4896, 3: 3890}
recovered steps by reason mix {'unsupported_only': 11534, 'hard_only': 4889, 'mixed': 1741}; last-rejected reason {'unsupported': 12546, 'collision': 5591, 'out_of_bounds': 16, 'dims': 8, 'format': 3}
unique (prompt,prefix,rejected,accepted) pairs 30808 {'unsupported': 22335, 'collision': 8384, 'out_of_bounds': 74, 'dims': 11, 'format': 4}
unique (prompt,prefix) contexts by reason {'unsupported': 13274, 'collision': 6608, 'out_of_bounds': 18, 'dims': 10, 'format': 4}; prompts 413; hard-reason pairs 8473 over 391 prompts, contexts 6630
hard pairs by class {'bowl': 922, 'birdhouse': 808, 'pot': 732, 'basket': 576, 'camera': 560, 'mug': 559, 'bed': 429, 'tower': 421, 'bookshelf': 395, 'bottle': 382, 'bus': 382, 'piano': 370, 'jar': 359, 'sofa': 293, 'vessel': 290, 'table': 252, 'car': 241, 'chair': 236, 'train': 161, 'bench': 98, 'guitar': 7}
hard pairs per prompt: median 17, max 96, top 10% of prompts hold 0.28
hard-only recovered steps inside a Gurobi-valid finished run 3864/4889; all recovered 13425/18164
accepted 79 prompts 79 classes {'guitar': 19, 'train': 16, 'sofa': 9, 'car': 8, 'tower': 8, 'bottle': 5, 'bookshelf': 4, 'chair': 3, 'table': 3, 'bus': 2, 'bed': 1, 'bench': 1}; first-round 29; pairs 92 over 50 prompts; physical 24/19 prompts {'unfinished:reject_exhausted': 22, 'gurobi_unstable': 2}; valid-but-not-recognised 68/45
physics-only same-prompt mixed outcomes: 274 prompts; with a FINISHED invalid negative: 57; all non-ok reasons {'reject_exhausted/None': 556, 'eos/None': 69, 'max_bricks/None': 5}
near-dup (90-degree rotation, translation, IoU>=1.0): pairs 0; clusters 79; {'bed': 1, 'bench': 1, 'bookshelf': 4, 'bus': 2, 'car': 8, 'chair': 3, 'guitar': 19, 'sofa': 9, 'table': 3, 'tower': 8, 'train': 16, 'bottle': 5}
near-dup (90-degree rotation, translation, IoU>=0.9): pairs 3; clusters 76; {'bed': 1, 'bench': 1, 'bookshelf': 4, 'bus': 2, 'car': 8, 'chair': 3, 'guitar': 17, 'sofa': 9, 'table': 3, 'tower': 8, 'train': 15, 'bottle': 5}
near-dup (90-degree rotation, translation, IoU>=0.8): pairs 15; clusters 70; {'bed': 1, 'bench': 1, 'bookshelf': 4, 'bus': 2, 'car': 8, 'chair': 3, 'guitar': 15, 'sofa': 9, 'table': 3, 'tower': 8, 'train': 11, 'bottle': 5}
near-dup (90-degree rotation, translation, IoU>=0.7): pairs 41; clusters 60; {'bed': 1, 'bench': 1, 'bookshelf': 4, 'bus': 2, 'car': 8, 'chair': 3, 'guitar': 12, 'sofa': 9, 'table': 3, 'tower': 8, 'train': 4, 'bottle': 5}
ST1 prompt ids overlap: E1 data 0, eval90+final42 0; E1 data overlap eval 0
positives vs eval90+final42 references: IoU>=0.9 1, >=0.8 4, max 0.93
positives identical to an E1 training structure: 0; identical to own reference: 0