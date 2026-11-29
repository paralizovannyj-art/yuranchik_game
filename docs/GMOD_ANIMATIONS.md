# Анимации Garry's Mod на Юрчике

Анимации игрока Garry's Mod (SMD, скелет ValveBiped) перенесены на Юрчика v3.
С 2026-11-28 у самого Юрчика тоже скелет GMod — см. «Скелет» ниже.
Почти все анимации Юрчика — отсюда. В самой модели `assets/models/characters/yurchik.gltf` остались только
два старых клипа из Quaternius UAL: `Interact` и `Throw` (`Push` удалён по решению автора 2026-11-28). `yurchik_anim.gd` собирает клипы
модели и GMod в одну библиотеку без имени, поэтому все клипы зовутся просто `Idle`, `PunchA`, `Throw`. Источник и авторы указаны в
`assets/animations/gmod/CREDITS.txt`. Анимации только для локальной сборки, не для публикации.

## Скелет

Скелет Юрчика повторяет `GMod/reference.smd`: 56 костей, те же имена (`ValveBiped.Bip01_Pelvis`,
`…_Spine`, `…_Spine1`, `…_Spine2`, `…_Spine4`, `…_Neck1`, `…_Head1`, `…_L_Clavicle`, `…_L_UpperArm`,
`…_L_Forearm`, `…_L_Hand`, `…_L_Finger0…42`, `…_L_Thigh`, `…_L_Calf`, `…_L_Foot`, `…_L_Toe0`, то же справа,
плюс `ValveBiped.forward` и `ValveBiped.Anim_Attachment_LH/RH`) и та же иерархия. Пропорции — Юрчика.
Пальцы: `Finger0` — большой, `1` — указательный, `2` — средний, `3` — безымянный, `4` — мизинец.

- Скелет строит `gmod_bones()` в `tools/blender/build_yurchik_v3.py`, веса переводит `gmod_weights()`:
  позвоночник делится на четыре позвонка, плечи частично уходят на ключицы, низ головы — на шею,
  носок ботинка — на `Toe0`.
- Уже собранную модель на этот скелет переводит `tools/blender/rig_yurchik_gmod.py` (без пересборки
  сетки и текстуры).
- Кости, которые были у старого скелета (таз, нижний позвонок, голова, руки, ноги, пальцы), стоят и смотрят
  точно как раньше. Поэтому свои клипы (`yurchik_sit.glb`, `yurchik_window.glb`, `Interact`, `Throw`)
  перенесены один в один скриптом `tools/blender/convert_clips_to_gmod.py`: движение то же,
  новые кости стоят в покое.
- Скрипты, которые ставят свои клипы (`build_chair_sit.py`, `seat_poses.py`, `build_window_open.py`,
  `pose_phone_hold.py`, `retarget_ual_yurchik.py`), написаны под старый скелет. Чтобы пересобрать такой клип:
  собрать Юрчика со старым скелетом (`YUR_RIG = "legacy"` в `build_yurchik_v3.py`), запустить скрипт,
  потом перенести результат `convert_clips_to_gmod.py`. В `phone_hold.json` ключи уже переименованы в
  имена ValveBiped.

## Конвейер

```
gmod-animations/*.smd  →  tools/blender/retarget_gmod_yurchik.py (Blender, без GUI)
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
2. Пересэмплирует клип в 30 к/с с учётом fps из QC (`gm_base_m.qci`, `gm_sequences.qci`).
3. Переносит повороты: для каждой нашей кости берёт поворот кости ValveBiped относительно
   её rest-позы из `GMod/reference.smd` (delta) и доворачивает нашу кость к направлению
   кости-источника (q0): `world = delta · q0 · rest_our`. Это тот же приём, что в
   `retarget_ual_yurchik.py`. У ValveBiped и у Юрчика Z направлена вверх, вперёд смотрит -Y,
   а +X — левый бок, поэтому общий поворот не нужен. Смещение таза переводится из дюймов
   и масштабируется по высоте таза.
4. Убирает root motion (LX LY в QC): таз стоит на месте.
5. Ставит клип на землю по опорной стопе: берёт медиану покадрового минимума обеих стоп.
   Глобальный минимум не годится, потому что в ходьбе GMod носок маховой ноги проходит
   ниже опорной стопы.
6. Пишет в `clips.json` для каждого клипа:
   - `foot_speed` — с какой скоростью должен идти герой, чтобы опорная стопа не скользила;
   - `slide_cm` — насколько пятка или носок уезжают за время опоры при такой скорости.

Соответствие костей — один к одному: каждая кость Юрчика берёт поворот у кости ValveBiped с тем же
именем (позвонки Spine…Spine4, шея, ключицы и пальцы ног — свои, как в GMod).
Доворот q0 есть только у длинных костей рук и ног: в A-позе Юрчика и в позе GMod они смотрят по-разному.
У позвоночника, шеи, головы, ключиц, стоп и носков q0 нет. Позвоночник Юрчика прямой, а у GMod изогнут,
и q0 изогнул бы Юрчика уже в покое.
Если в SMD нет какой-то кости (в `melee2_attack_01` нет `Toe0`), она стоит в покое относительно родителя.

Пальцы рук переносятся, как в GMod: все 15 костей пальцев на каждой руке (`Finger0…Finger42`).
Кисть и пальцы выравниваются по полной системе осей: направление кости плюс нормаль ладони,
поэтому сгиб каждой фаланги совпадает с GMod.

### Кисти как у модели GMod

С 2026-11-28 сами кисти Юрчика — как у модели игрока GMod. Их ставит `tools/blender/gmod_hands_yurchik.py`.
- **Сетка ладони и пальцев** взята у модели Kleiner (`kleiner/Kleiner_reference.smd` из
  `gm_playermodel_examples.7z` того же репозитория): по ~620 треугольников на кисть, у Юрчика всего ~3570.
  Кисть стоит на запястье Юрчика с осями старой кисти и уменьшена по росту (×0.896).
- **Кости пальцев** стоят точно на костях пальцев этой модели. В покое пальцы чуть согнуты, как у GMod.
- **Текстура** — голая кожа, в том же атласе. Каждый палец развёрнут в полоску своего старого пальца
  (фаланга к фаланге, ноготь на месте), ладонь — на свою заплатку. Перчатку без пальцев с 2026-11-28
  закрасили кожей: цвет подобран по лицу, с мягкими складками на суставах.
- **Свои клипы** (кресло, стол, окно, `Interact`, `Throw`) переводит `convert_clips_to_gmod.py`: новые
  кости кисти повторяют оси старых.
- **Хват телефона** (`phone_hold.json`) переводит `convert_phone_hold_hands.py` тем же приёмом, в осях Godot.

### Руки как у модели GMod

С 2026-11-28 и сами руки — как у Kleiner. Их ставит `tools/blender/gmod_arms_yurchik.py`, до кистей.
- **Длины**: плечо 29.5 → 26.6 см, предплечье 23.1 → 26.1 см (длины Kleiner, ×0.896). Плечевой сустав
  и направление костей прежние, рукава растянуты вместе с костями.
- **Кости-помощники**, как `$proceduralbones` в GMod (`ValveBiped.vrd`):
  `Elbow` (в локте) берёт половину сгиба локтя, `Wrist` (запястье) — весь поворот кисти вокруг
  предплечья, `Ulna` (середина предплечья) — половину. В клипах их нет, их каждый кадр двигает
  `scripts/player/yurchik_helpers.gd` (последний модификатор скелета). Веса рук по этим костям —
  доли Kleiner вдоль руки.
- Свои клипы переносятся с новыми длинами: `convert_clips_to_gmod.py` берёт у костей только поворот,
  начало кости — от родителя.
- Хват телефона после этого не переделывался, его поправит автор.

Хват молотка, как оружие в GMod (позу пальцев задаёт предмет, а не клип), накладывает
`yurchik_anim.gd` (клип модели `HammerGrip`, узел `grip`). Пока молоток виден в правой руке, пальцы
правой кисти обхватывают рукоять: это старая поза пальцев на молотке, переведённая на новые кости.
Если молоток в сумке, рука занята телефоном или Юрчик сидит за компом, все пальцы двигаются по клипам.

Самого молотка в модели нет (с 2026-11-28). `yurchik_anim.gd` вешает на кость `R_Hand` тот же предмет, что
лежит на полу (`assets/models/items/item_hammer.gltf`), на место старого молотка модели (`HAMMER_IN_HAND`).
Показывает и прячет его `player.gd`. Скрипты сборки модели (`build_yurchik_v3.py`, `rig_yurchik_gmod.py`,
`retarget_ual_yurchik.py`) молоток тоже больше не делают и не экспортируют.

## В игре — сборка как в самом GMod

Движение и слои собираются так же, как их собирает GMod из QC-файлов (`gm_*.qci`,
`macro_*.qci`) и как их смешивает движок Source. Код сборки — `tools/blender/gmod_qc.py`
(вызывается из `retarget_gmod_yurchik.py`), смешивание в игре — `scripts/player/yurchik_anim.gd`.

**Стойки (holdtype).** Их три:
- `normal` — пустые руки;
- `melee` — молоток в руке;
- `fist` — без молотка, но ПКМ или удар.

У каждой стойки свой набор клипов (суффикс `Melee` / `Fist`).

**Сетки движения 3×3** (`$MakeWalk`, `$MakeRun`, `$MakeCWalk`): `Walk_*`, `Run_*`, `CWalk_*`.
- Направления: `SW S SE W C E NW N NE`.
- В сетках стоек верх тела доворачивается к позе стойки по весам `AimlayerWorldSpaceBlend`
  (`worldspaceblend`), у молотка — без левой руки (`MakeWalkNoLeftArm`).
- В игре сетка смешивается по `move_x` / `move_y` как `ComputePoseParam_MoveYaw`:
  направление × скорость / скорость сетки.
- Скорость проигрывания — как `GM:UpdateAnimation`: не больше ×2.
- Ходьба от 0.5 юнита/с, бег — от 150 (`run_from_units`).

**Стойка на месте:**
- `Idle` — `Idle02`;
- `IdleMelee` и `CIdleMelee` — `9way_central/melee`;
- `IdleFist` — `fists_idle`.

**Прыжок** (`$MakeJump`): `Jump`, `JumpMelee`, `JumpFist`. Ноги и таз — из `jump_c`, верх тела —
поза стойки (`UpperBodyBlend`), сверху дельта `jump_delta`. Как в `HandlePlayerJumping`:
- прыжок — отдельная последовательность, она играет с начала со скоростью ×2 и стоит на последнем кадре;
- отрыв мгновенный, без замаха;
- конец — касание земли, но не раньше 0.2 с;
- при падении без прыжка ноги продолжают шаг, пока скорость по горизонтали не упадёт до 0.5 юнита/с.

**Тело и взгляд** (`ComputePoseParam_AimYaw`):
- на месте ноги стоят, пока взгляд не уйдёт дальше 45°, потом доворачивают (720°/с);
- на ходу ноги смотрят туда же, куда взгляд;
- разница — `aim_yaw` для слоёв прицела;
- голова смотрит за взглядом: `HeadRotZ_*` (`head_yaw` ±75) и `HeadRotY_*` (`head_pitch` ±60).

**Смерть** — сразу рэгдолл (`PhysicalBoneSimulator3D`), без анимации, как у игрока GMod.

**Аддитивные слои** (дельта от опорного кадра, сверху основной позы):
- прицел по наклону камеры (`aim_pitch`): `AimMelee_0..8`, `AimDual_*`, `AimDualCrouch_*`,
  в прыжке — `AimSlamCrouch_*`. Углы сетки прицела записаны в `clips.json` → `_meta.aim`;
- `BodyRotZ_L/R` — поворот корпуса (`body_rot_z`);
- `LayerBreath` — дыхание (`gmod_breath_layer`, 75 %);
- `LayerIdle`, `LayerIdleAlt` — idle-слои;
- `LayerFistRt` / `LayerFistWeak` — слой кулаков.

**Удары** — жесты-добавки поверх движения, ноги продолжают идти:
- молоток — `GestureMelee` (`range_melee` из `HL2DM_MeleeAttack`);
- кулаки — по решению автора старые `PunchA` / `PunchB` на всё тело (жесты `GestureFist*` собраны, но не используются).

**Приземление** — `GestureLand` (`jump_land`, добавка).

Остальное:
- **Получил удар / сильный удар:** `FlinchStomach` / `FlinchHead`.
- **Бросок и взаимодействие:** старые `Throw` / `Interact` из модели, только верх тела.
- **Разовые клипы:**
  - `model.play_action("Wave")` — на всё тело;
  - `model.play_action("GrenadeThrow", true)` — только верх тела.

Ноги не подстраиваются под ступеньки и склоны — в GMod у игрока тоже: в его движениях нет `ikrule footstep`.

## Что перенесено (69 клипов)

| Группа | Клипы |
|---|---|
| Базовые | Idle, Walk, WalkBack, WalkLeft, WalkRight, Run, RunBack, RunLeft, RunRight, CrouchIdle, CrouchWalk(Back/Left/Right), Jump, JumpLand, StandToCrouch, CrouchToStand |
| Стойки | IdleAngry, IdleScared, IdleSubtle, FistsIdle, Cower, RunPanicked, Swim, SwimIdle, Sit, SitZen |
| Удары, броски | FistsAttack, PunchA, PunchB, FistBlock, MeleeHit1–3, Melee2Attack, Shove, GrenadeThrow, ItemDrop, ItemPlace, ItemGive |
| Получил удар | FlinchHead, FlinchHead2, FlinchStomach, FlinchStomach2, FlinchBack, FlinchShoulderL/R, Flinch1, Flinch2 |
| Смерть | Death1–4 |
| Жесты | Wave, Agree, Disagree, Bow, Beckon, Salute, SignalForward, SignalHalt, SignalGroup, Cheer, Dance, Laugh, Muscle, Robot, Persistence |

Проскальзывание опорной стопы (`slide_cm`):
- 0.7 см у Walk, 1.5 у Run, 1.9 у CrouchWalk;
- 3–4 см у ходьбы назад и вбок;
- до 6 см у RunBack и до 9.5 см у бега вбок.

Бег вбок и назад пока в игре не задействован.

## Что не перенесено и почему

- **Стойки огнестрела** (pistol, smg, ar2, shotgun и т. п.), перезарядки и стрельба.
  Огнестрела в игре нет. Если он появится, стойку можно добавить строкой в `HOLD`
  в `retarget_gmod_yurchik.py`.
- **`base_f/`** — женская версия того же набора. Юрчику нужна мужская (`base_m/`).
- **`humans_sdk/`** — анимации горожан HL2. Они пересекаются с `base_m/`.
- **`zombie/`** — анимации под зомби. Если понадобятся врагам, на скелет врагов
  (`tools/blender/build_enemies.py`) нужен отдельный ретаргет.
- **Транспорт и спецрежимы**: drive_*, Ride*, noclip, `gesture_voicechat`, breath-слои.
- **`c_arms_*`** — руки для вида от первого лица (viewmodel). У нас видно всё тело,
  а риг этих рук другой.
- **Остальные переходы** (`transitions/`, кроме StandToCrouch и CrouchToStand),
  9-направленные прыжки `jump_n…jump_sw` (у `jump_n` в последнем кадре сломан таз)
  и 8 направлений плавания, кроме `swim_n`.
- **Пальцы** — по всем клипам (причина выше).

Новый клип добавляется строкой в таблицу `CLIPS` в `retarget_gmod_yurchik.py`
с файлом, fps из QC и флагами (loop, inplace, ground). Если клип зацикленный,
его имя нужно добавить ещё и в `GMOD_LOOPS` в `yurchik_anim.gd`.
