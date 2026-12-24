"""世界づくりに使う CC0 素材の一覧。fetch.py と pack.py と CREDITS.md はすべてここを見る。

すべて Poly Haven (https://polyhaven.com) の CC0 素材。
"""

# 小物の素材 (512px のテクスチャ配列)。並び順がそのまま層の番号になる。
# (層の名前, Poly Haven の id, 1 枚が実寸で何 m か, 色の扱い, 平均色 (sRGB), コントラスト)
#   keep  … 写真の色味を残す (平均色を指定したら、その色へ寄せる)
#   tint  … 明るい灰色にそろえ、頂点カラーで色を付ける
LAYERS = [
    ("plain", None, 1.0, "tint", None, 1.0),
    ("planks", "wood_planks_grey", 1.6, "tint", (196, 192, 186), 1.15),
    ("hinoki", "hinoki_planks", 1.8, "keep", (176, 140, 98), 1.0),
    ("darkwood", "dark_wooden_planks", 1.8, "keep", (92, 74, 58), 1.1),
    ("log", "rough_wood", 1.2, "keep", (138, 116, 94), 1.0),
    ("cedarbark", "japanese_cedar_bark", 1.2, "keep", (96, 72, 54), 1.2),
    ("palmbark", "palm_tree_bark", 1.0, "keep", (150, 130, 106), 1.0),
    ("thatch", "thatch_roof_angled", 1.6, "keep", (112, 96, 78), 1.1),
    ("kawara", "grey_roof_tiles", 2.4, "gray", (98, 104, 112), 1.0),
    ("concrete", "concrete_wall_006", 2.5, "tint", (188, 184, 178), 0.8),
    ("stucco", "painted_plaster_wall", 2.2, "tint", (214, 211, 206), 1.0),
    ("tiles", "long_white_tiles", 1.6, "tint", (214, 211, 204), 0.9),
    ("mosaic", "rounded_square_tiled_wall", 1.4, "tint", (200, 196, 190), 1.0),
    ("shutter", "painted_metal_shutter", 1.6, "tint", (200, 202, 204), 1.0),
    ("corrugated", "corrugated_iron", 1.6, "tint", (196, 200, 200), 1.0),
    ("rust", "rusty_painted_metal", 1.8, "tint", (196, 190, 184), 0.8),
    ("fabric", "denim_fabric_04", 0.5, "tint", (212, 210, 208), 0.7),
    ("granite", "granite_tile_03", 1.6, "tint", (176, 174, 170), 1.0),
    ("rock", "rock_face_03", 2.6, "keep", (126, 114, 102), 1.0),
    ("snow", "snow_02", 2.0, "keep", (228, 232, 240), 0.45),
    ("sand", "coast_sand_01", 1.6, "keep", (206, 180, 138), 0.8),
    ("stonewall", "japanese_stone_wall", 2.0, "keep", (128, 126, 120), 1.0),
    ("bamboo", "bamboo_wall", 1.2, "keep", (168, 142, 96), 1.0),
    ("brick", "brick_wall_006", 1.8, "keep", (150, 92, 70), 0.9),
    ("washi", None, 1.0, "tint", None, 1.0),
    ("rope", None, 0.25, "tint", None, 1.0),
]

# 地面 (1024px)。世界ごとに 3 層を頂点カラーで混ぜる
GROUNDS = {
    "beach": [
        ("dry", "coast_sand_01", 3.0, "keep", (222, 198, 156), 0.75),
        ("ripple", "aerial_beach_01", 5.0, "keep", (226, 203, 162), 1.3),
        ("shells", "shell_floor_01", 1.6, "keep", (206, 184, 152), 1.0),
    ],
    "town": [
        ("asphalt", "asphalt_02", 4.0, "keep", (104, 104, 106), 0.9),
        ("pavement", "pavement_06", 2.2, "keep", (164, 138, 120), 1.0),
        ("concrete", "concrete_floor_worn_001", 3.6, "keep", (150, 147, 140), 1.2),
    ],
    "festival": [
        ("paving", "large_grey_tiles", 3.2, "keep", (150, 144, 134), 1.0),
        ("gravel", "bicolour_gravel", 1.8, "keep", (132, 124, 112), 1.0),
        ("forest", "coast_sand_rocks_02", 3.0, "keep", (82, 84, 54), 1.0),
    ],
    "snow": [
        ("packed", "snow_floor", 2.6, "keep", (214, 219, 230), 0.5),
        ("fresh", "snow_02", 4.2, "keep", (230, 234, 242), 0.35),
        ("rut", "snow_03", 1.8, "keep", (196, 200, 210), 0.45),
    ],
}

HDRIS = {
    "beach": "kloofendal_48d_partly_cloudy_puresky",
    "town": "evening_road_01_puresky",
    "festival": "rogland_clear_night",
    "snow": "syferfontein_6d_clear_puresky",
}

# 葉のもとになるモデル (foliage.py が板の絵に焼く)
MODELS = ["fir_sapling_medium", "tree_small_02", "shrub_04", "fern_02"]
