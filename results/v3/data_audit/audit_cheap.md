## checker unit tests (connectivity + Gurobi)
- single ground brick: expected None, gurobi None OK; connectivity None; replay []
- stack: expected None, gurobi None OK; connectivity None; replay []
- bridge: expected None, gurobi None OK; connectivity None; replay []
- hung from above, balanced: expected None, gurobi None OK; connectivity None; replay []
- hung brick z=1: expected None, gurobi None OK; connectivity None; replay [(3, 'unsupported')]
- overlap: expected collision, gurobi collision OK; connectivity collision; replay [(1, 'collision')]
- out of grid: expected out_of_bounds, gurobi out_of_bounds OK; connectivity out_of_bounds; replay [(0, 'out_of_bounds')]
- z=20: expected out_of_bounds, gurobi out_of_bounds OK; connectivity out_of_bounds; replay [(0, 'out_of_bounds')]
- bad dims: expected format, gurobi format OK; connectivity format; replay [(0, 'dims')]
- prose: expected format, gurobi format OK; connectivity format; replay [(0, 'format')]
- floating: expected floating, gurobi floating OK; connectivity floating; replay [(1, 'unsupported')]
- two floating joined: expected unstable, gurobi unstable OK; connectivity unstable; replay [(1, 'unsupported')]
- heavy cantilever: expected unstable, gurobi unstable OK; connectivity None; replay []

## targets: rows 3789; decoded target == file target 3789; == dataset raw 3789; ends with <|im_end|> 3789; unique structures 3789
strict parse {'strict_ok': 3789}; connectivity-level check {'ok': 3789}; buckets {'medium': 2051, 'large': 927, 'small': 811}; classes {'chair': 739, 'table': 878, 'car': 573, 'bottle': 73, 'sofa': 466, 'bench': 246, 'bookshelf': 61, 'jar': 49, 'vessel': 252, 'bus': 122, 'bowl': 26, 'pot': 34, 'train': 58, 'bed': 27, 'birdhouse': 9, 'guitar': 122, 'tower': 18, 'basket': 10, 'piano': 17, 'mug': 6, 'camera': 3}
TRAIN 3789: n=3789; sequences with >=1 local violation 3260 (0.860); first reason {'unsupported': 3260}; z-nondecreasing 3789
   first-violation index p10/50/90 [ 6. 18. 52.]; relative position p10/50/90 [0.07 0.21 0.52]
   violating bricks / all bricks 34197/365282; by reason {'unsupported': 34197}; unsupported kinds {'hung_from_above': 34197}; >=2 violations 3051, >=33 101
per class: violating share, n | basket 0.60 (10); bed 0.89 (27); bench 0.96 (246); birdhouse 1.00 (9); bookshelf 0.67 (61); bottle 0.26 (73); bowl 0.85 (26); bus 0.58 (122); camera 1.00 (3); car 0.97 (573); chair 0.98 (739); guitar 0.50 (122); jar 0.84 (49); mug 0.67 (6); piano 0.82 (17); pot 0.59 (34); sofa 0.77 (466); table 0.99 (878); tower 0.61 (18); train 0.36 (58); vessel 0.60 (252)
by bucket: small 525/811; medium 1867/2051; large 868/927

## same replay on model outputs and eval90 references
eval90 reference: n=90; sequences with >=1 local violation 76 (0.844); first reason {'unsupported': 76}; z-nondecreasing 90
   first-violation index p10/50/90 [ 5.5 18.  39. ]; relative position p10/50/90 [0.06 0.15 0.42]
   violating bricks / all bricks 864/9399; by reason {'unsupported': 864}; unsupported kinds {'hung_from_above': 864}; >=2 violations 70, >=33 3
ep1 B0: n=270; sequences with >=1 local violation 240 (0.889); first reason {'unsupported': 140, 'collision': 100}; z-nondecreasing 270
   first-violation index p10/50/90 [ 4. 12. 49.]; relative position p10/50/90 [0.01 0.09 0.51]
   violating bricks / all bricks 16645/54982; by reason {'unsupported': 7431, 'collision': 5130, 'out_of_bounds': 4072, 'format': 10, 'dims': 2}; unsupported kinds {'truly_floating': 3457, 'hung_from_above': 3974}; >=2 violations 232, >=33 120
ep1 B50: n=270; sequences with >=1 local violation 125 (0.463); first reason {'collision': 28, 'unsupported': 93, 'out_of_bounds': 4}; z-nondecreasing 269
   first-violation index p10/50/90 [ 12.4  46.  117.4]; relative position p10/50/90 [0.1  0.39 0.79]
   violating bricks / all bricks 7002/38506; by reason {'collision': 1581, 'unsupported': 2661, 'out_of_bounds': 2756, 'format': 2, 'dims': 2}; unsupported kinds {'truly_floating': 1125, 'hung_from_above': 1510, 'order_only': 26}; >=2 violations 124, >=33 47
ep5 B0: n=270; sequences with >=1 local violation 255 (0.944); first reason {'unsupported': 178, 'collision': 76, 'dims': 1}; z-nondecreasing 270
   first-violation index p10/50/90 [ 6.  16.  47.6]; relative position p10/50/90 [0.05 0.15 0.53]
   violating bricks / all bricks 6647/35778; by reason {'unsupported': 4181, 'collision': 2346, 'dims': 6, 'out_of_bounds': 113, 'format': 1}; unsupported kinds {'truly_floating': 1419, 'hung_from_above': 2762}; >=2 violations 245, >=33 62
ep5 B50: n=270; sequences with >=1 local violation 184 (0.681); first reason {'unsupported': 152, 'collision': 32}; z-nondecreasing 269
   first-violation index p10/50/90 [11.3 34.  79.1]; relative position p10/50/90 [0.1 0.3 0.7]
   violating bricks / all bricks 3972/31707; by reason {'unsupported': 2514, 'collision': 1427, 'out_of_bounds': 28, 'format': 1, 'dims': 2}; unsupported kinds {'hung_from_above': 1841, 'truly_floating': 673}; >=2 violations 181, >=33 35