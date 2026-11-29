# Анимации Garry's Mod на Юрчике

Скелет Юрчика — скелет игрока Garry's Mod 1 в 1, анимации — анимации игрока GMod (SMD), перенесённые кость
в кость. Смешивает их игра так же, как GMod (QC-файлы) и движок Source.

Почти все клипы Юрчика — отсюда. Свои клипы, не из GMod:
- в модели `assets/models/characters/yurchik.gltf` — `Interact` и `Throw` (старые, из Quaternius UAL;
  `Push` удалён по решению автора 2026-11-28);
- `assets/animations/sit/yurchik_sit.glb` — посадка за комп, руки на мышке и клавишах, кнопка питания;
- `assets/animations/window/yurchik_window.glb` — открывает окно.

`yurchik_anim.gd` собирает все клипы в одну библиотеку без имени, поэтому они зовутся просто `Idle`, `PunchA`,
`Throw`. Источник и авторы — `assets/animations/gmod/CREDITS.txt`. Анимации только для локальной сборки, не для
публикации.

## Скелет

84 кости: 56 основных костей `GMod/reference.smd` и 28 костей-помощников модели игрока Kleiner.

- **Основные кости** — те же имена и иерархия, что в GMod: `ValveBiped.Bip01_Pelvis`, `…_Spine`, `…_Spine1`,
  `…_Spine2`, `…_Spine4`, `…_Neck1`, `…_Head1`, `…_L_Clavicle`, `…_L_UpperArm`, `…_L_Forearm`, `…_L_Hand`,
  `…_L_Finger0…42`, `…_L_Thigh`, `…_L_Calf`, `…_L_Foot`, `…_L_Toe0`, то же справа, плюс `ValveBiped.forward`
  и `ValveBiped.Anim_Attachment_LH/RH`.
- **Пальцы:** `Finger0` — большой, `1` — указательный, `2` — средний, `3` — безымянный, `4` — мизинец; у каждого
  три фаланги (`Finger1`, `Finger11`, `Finger12`).
- **Оси каждой кости — оси кости Source**, как у Kleiner. Поэтому кадр анимации GMod ложится на Юрчика
  без поправок.
- **Длины и смещения костей** — как у Kleiner, уменьшенные по росту Юрчика (×0.896).
- **Суставы туловища** (таз, позвонки, шея, голова, ключицы) стоят как у Kleiner. Тазобедренные суставы — на месте
  старых, корпус чуть наклонён (подобран по плечам и голове). Сетка туловища не менялась.
- **Руки и ноги** смотрят туда же, куда раньше, длины — как у Kleiner. Сетка руки едет за плечом и тянется
  вдоль костей, ноги так же.
- **На вершину — не больше 3 костей**, как в Source.

Скелет ставит `tools/blender/gmod_skeleton_1to1.py`. До него в том же `tools/blender/yurchik_v3.blend` по очереди
работали:
1. `rig_yurchik_gmod.py` — перевод модели на имена и иерархию ValveBiped;
2. `gmod_arms_yurchik.py` — руки;
3. `gmod_hands_yurchik.py` — кисти.

### Кисти и руки как у модели GMod

- **Кисти** ставит `tools/blender/gmod_hands_yurchik.py`. Сетка ладони и пальцев взята у модели Kleiner
  (`kleiner/Kleiner_reference.smd` из `gm_playermodel_examples.7z` того же репозитория): по ~620 треугольников
  на кисть. Кости пальцев стоят точно на костях пальцев Kleiner, в покое пальцы чуть согнуты, как у GMod.
- **Текстура кистей** — голая кожа в том же атласе. Каждый палец развёрнут в полоску своего старого пальца
  (фаланга к фаланге, ноготь на месте), ладонь — на свою заплатку. Перчатку без пальцев закрасили кожей:
  цвет подобран по лицу, с мягкими складками на суставах.
- **Руки** ставит `tools/blender/gmod_arms_yurchik.py`: длины Kleiner, рукава растянуты вместе с костями.

### Кости-помощники

Все 28 помощников Kleiner (`$proceduralbones` из `kleiner.vrd`): плечо, бицепс, локоть, предплечье (`Ulna`),
запястье, трапеция, грудь, широчайшая, бедро, портняжная, квадрицепс, колено, голень, лодыжка.

- Правила `kleiner.vrd` переводит `gmod_skeleton_1to1.py` в `assets/animations/gmod/helpers.json`.
- Веса помощников на сетке переносятся с ближайших вершин Kleiner в осях той же кости.
- В клипах помощников нет. Каждый кадр их двигает `scripts/player/yurchik_helpers.gd` (последний модификатор
  скелета) так же, как движок Source: по повороту управляющей кости и поворотам-триггерам из VRD.

### Свои клипы и хват телефона

- Свои клипы (кресло, стол, окно, `Interact`, `Throw`) переносит со старого скелета
  `tools/blender/convert_clips_to_gmod.py`. Движение то же, кости, которых у старого скелета не было, стоят
  в покое относительно родителя.
- Скрипты, которые ставят свои клипы (`build_chair_sit.py`, `seat_poses.py`, `build_window_open.py`,
  `pose_phone_hold.py`, `retarget_ual_yurchik.py`), написаны под старый скелет. Чтобы пересобрать такой клип:
  собрать Юрчика со старым скелетом (`YUR_RIG = "legacy"` в `build_yurchik_v3.py`), запустить скрипт,
  потом перенести результат `convert_clips_to_gmod.py`.
- Хват телефона (`assets/models/props/phone_hold.json`) переведён на кисть GMod
  (`convert_phone_hold_hands.py`) и на оси костей Source.

### Молоток

Самого молотка в модели нет (с 2026-11-28). `yurchik_anim.gd` вешает на кость `R_Hand` тот же предмет, что лежит
на полу (`assets/models/items/item_hammer.gltf`), в точку хвата GMod `ValveBiped.Anim_Attachment_RH`
(`HAMMER_IN_HAND`). Показывает и прячет его `player.gd`.

Хват — как оружие в GMod: позу пальцев задаёт предмет, а не клип. Пока молоток виден в правой руке, пальцы
правой кисти стоят как в позе одноручного оружия ближнего боя GMod — клип `HoldMelee`
(`9way_central/melee.smd`, узел `grip`). Без молотка все пальцы двигаются по клипам.

## Конвейер

```
gmod-animations/*.smd + *.qci  →  tools/blender/retarget_gmod_yurchik.py (+ gmod_qc.py), Blender без GUI
                               →  assets/animations/gmod/yurchik_gmod.glb + clips.json
                               →  Godot: импорт как AnimationLibrary (yurchik_gmod.glb.import)
                               →  scripts/player/yurchik_anim.gd: add_animation_library("", …)
```

Повторить сборку (из корня проекта, Blender 5.2+):

```
git clone --depth 1 https://github.com/robotboy655/gmod-animations tools/blender/gmod-animations
blender -b tools/blender/yurchik_v3.blend --python tools/blender/retarget_gmod_yurchik.py
```

Если исходники лежат в другом месте, путь к ним передаётся после `--`.
Папка `tools/blender/gmod-animations/` есть в `.gitignore`.
Скрипт не сохраняет `yurchik_v3.blend`: он только читает скелет и пишет GLB и `clips.json`.
Godot переимпортирует GLB сам. Если редактор открыт, достаточно переключиться на него.

Что делает скрипт:

1. Читает SMD своим парсером, поэтому Blender Source Tools не нужен.
   Кости без ключа в кадре берутся из предыдущего кадра, как в studiomdl.
2. Собирает клипы так же, как GMod из QC (`gmod_qc.py`): сетки движения, позы стоек, прыжок, слои-добавки
   и жесты (см. ниже).
3. Пересэмплирует клип в 30 к/с с учётом fps из QC (`gm_base_m.qci`, `gm_sequences.qci`).
4. Переносит кадры 1 в 1: мировой поворот каждой кости Юрчика — мировой поворот кости ValveBiped с тем же именем
   в этом кадре, без поправок. Начала костей — по цепочке костей Юрчика от родителя. Смещение таза переводится
   из дюймов и масштабируется по высоте таза. Помощники и кости без ключей стоят в покое относительно родителя.
5. Убирает root motion (LX LY в QC): таз стоит на месте, герой движется кодом.
6. Ставит клип на землю по опорной стопе: берёт медиану покадрового минимума обеих стоп.
   Глобальный минимум не годится, потому что в ходьбе GMod носок маховой ноги проходит
   ниже опорной стопы.
7. Пишет в `clips.json` для каждого клипа:
   - `loop` — зациклен ли клип (его читает `yurchik_anim.gd`);
   - `root_speed` и `cycle_s` — скорость root motion и длина цикла у клипов сеток (по ним игра подбирает
     `move_x` / `move_y` и скорость проигрывания);
   - `foot_speed` и `slide_cm` — скорость опорной стопы и насколько она проскальзывает (для проверки сборки);
   - `lift` — насколько клип поднят или опущен к земле;
   - `delta` — клип-добавка;
   - `_meta.aim` — углы сеток прицела и поворота головы.

## В игре — сборка как в самом GMod

Движение и слои собираются так же, как их собирает GMod из QC-файлов (`gm_*.qci`,
`macro_*.qci`) и как их смешивает движок Source. Код сборки — `tools/blender/gmod_qc.py`
(вызывается из `retarget_gmod_yurchik.py`), смешивание в игре — `scripts/player/yurchik_anim.gd`.

**Стойки (holdtype).** Их три:
- `normal` — пустые руки;
- `melee` — молоток в руке;
- `fist` — кулаки: после удара без молотка руки держатся в боевой стойке ещё 2.5 с (`fist_keep`), потом
  опускаются.

У каждой стойки свой набор клипов (суффикс `Melee` / `Fist`). Смена стойки и последовательности — плавно за 0.3 с.

**Последовательности стойки** (как activity GMod): стоит, идёт, бежит, сидит на корточках, идёт на корточках,
прыгает. Ходьба — от 0.5 юнита/с, бег — от 150 (`run_from_units`).

**Сетки движения 3×3** (`$MakeWalk`, `$MakeRun`, `$MakeCWalk`): `Walk_*`, `Run_*`, `CWalk_*` и то же с `Melee` / `Fist`.
- Направления: `SW S SE W C E NW N NE`, центр сетки — стойка.
- В сетках стоек верх тела доворачивается к позе стойки по весам `AimlayerWorldSpaceBlend`
  (`worldspaceblend`), у молотка — без левой руки (`MakeWalkNoLeftArm`).
- В игре сетка смешивается по `move_x` / `move_y` как `ComputePoseParam_MoveYaw`.
- Скорость проигрывания — как `GM:UpdateAnimation`: не больше ×2.

**Стойка на месте:**
- `Idle` — `Idle02`, `CrouchIdle` — `crouch_idle`;
- `IdleMelee` и `CIdleMelee` — `9way_central/melee`;
- `IdleFist` и `CIdleFist` — поза кулаков.

**Прыжок** (`$MakeJump`): `Jump`, `JumpMelee`, `JumpFist`. Ноги и таз — из `jump_c`, верх тела —
поза стойки (`UpperBodyBlend`), сверху дельта `jump_delta`. Как в `HandlePlayerJumping`:
- прыжок — отдельная последовательность, она играет с начала со скоростью ×2 и стоит на последнем кадре;
- отрыв мгновенный, без замаха;
- конец — касание земли, но не раньше 0.2 с;
- при падении без прыжка ноги продолжают шаг, пока скорость по горизонтали не упадёт до 0.5 юнита/с.

**Приземление** — жест-добавка `GestureLand` (`jump_land`).

**Тело и взгляд** (`ComputePoseParam_AimYaw`):
- на месте ноги стоят, пока взгляд не уйдёт дальше 45°, потом доворачивают (720°/с);
- на ходу ноги смотрят туда же, куда взгляд;
- разница — `aim_yaw` для слоёв прицела;
- голова смотрит за взглядом: `HeadRotZ_*` (`head_yaw` ±75) и `HeadRotY_*` (`head_pitch` ±60).

**Аддитивные слои** (дельта от опорного кадра, сверху основной позы):
- прицел по взгляду: `AimMelee_0..8`, `AimDual_*`, `AimDualCrouch_*`, в прыжке — `AimSlamCrouch_*`;
- `BodyRotZ_L/R` — поворот корпуса (`body_rot_z`);
- `LayerBreath` — дыхание (`gmod_breath_layer`, 75 %);
- `LayerIdle`, `LayerIdleAlt` — idle-слои;
- `LayerFistRt` / `LayerFistWeak` — слои кулаков.

Какой слой включён в какой последовательности — как `addlayer` в QC (таблица `LAYERS` в `yurchik_anim.gd`).

**Стопы под слоями** (`iklock rfoot/lfoot`, `$ikautoplaylock`): дыхание, покачивание, прицел, поворот
корпуса и головы и приземление двигают таз, а стопы остаются там, где их поставила основная
последовательность. Второе дерево анимации (`AnimationTreeBase`) считает позу без слоёв на невидимой копии
скелета, `scripts/player/yurchik_foot_lock.gd` доворачивает бедро и голень.

**Удары** — ЛКМ. ПКМ пока ничего не делает: замах и сильный удар молотком выключены.
- молоток — жест-добавка `GestureMelee` (`range_melee` из `HL2DM_MeleeAttack`), ноги продолжают идти;
- кулаки — по решению автора старые `PunchA` / `PunchB` по очереди, на всё тело. Жесты кулаков GMod
  (`GestureFistL_*`, `GestureFistR_*`) собраны, но не используются.

**Смерть** — сразу рэгдолл (`PhysicalBoneSimulator3D`), без анимации, как у игрока GMod.

Остальное:
- **Получил удар / сильный удар:** `FlinchStomach` / `FlinchHead`.
- **Бросок и взаимодействие:** свои `Throw` / `Interact`, только верх тела.
- **Компьютер и окно:** `ChairSit`, `DeskMouse*`, `DeskClick`, `DeskTap*`, `PowerReach`, `WindowOpen` — кадр клипа
  задают `pc_seat.gd` и `room_window.gd`.
- **Любой другой клип библиотеки** можно сыграть разово:
  - `model.play_action("Wave")` — на всё тело;
  - `model.play_action("GrenadeThrow", true)` — только верх тела.

**Скорость шага по диагонали.** `move_x` / `move_y` подбираются так, чтобы сетка шла ровно со скоростью
героя, а скорость проигрывания растёт только у края сетки. В Source делят на скорость сетки в единичном
направлении. По диагонали там в смесь попадает стойка, и ноги крутились в 1.5 раза быстрее, стопы скользили.
Это единственное место в смешивании, где мы сознательно не повторяем GMod.

Ноги не подстраиваются под ступеньки и склоны — в GMod у игрока тоже: в его движениях нет `ikrule footstep`.

## Чем Юрчик отличается от GMod

- рост: все длины ×0.896, тело — своё;
- клипы пересэмплированы в 30 к/с;
- клипы подняты или опущены так, чтобы опорная стопа стояла на земле (`lift`);
- скорость шага по диагонали (см. выше);
- стопы под слоями держит свой код, а не IK движка;
- удары кулаками — `PunchA` / `PunchB`, ПКМ выключена;
- свои клипы: компьютер, окно, `Interact`, `Throw`.

## Что собрано (200 клипов)

| Группа | Клипы |
|---|---|
| Сетки движения | `Walk_*`, `Run_*`, `CWalk_*`, `WalkMelee_*`, `RunMelee_*`, `CWalkMelee_*`, `WalkFist_*`, `RunFist_*`, `CWalkFist_*` (по 9 направлений) |
| Стойки на месте, прыжок | Idle, CrouchIdle, IdleMelee, CIdleMelee, IdleFist, CIdleFist, Jump, JumpMelee, JumpFist, GestureLand, JumpLand |
| Слои | AimMelee_0–8, AimDual_0–8, AimDualCrouch_0–8, AimSlamCrouch_0–8, BodyRotZ_L/R, HeadRotZ_L/R, HeadRotY_Up/Dn, LayerBreath, LayerIdle, LayerIdleAlt, LayerFistRt, LayerFistWeak, HoldMelee |
| Удары | GestureMelee, GestureFistL/R_Up/Mid/Lo, PunchA, PunchB, FistsAttack, FistBlock, MeleeHit1–3, Melee2Attack, Shove |
| Другие стойки | IdleAngry, IdleScared, IdleSubtle, FistsIdle, Cower, RunPanicked, Swim, SwimIdle, Sit, SitZen, StandToCrouch, CrouchToStand |
| Предметы | GrenadeThrow, ItemDrop, ItemPlace, ItemGive |
| Получил удар | FlinchHead, FlinchHead2, FlinchStomach, FlinchStomach2, FlinchBack, FlinchShoulderL/R, Flinch1, Flinch2 |
| Смерть | Death1–4 (в игре не используются: смерть — рэгдолл) |
| Жесты | Wave, Agree, Disagree, Bow, Beckon, Salute, SignalForward, SignalHalt, SignalGroup, Cheer, Dance, Laugh, Muscle, Robot, Persistence |

## Что не перенесено и почему

- **Стойки огнестрела** (pistol, smg, ar2, shotgun и т. п.), перезарядки и стрельба.
  Огнестрела в игре нет. Если он появится, стойку можно добавить в `retarget_gmod_yurchik.py` и `gmod_qc.py`.
- **`base_f/`** — женская версия того же набора. Юрчику нужна мужская (`base_m/`).
- **`humans_sdk/`** — анимации горожан HL2. Они пересекаются с `base_m/`.
- **`zombie/`** — анимации под зомби. Если понадобятся врагам, на скелет врагов
  (`tools/blender/build_enemies.py`) нужен отдельный ретаргет.
- **Транспорт и спецрежимы**: drive_*, Ride*, noclip, `gesture_voicechat`.
- **`c_arms_*`** — руки для вида от первого лица (viewmodel). У нас видно всё тело,
  а риг этих рук другой.
- **Остальные переходы** (`transitions/`, кроме StandToCrouch и CrouchToStand),
  9-направленные прыжки `jump_n…jump_sw` (у `jump_n` в последнем кадре сломан таз)
  и 8 направлений плавания, кроме `swim_n`.

Новый разовый клип добавляется строкой в таблицу `CLIPS` в `retarget_gmod_yurchik.py`
с файлом, fps из QC и флагами (`loop`, `inplace`, `ground`). Флаг `loop` попадает в `clips.json`, и
`yurchik_anim.gd` сам делает клип зацикленным.
