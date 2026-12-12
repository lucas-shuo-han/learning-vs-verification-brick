"""Frozen Model pairs approved for the DeepSeek two-shot experiment."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUTPUT = ROOT / "output/icl-combine-model"
REVISION = "feecb33e7f2aa9d35e6e894c7333d44602c12ca0"


def task_prompt(spec: dict, condition: str) -> str:
    prompt = spec["target_prompt"]
    if condition == "2shot":
        a, b = spec["source_ids"]
        prompt += (
            f"\nRefer to and use BOTH preceding examples: example A ({a}) and "
            f"example B ({b}). Use their Python implementations as starting references; "
            "reuse and adapt the relevant structures and construction techniques from "
            "each to build this new combined model. Modify their geometry, placement "
            "and connections to realize the target relationships; do not simply place "
            "the two unchanged models side by side."
        )
    return (
        prompt + "\nUse at most 400 parts. Validate, render and inspect, then finalize."
    )


PAIRS = [
    (
        2,
        5,
        "A squat knight in bright-blue armor sits on a dark metal throne whose tall back, armrests, and legs are formed from overlapping sword blades. His helmet has two large ivory horns, and a broad shovel rests against one armrest like a sword. Three shallow stone steps lead up to the low dais below the throne.",
    ),
    (
        7,
        10,
        "A round blue penguin king in a red fur-trimmed robe and red cap with a white pom-pom rides a large smiling green blob. His yellow feet dangle above the ground, and he raises a wooden hammer larger than his body. The blob bulges beneath him with two round eyes and a broad red smile.",
    ),
    (
        6,
        9,
        "A white duck knight with severe black eyebrows stands on a curved black bench beneath an ornate arched streetlamp. He holds a green leek three times his height as a forward-pointing lance and carries a broad round leaf shield. Pale mushrooms grow beside one bench leg.",
    ),
    (
        35,
        39,
        "A small yellow turtle wizard wearing blue robes, a pointed blue hat, and thick round glasses sits astride a wooden broom beside a large crystal ball on an ornate stand. One hand grips the broom and the other points a golden wand with a red gem toward the ball. The broom's broad straw tail extends behind him, with discreet support beneath it.",
    ),
    (
        11,
        12,
        "A whimsical open-cockpit car has a sesame-seed hamburger bun body containing a brown patty, yellow cheese, and green lettuce. A giant yellow duck head with an orange beak forms the front, and four thick green pickle slices serve as wheels. A yellow sponge and a pink starfish sit side by side in the top-bun cockpit, with a black umbrella behind their seats.",
    ),
    (
        13,
        19,
        "A bright-yellow delivery spaceship has the rounded hull of a submarine, red-rimmed circular portholes, and a cluster of bent periscopes on top. Three red tail fins surround its rear engine, and a large propeller projects from the back. A long-haired pilot peers from an open upper hatch. A short solid gray cradle supports the belly.",
    ),
    (
        14,
        93,
        "A slender red dragon with a pale belly stands on the deck of a small red sailboat whose bow has a large lion-like head with yellow horns and a white mane. Beside the white sail, the dragon holds a mallet raised toward a round golden gong, gripping its rim with his other hand. Two antlers and long whiskers frame his face, and his tail coils on the deck.",
    ),
    (
        17,
        18,
        "A squat green frog mech stands on six short mechanical crab legs with broad webbed feet. Two bulbous eyes rise above its wide mouth cockpit, where a small frog pilot sits. One front arm ends in an enormous red crab claw; the other has a smaller claw holding a gray rock. The limbs form an asymmetric but supported stance.",
    ),
    (
        21,
        29,
        "A red steam locomotive with a pale grinning face and sharp teeth stands on eight long black spider legs above a short railway track. A rigid jointed metal arm rises from its roof and ends in a large open two-pronged claw reaching over the front. Two spider legs reach forward and black smoke rises from the chimney.",
    ),
    (
        22,
        27,
        "A little blue engine with a cheerful face, black chimney, and red lower frame pulls two gray minecarts on a shared straight railway base. A square green creature with four short legs rides in the first cart. The second carries a red-and-white cube, colorful toy blocks, and a tiny teddy bear. A blocky grass patch borders the track.",
    ),
    (
        24,
        30,
        "A tiny red locomotive with a blue funnel, yellow boiler details, and a green circular front pulls a small caboose. A pink pig in a purple cap sits in the engine's open cab. The locomotive has four round wheels, while the caboose has four large square wheels resting on flat edges. Both vehicles stand on a shared base without rails.",
    ),
    (
        23,
        66,
        "A chunky toy locomotive and low wagon are built from bold red, yellow, blue, and green geometric blocks on a shared base with decorative black wheels. The wagon carries a small tree with a rounded green canopy bearing three yellow money bags instead of fruit. Each tied-neck bag hangs from a different branch, and a little shovel rests beside the tree trunk.",
    ),
    (
        51,
        59,
        "A tiny underground home is built into a grassy hill with a round green door beneath an arched brick surround and small round windows on either side. Brown dirt blocks form the walls beneath the grass-covered roof and little chimney. The open back reveals a red bed, a crafting table, and a wall-mounted torch under a low ceiling. Flowers border the front path.",
    ),
    (
        52,
        54,
        "A tiny doughnut shop forms the ground floor of a slender pink skyscraper. Broad serving windows face the street, and a smiling boy mascot in blue overalls holds an enormous ring-shaped doughnut above the shop entrance. Blue-green window strips rise up the tower to an oversized angular laboratory at the top, with an open notch shaped like a wrench's jaws.",
    ),
    (
        53,
        67,
        "A weathered cream-colored farmhouse with a steep dark roof, small front porch, and uneven wooden siding stands on dry ground beside a tall spindly farm windmill. Nearby, a twisting gray waterspout rises from churning water beneath a broad cap of storm clouds. Three small sharks protrude at different heights and angles from the funnel, showing white bellies, fins, and open jaws.",
    ),
    (
        57,
        58,
        "A black-clad spy hangs facedown on a thin cable through an open hatch into an office with an absurdly low ceiling. His body stretches horizontally just above the white tiled floor toward a computer terminal. A man bends double in the doorway and a woman hunches behind a desk, with filing cabinets almost touching the ceiling. The front is open to show the scene.",
    ),
    (
        31,
        48,
        "A small yellow cube-bodied robot on black caterpillar tracks holds a lava lamp carefully in both metal hands. His binocular eyes tilt toward its tall transparent chamber, where pink blobs float at different heights beneath a gray cap. The lamp has a narrow waist and wide flared gray base resting between the robot's hands.",
    ),
    (
        43,
        72,
        "A bright-blue balloon dog has a rectangular tan pastry body topped with pink frosting. Rounded blue legs, a long muzzle, two upright ears, and a raised tail pinch together at the joints. A six-color rainbow streams behind it and steps down to support the sculpture above a small dark base dotted with white stars.",
    ),
    (
        71,
        76,
        "A pelican rides a red unicycle with its feet on opposite pedals and its wings extended for balance. The single black wheel touches a small base and a discreet clear brace supports the frame. A bright-green frog with round raised eyes stands beside the unicycle on the same base, looking up at the rider.",
    ),
    (
        69,
        70,
        "A blue dolphin with a pale belly leaps over a fleshy purple sea anemone attached to a low coral rock. Rounded pink tentacles curl around a small orange clownfish beneath the dolphin. A bright rainbow arches behind the dolphin between soft white clouds, with gentle turquoise waves and a little burst of white spray supporting the scene.",
    ),
]


def pair_specs():
    return [
        {
            "pair_id": f"pair-{i:03d}",
            "source_ids": [f"model-{a:03d}", f"model-{b:03d}"],
            "target_prompt": target,
        }
        for i, (a, b, target) in enumerate(PAIRS, 1)
    ]
