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
- **Текстура** берётся со старой кисти, из того же атласа: вязаная перчатка без пальцев, кончики открыты.
  Каждый палец развёрнут в полоску своего старого пальца (фаланга к фаланге, ноготь на месте),
  ладонь положена на вязаную заплатку.
- **Свои клипы** (кресло, стол, окно, `Interact`, `Throw`) переводит `convert_clips_to_gmod.py`: новые
  кости кисти повторяют оси старых.
- **Хват телефона** (`phone_hold.json`) переводит `convert_phone_hold_hands.py` тем же приёмом, в осях Godot.

Хват молотка, как оружие в GMod (позу пальцев задаёт предмет, а не клип), накладывает
`yurchik_anim.gd` (клип модели `HammerGrip`, узел `grip`). Пока молоток виден в правой руке, пальцы
правой кисти обхватывают рукоять: это старая поза пальцев на молотке, переведённая на новые кости.
Если молоток в сумке, рука занята телефоном или Юрчик сидит за компом, все пальцы двигаются по клипам.

## В игре

- Стойка, ходьба и бег: `Idle`, `Walk`, `WalkBack`, `Run`.
- Действия (`scripts/player/player.gd`, `yurchik_anim.gd`):

  | Что | Клип |
  |---|---|
  | Удар молотком | `Melee2Attack` (`ATTACK_CLIP` в `player.gd`) |
  | Удар кулаком (по очереди) | `PunchA`, `PunchB` |
  | Стойка «готов к удару» (ПКМ), только верх | `FistsIdle` (`aim_pose`) |
  | Получил удар / сильный удар | `FlinchStomach` / `FlinchHead` |
  | Бросок, только верх | `Throw` (старый, из модели) |
  | Взаимодействие (двери, ключ, щиток), только верх | `Interact` (старый, из модели) |
  | Смерть | `Death3` (`death_clip`). У `Death1` и `Death4` ноги в конце висят в воздухе: в GMod дальше включается рэгдолл |

- Механика приседа и прыжка (кнопки, капсула, выносливость, шум) — в `player.gd`.
  Анимации берут оттуда состояния «сидит» и «в воздухе».
- **Присед** (держать Ctrl, C — переключатель): `CrouchIdle`, `CrouchWalk`,
  `CrouchWalkBack`.
- **Прыжок** (Space) — клип `Jump`. Он собран так же, как прыжок в самом GMod
  (макрос `$MakeJump` в `macro_gestures.qci`): ноги и таз — из `jump_c`, верх тела — поза
  стойки (`base_m/Idle02`, кадр 0) по весам `UpperBodyBlend`, а сверху 60 % движения корпуса
  и рук из `jump_c` (слой `gmod_jump_delta`). Так руки не остаются в T-позе: в самом `jump_c`
  они в reference-позе, их в GMod всегда закрывает поза стойки или оружия. Сборка —
  `compose_jump` в `retarget_gmod_yurchik.py`.

  Клип не играет сам по себе: кадр выбирается по фазе прыжка (`yurchik_anim.gd`):
  - замах на земле (`jump_windup_stand` 0.17 с с места, `jump_windup_run` 0.07 с на бегу,
    в `player.gd`): кадры 0 → `jump_takeoff_frame` — руки уходят назад, корпус наклоняется.
    Ноги в это время приседают по началу `JumpLand`: в `jump_c` стопы не стоят на полу;
  - в воздухе по вертикальной скорости: отрыв → `jump_takeoff_frame`, верхняя точка →
    `jump_apex_frame` (группировка), обратно на уровне отрыва → `jump_fall_frame`,
    долгое падение → `jump_hold_frame`. Сход с края без прыжка — сразу поза падения;
  - за `reach_eta` секунды до касания (луч вниз из `player.gd`) ноги тянутся к земле
    (кадр 0 клипа), и `JumpLand` начинается с той же позы.

  При касании с места играет `JumpLand`. На бегу цикл бега продолжается с кадра,
  где стопа ставится на землю. Жёсткое приземление гасит `land_brake` скорости, и
  `land_recover` секунды шаг тяжелее, а прыгнуть снова нельзя. При выносливости ниже
  половины прыжок ниже (до `tired_jump` высоты).
- Разовые клипы: `model.play_action("Wave")` для всего тела,
  `model.play_action("GrenadeThrow", true)` только для верха.
  Жесты с предметами (`GrenadeThrow`, `ItemDrop`, `ItemPlace`, `ItemGive`, `Shove`)
  в GMod играются только на верх тела, ноги у них случайные. Их нужно вызывать с `upper = true`.

Скорости клипов (`*_speed` в группе «Клипы» `yurchik_anim.gd`) взяты из `foot_speed` в `clips.json`.
После пересборки их нужно сверить.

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

- **Слои прицеливания и оружия** (`aimlayers/`, `9way_central/`, перезарядки и стрельба
  из `combine_soldier_xsi/`, `Police_XSI/`, `Player/HL2DM_*`). Это позы и аддитивные слои
  под оружие HL2, которого в игре нет. В GMod они собираются в 9-позиционные блендспейсы
  через `worldspaceblend`, и прямого аналога в нашем дереве нет.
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
