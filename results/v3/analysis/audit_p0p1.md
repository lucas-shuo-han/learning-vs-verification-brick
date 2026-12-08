## P0 cells
|cell|n|prompts|rows/prompt|valid|invalid|unresolved|missing|
|---|---|---|---|---|---|---|---|
|m1 ep1 B0|270|90|[3]|29|241|0|0|
|m1 ep1 B1|270|90|[3]|36|233|1|0|
|m1 ep1 B10|270|90|[3]|87|182|1|0|
|m1 ep1 B50|270|90|[3]|130|135|5|0|
|m1 ep5 B0|270|90|[3]|18|251|1|0|
|m1 ep5 B1|270|90|[3]|28|242|0|0|
|m1 ep5 B10|270|90|[3]|68|202|0|0|
|m1 ep5 B50|270|90|[3]|92|178|0|0|
|m2 ep5 B0|126|42|[3]|9|117|0|0|
|m2 ep5 B50|126|42|[3]|36|90|0|0|

## P0 sensitivity (re-implemented bootstrap, numpy, new seed)
|unresolved as|train B50|verif ep1|verif ep5|interaction|
|---|---|---|---|---|
|all invalid|-0.141 [-0.219,-0.063]|+0.374 [+0.307,+0.441]|+0.274 [+0.207,+0.344]|-0.100 [-0.185,-0.015]|
|all valid|-0.159 [-0.237,-0.081]|+0.393 [+0.326,+0.459]|+0.270 [+0.204,+0.341]|-0.122 [-0.207,-0.037]|
|most negative interaction|-0.159 [-0.237,-0.081]|+0.393 [+0.326,+0.459]|+0.270 [+0.204,+0.341]|-0.122 [-0.207,-0.037]|
|least negative interaction|-0.141 [-0.219,-0.063]|+0.374 [+0.307,+0.441]|+0.274 [+0.207,+0.344]|-0.100 [-0.185,-0.015]|
marginal rates: ep1 B0 +0.107 [+0.070,+0.148]; ep1 B1 +0.133 [+0.096,+0.174]; ep1 B10 +0.322 [+0.267,+0.381]; ep1 B50 +0.481 [+0.419,+0.544]; ep5 B0 +0.067 [+0.033,+0.104]; ep5 B1 +0.104 [+0.067,+0.144]; ep5 B10 +0.252 [+0.193,+0.315]; ep5 B50 +0.341 [+0.270,+0.415]

## seeds (valid/90, B0 | B50)
ep1 s0: 6 | 40 ; s1: 12 | 47 ; s2: 11 | 43
ep5 s0: 3 | 28 ; s1: 7 | 33 ; s2: 8 | 31

## P1 B=50
### ep1
valid by stop reason: none: 129/145; step_cap: 1/90; budget_exhausted: 0/35
rejections p10/25/50/75/90 1/6/31/38/50
n_bricks (all) 44.8/72/96/150/275
fallback position 12.4/28/46/73/117
free lines after fallback 16/31/71/146/272
coverage (all) 0.177/0.425/1/1/1 mean 0.730
bricks by B: B0 58/73.2/117/223/439; B1 48/74/120/211/310; B10 46/72/106/207/364; B50 44.8/72/96/150/275
end: {'eos': 266, 'length': 3, 'max_bricks': 1} gurobi: {'collision': 104, 'None': 130, 'unstable': 12, 'out_of_bounds': 8, 'floating': 9, 'timeout': 5, 'format': 2}
step_cap rejection reasons {'collision': 790, 'unsupported': 2410, 'out_of_bounds': 99}; distinct candidates in the terminal stuck step 1/2/7/11/13.1
budget_exhausted rejection reasons {'collision': 494, 'unsupported': 1229, 'out_of_bounds': 27}
### ep5
valid by stop reason: none: 83/86; step_cap: 7/134; budget_exhausted: 2/50
rejections p10/25/50/75/90 3/25/32.5/45/50
n_bricks (all) 37/67/98.5/148/207
fallback position 11.3/17.8/34/60/79.1
free lines after fallback 25/36.8/75/127/183
coverage (all) 0.116/0.201/0.496/1/1 mean 0.558
bricks by B: B0 43.9/74.5/101/151/243; B1 38/70/103/145/208; B10 38/68/90/138/215; B50 37/67/98.5/148/207
end: {'eos': 270} gurobi: {'None': 92, 'collision': 158, 'floating': 12, 'unstable': 4, 'out_of_bounds': 2, 'format': 2}
step_cap rejection reasons {'unsupported': 4072, 'collision': 790, 'dims': 4, 'format': 5}; distinct candidates in the terminal stuck step 1/2/3/7/11.7
budget_exhausted rejection reasons {'collision': 520, 'unsupported': 1980}
ep5-ep1 step_cap: +0.163 [+0.096,+0.233]
ep5-ep1 budget_exhausted: +0.056 [-0.007,+0.119]
ep5-ep1 none: -0.219 [-0.289,-0.144]
ep5-ep1 rejections: +6.581 [+3.967,+9.237]
ep5-ep1 n_bricks: -25.181 [-46.807,-4.581]
ep5-ep1 n_bricks B0 : -71.126 [-105.511,-39.022]
ep1 B1 stop {'budget_exhausted': 247, 'none': 23}
ep5 B1 stop {'none': 11, 'budget_exhausted': 259}
ep1 B10 stop {'budget_exhausted': 181, 'none': 89}
ep5 B10 stop {'none': 51, 'budget_exhausted': 219}

## length (tertiles of pooled B50 n_bricks; post-treatment, descriptive)
[ 74. 129.]
ep1 [(74, 98), (34, 85), (22, 87)]
ep5 [(62, 90), (25, 89), (5, 91)]
ep5 rate reweighted to ep1 lengths: 0.356

## class (B50 valid/n; same prompts in both checkpoints)
bench: ep1 7/21 ep5 7/21
birdhouse: ep1 1/3 ep5 0/3
bookshelf: ep1 4/9 ep5 6/9
bottle: ep1 0/3 ep5 2/3
bowl: ep1 1/3 ep5 1/3
bus: ep1 4/6 ep5 5/6
camera: ep1 1/3 ep5 0/3
car: ep1 5/21 ep5 0/21
chair: ep1 24/51 ep5 10/51
guitar: ep1 8/12 ep5 11/12
pot: ep1 2/3 ep5 1/3
sofa: ep1 12/30 ep5 7/30
table: ep1 28/66 ep5 13/66
train: ep1 11/12 ep5 11/12
vessel: ep1 22/27 ep5 18/27
classes ep5<ep1: 8, = 3, > 4 of 15; macro gap -0.050
leave-one-class-out gap range -0.159..-0.110

## class concentration (POST-HOC, exploratory)
car/chair/sofa/table (56 prompts): train B50 -0.232 [-0.315,-0.149]; interaction -0.167 [-0.262,-0.077]; step_cap diff +0.220 [+0.131,+0.310]
other 11 (34 prompts): train B50 +0.010 [-0.127,+0.147]; interaction +0.010 [-0.147,+0.167]; step_cap diff +0.069 [-0.029,+0.167]
class-macro interaction -0.045

## stop reason by class group: ep1/ep5 none share: big4: 78/168/27/168; other: 67/102/59/102