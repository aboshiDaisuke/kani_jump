# 世界づくりに使った素材と権利

背景・障害物・拾える物の素材の一覧。元データの場所と取り込み方は `build/manifest.py` と `build/fetch.py`。

## Poly Haven（すべて CC0 1.0）

配布元: https://polyhaven.com ／ ライセンス: https://polyhaven.com/license （CC0。商用利用も改変も自由で、表示の義務もない）

### テクスチャ（縮小・色調整して `tex/layers_*.webp` と `tex/ground_*.webp` に収録）

| 使った所 | 素材 |
|---|---|
| 小物: planks | [wood_planks_grey](https://polyhaven.com/a/wood_planks_grey) |
| 小物: hinoki | [hinoki_planks](https://polyhaven.com/a/hinoki_planks) |
| 小物: darkwood | [dark_wooden_planks](https://polyhaven.com/a/dark_wooden_planks) |
| 小物: log | [rough_wood](https://polyhaven.com/a/rough_wood) |
| 小物: cedarbark | [japanese_cedar_bark](https://polyhaven.com/a/japanese_cedar_bark) |
| 小物: palmbark | [palm_tree_bark](https://polyhaven.com/a/palm_tree_bark) |
| 小物: thatch | [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) |
| 小物: kawara | [grey_roof_tiles](https://polyhaven.com/a/grey_roof_tiles) |
| 小物: concrete | [concrete_wall_006](https://polyhaven.com/a/concrete_wall_006) |
| 小物: stucco | [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) |
| 小物: tiles | [long_white_tiles](https://polyhaven.com/a/long_white_tiles) |
| 小物: mosaic | [rounded_square_tiled_wall](https://polyhaven.com/a/rounded_square_tiled_wall) |
| 小物: shutter | [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) |
| 小物: corrugated | [corrugated_iron](https://polyhaven.com/a/corrugated_iron) |
| 小物: rust | [rusty_painted_metal](https://polyhaven.com/a/rusty_painted_metal) |
| 小物: fabric | [denim_fabric_04](https://polyhaven.com/a/denim_fabric_04) |
| 小物: granite | [granite_tile_03](https://polyhaven.com/a/granite_tile_03) |
| 小物: rock | [rock_face_03](https://polyhaven.com/a/rock_face_03) |
| 小物: snow | [snow_02](https://polyhaven.com/a/snow_02) |
| 小物: sand | [coast_sand_01](https://polyhaven.com/a/coast_sand_01) |
| 小物: stonewall | [japanese_stone_wall](https://polyhaven.com/a/japanese_stone_wall) |
| 小物: bamboo | [bamboo_wall](https://polyhaven.com/a/bamboo_wall) |
| 小物: brick | [brick_wall_006](https://polyhaven.com/a/brick_wall_006) |
| 地面 (beach): dry | [coast_sand_01](https://polyhaven.com/a/coast_sand_01) |
| 地面 (beach): ripple | [aerial_beach_01](https://polyhaven.com/a/aerial_beach_01) |
| 地面 (beach): shells | [shell_floor_01](https://polyhaven.com/a/shell_floor_01) |
| 地面 (town): asphalt | [asphalt_02](https://polyhaven.com/a/asphalt_02) |
| 地面 (town): pavement | [pavement_06](https://polyhaven.com/a/pavement_06) |
| 地面 (town): concrete | [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) |
| 地面 (festival): paving | [large_grey_tiles](https://polyhaven.com/a/large_grey_tiles) |
| 地面 (festival): gravel | [bicolour_gravel](https://polyhaven.com/a/bicolour_gravel) |
| 地面 (festival): forest | [coast_sand_rocks_02](https://polyhaven.com/a/coast_sand_rocks_02) |
| 地面 (snow): packed | [snow_floor](https://polyhaven.com/a/snow_floor) |
| 地面 (snow): fresh | [snow_02](https://polyhaven.com/a/snow_02) |
| 地面 (snow): rut | [snow_03](https://polyhaven.com/a/snow_03) |

### 空の HDRI（遠景と合わせて描き直し、`tex/sky_*.webp` に収録）

| 世界 | 素材 |
|---|---|
| beach | [kloofendal_48d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) |
| town | [evening_road_01_puresky](https://polyhaven.com/a/evening_road_01_puresky) |
| festival | [rogland_clear_night](https://polyhaven.com/a/rogland_clear_night) |
| snow | [syferfontein_6d_clear_puresky](https://polyhaven.com/a/syferfontein_6d_clear_puresky) |

### 3D モデル（葉や枝を平らな絵に焼いて `tex/foliage.webp` に収録。モデルそのものは入れていない）

- [fir_sapling_medium](https://polyhaven.com/a/fir_sapling_medium)
- [tree_small_02](https://polyhaven.com/a/tree_small_02)
- [shrub_04](https://polyhaven.com/a/shrub_04)
- [fern_02](https://polyhaven.com/a/fern_02)

## このゲームのために作った物

- 建物・小物・障害物・拾える物の形 (`../models/beach.glb`・`town.glb`・`festival.glb`・`snow.glb`・`flock.glb`・`items.glb`): `build/props_*.py` で作った
- 遠くの岬・街・森・雪山・満月、ヤシの葉や草花、波、足あとや路面の絵: 計算で作って描いた
- 看板 (`tex/signs.webp`): 店の名前も商品もすべて架空。文字は絵にしてあり、書体のファイルは入れていない。
  - ひらがなバッジと x2 は Mochiy Pop One（SIL Open Font License 1.1）
  - ほかの看板は macOS 付属のヒラギノで描いた

車のナンバー・店名・ポスターに、実在の会社や人は出てこない。
