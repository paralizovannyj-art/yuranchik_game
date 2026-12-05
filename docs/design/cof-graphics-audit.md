# Сверка графики Cry of Fear с игрой в Godot · 2026-12-05

Источники:
- код — DeCoF (github.com/caixax/DeCoF): `cl_dll`, `dlls`, `engine_hw`, `pm_shared`;
- файлы игры — `Steam/steamapps/common/Cry of Fear/cryoffear`: `config.cfg`, `autoexec.cfg`, `cgshaders`, `gfx`, `sprites`, `models`, `aurora`, `maps/*.cfg`.

Пути в CoF указаны относительно `DeCoF/src`. Узлы Godot лежат в `graphics/cof/`.

Статус:
- ✅ — перенесено, числа сверены по коду;
- ⚠️ — перенесено с отличием (причина в таблице);
- ❌ — не перенесено (причина в конце).

«Исправлено» — в этой сверке нашлось расхождение, и его исправили.

## Пост-обработка и экран

| Эффект | Источник в CoF | Где в Godot | Статус |
|---|---|---|---|
| Ч/б: веса 0.32 / 0.59 / 0.09, смешивание по силе | `cl_dll/gl_postprocess.cpp` | `CofPost`, `shaders/cof_post.gdshader` | ✅ |
| Ч/б при смерти за 5 с (DEAD_GRAYSCALE_TIME) | `gl_postprocess.cpp`, `hud_redraw.cpp:174` | `CofPost.grey_fade_in`, вызов из `player.gd` | ✅ исправлено: раньше не вызывалось |
| Сообщение BlackWhite (байт/255); HeadShield тип 1 → 0.25; лодка → 0 | `hud_msg.cpp`, `gl_postprocess.cpp` | `CofPost.set_grayscale` | ✅ (шлема и лодки в игре нет, есть вызов) |
| «Туннель»-размытие: 21 копия, шаг 32×24 на экран 640×480, прозрачность 0.5 | `hud_redraw.cpp:804` | `cof_post.gdshader` | ✅ |
| Туннель при ранении на 0.15 с | `health.cpp:169` | `CofPost.hurt` | ✅ |
| Туннель под водой (waterlevel > 2) | `hud_redraw.cpp:813` | `CofPost.set_underwater`, `CofUnderwater` | ✅ исправлено: раньше не было |
| Туннель при морфине (Blur) | `dlls/player.cpp:13940` | `CofScreen.morphine_trip` | ✅ исправлено: раньше не было |
| Шум экрана subtle_noise, cl_noiseamount 0.6 | `Neffect_guess.cpp`, `config.cfg` | `cof_post.gdshader` | ✅ |
| Шум камеры и строки развёртки — загружены, но в 1.6a не рисуются | `Neffect_guess.cpp` | выключены (0) | ✅ |
| Виньетка gfx/vgui/vignette_* — не показывается (setVisible не вызывается) | `HUDControl_guess.cpp` | нет, как в игре | ✅ |
| Затемнение env_fade, флаги OUT / MODULATE / STAYOUT | `VIEW.C`, `GL_RMAIN.C` | `CofScreen.fade` | ✅ |
| Красная вспышка при ранении (48,0,0), сила 50, 0.2 с; нет при падении и смертельном ударе | `dlls/player.cpp:1727` | `CofScreen.damage_flash`, `player.gd take_damage` | ✅ исправлено: раньше не было |
| Смерть: (128,0,0), сила 64, 5 с, держится 1 с, OUT\|STAYOUT | `dlls/player.cpp:2866` | `CofScreen.death_fade`, `player.gd` | ✅ исправлено: раньше не было |
| Страх у «незнакомца»: чёрное 0.5 с, задержка 1; сила 64/96/128/192 по расстоянию 300/200/100/75 | `dlls/player.cpp:5125–5161` | `CofScreen.fear_fade` | ✅ исправлено (это функция для вызова: врагов пока нет) |
| Морфин: белая вспышка 0.25 с, сила 64, Concuss 10, 30 с | `dlls/player.cpp:13917–13970` | `CofScreen.morphine_trip` | ✅ исправлено (функция для вызова: предмета пока нет) |
| Контузия V_AddIdle: крен 0.1·sin(t·0.5), наклон 0.3·sin(t), поворот 0.3·sin(t·2), × idlescale; руки — обратно | `cl_dll/view.cpp:398–437` | `CofScreen.concuss` | ✅ исправлено: раньше не было |
| Тряска env_shake | `VIEW.C` | `CofScreen.shake` | ✅ исправлено: крен тряски сбрасывался, потому что игрок каждый кадр задаёт камере поворот заново |
| Чёрные полосы катсцен | `HUDControl_guess.cpp` | `CofScreen.set_black_bars` | ✅ |
| Ночное видение: свет 900 юн., (0.1, 0.9, 0.1), серость 0.6, пелена (33,177,120), альфа 192–197 | `view.cpp:1267`, `HUDControl` | `CofNightVision` | ✅ |
| Вода CgWater: шум noise.tga на верхе воды, плитка 128 юн., сдвиг время/32 и cos(время)/20, сдвиг картинки вверх на 0.05·(R+G) текстуры экрана, маска | `cl_dll/CgWater_guess.cpp:240–420`, `cgshaders/water_fp.cg`, `water_vp.cg` | `shaders/cof_water.gdshader`, `cof_water.tres` | ✅ исправлено: раньше шум был в координатах экрана, а сдвиг шёл в обе стороны |
| Вид из-под воды: туман цвета воды 0…(1536 − густота·4) | `GL_RMAIN.C` | `CofUnderwater` | ✅ |
| Под водой руки (оружие, телефон) не рисуются | `gl_studiomodel.cpp:1491` | `CofUnderwater` прячет группу `cof_viewmodel` | ✅ исправлено: раньше прятал только по списку |

## Свет

| Эффект | Источник в CoF | Где в Godot | Статус |
|---|---|---|---|
| Фонарик: 700 юн., конус 50 + до 30 по лучу 150 юн., ×10, цвет (0.46, 0.46, 0.51), flashlight.tga | `view.cpp:2864` | `CofFlashlight` | ✅ |
| Стили мерцания ламп 0–19, свой шаблон, вкл/выкл, стили включения/выключения | `dlls/lights.cpp:43–110, 262–390`, `engine_hw/gl_rlight.c:25` | `CofLightStyle` (новый) | ✅ исправлено: раньше не было |
| Лампы маппера renderfx 71 и цветные огни 165/68/245/72/73/184 | `gl_renderer.cpp` | `CofLight` | ✅ |
| Свет моделей: gl_lambert 2, постоянный свет, flatshade, затемнение 31–40 | `gl_studiomodel.cpp`, `StudioModelRenderer.cpp` | `CofStudioLighting`, `cof_studio.gdshaderinc` | ✅ |
| Свечение ламп: 5 лучей поперёк, скорость 2/с, гаснет ближе 64 юн. | `cl_dll/glows.cpp:99–217` | `CofGlow` | ✅ |
| Прожекторы spotlight1–8.tga | `gfx/` | `CofLight` (SpotLight3D) | ✅ |
| Карта рельефа и блеска, gl_bump и gl_specular | `TextureManager`, `gfx/bumpmaps` | `CofSurfaces`, `make_bumpmaps.py` | ✅ (карты строятся из текстур, по решению автора от 2026-11-30) |
| Текстуры деталей, gl_detailtex | `gl_texloader.cpp:385` | не нужно | ✅ (в игре нет ни одного `*_detail.txt`, эффект ничего не рисует) |
| Спад света к краю радиуса 1 − (d/R)² (лампы, фонарик, огни) | `gl_studiomodel.cpp:1395`, `gl_light_dynamic.cpp:1054, 1085` | `cof_light_falloff.gdshaderinc` во всех шейдерах CoF | ✅ исправлено 2026-12-05: раньше был спад Godot (1 − (d/R)⁴)², свет дольше яркий и резко обрывался |
| Конус прожектора и фонарика задаёт только картинка, без затухания к краю | `gl_light_dynamic.cpp` (проекция текстуры) | `spot_angle_attenuation 64` в «Обычной» | ✅ исправлено: раньше край мягко гас по Godot. В «Слабом ПК» картинки нет — мягкий край 2 оставлен ⚠️ |
| Модели получают половину света стены (свет карты и динамический — ApplyGamma(…)/2, стены — «×2») | `gl_studiomodel.cpp:1408, 2305–2327`, `gl_rsurf.cpp` (ENVSTATE_MUL_X2) | `cof_studio.gdshaderinc` (×0.5) | ✅ исправлено: модели раньше были вдвое светлее |
| Блик стен прибавляется после «×2» — половина света | `gl_rsurf.cpp` (RenderSpecular, specular_fp_high) | `cof_surface.gdshaderinc` (×0.5) | ✅ исправлено |
| Трава: свет карты в точке под пучком, без фонарика и вспышек | `grass.cpp:234`, `quake_bsp.cpp` (R_LightPoint) | `cof_grass.gdshader` (только лампы, свет как на полу) | ✅ исправлено: раньше фонарик светил на траву и пучки темнели с изнанки |
| Мокрые перчатки и рукава: свет / (3 → 2) 10 с после воды | `gl_studiomodel.cpp:2060` | `CofStudioLighting` (`light_div`) | ✅ новое (сработает, когда у рук будут текстуры со словом sleeve/glove) |
| Рельеф стен: доля «основного» и «добавочного» света карты | компилятор карт CoF (нет в DeCoF) | рельеф на свет ламп Godot | ⚠️ приближение: как карта делит свет, в исходниках нет |
| Свет моделей: на кость (одна точка на кость), сверху нормировка по максимуму | `gl_studiomodel.cpp:1380–1420` | на каждый пиксель, без нормировки | ⚠️ приближение: в Godot свет считается в пикселе |
| Расстояние у прожектора — вдоль луча, а не по прямой | `gl_light_dynamic.cpp` | по прямой (Godot) | ⚠️ разница видна только у края конуса |

## Туман, небо, дальность

| Эффект | Источник в CoF | Где в Godot | Статус |
|---|---|---|---|
| Туман-событие env_fog и его плавное появление | `hud_redraw.cpp:464` | `CofFog` | ✅ |
| BlackFog: прозрачное тонет в чёрном | `cgshaders/black_fp.cg` | `cof_black_fog.gdshaderinc` | ✅ |
| Дымка у земли | `dlls` env-энтити | `CofFogField` | ✅ |
| Небо (6 картинок gfx/env), 3D-небо | `gl_sky`, `gfx/env` | `shaders/cof_sky.gdshader`, `CofSky3D` | ✅ |
| Скрытие вдали renderfx 92–94 | `gl_studiomodel.cpp:1494` | `CofStudioLighting` | ✅ |

## Спрайты, частицы, декали, разовые эффекты

| Эффект | Источник в CoF | Где в Godot | Статус |
|---|---|---|---|
| Дождь и снег (DRIPSPEED 900, SNOWSPEED 200, до 4000, капля 16×92, снежинка 6) | `rain.cpp`, `rain.h`, `tri.cpp` | `CofWeather` | ✅ |
| Брызги (альфа 0.4, размер 5) и круги от капель (25 юн./с) | `tri.cpp:595–640` | `CofWeather` | ✅ |
| Круг Ripple: waterring сложением, полуразмер frac·1.2·scale, яркость 1 − frac, 0.7–1 с | `rain.cpp:362`, `tri.cpp:609` | `CofWaterFx.ripple` | ✅ исправлено: раньше не было |
| Круги от игрока в воде: каждые 0.25 с scale 30/20, шаги scale 10 (±6 юн.) и 40 | `dlls/player.cpp:5800–5845, 6205–6284`, `pm_shared.c:758–782` | `CofUnderwater` + `player.gd` | ✅ исправлено: раньше не было |
| Капли с рук после воды: 10 с, интервал n·0.05 + 0.1…0.25, hi_rain 5 юн., падение до 512, drip.wav | `view.cpp:710`, `hud_redraw.cpp:139`, `rain.cpp:393`, `tri.cpp:617` | `CofWaterFx` | ✅ исправлено: раньше не было |
| Капли с потолка | `dlls` | `CofDripper` | ✅ |
| Пузыри изо рта под водой | `player.cpp`, `CL_TENT.C` | `CofUnderwater` | ✅ |
| Частицы Aurora (aurora/*.aur) | `particlesys.cpp` | `CofParticles` | ✅ |
| Декали CoF (кровь, следы) | `gl_decals`, `decals.wad` | `CofDecals`, `CofStaticDecal` | ✅ |
| Искры, кровь, взрыв, луч, временные спрайты, динамический свет | `CL_TENT.C`, `R_PART`, `entity.cpp` | `CofEngineFx`, `CofSpark`, `CofBlood`, `CofExplosion`, `CofBeam`, `CofShooter` | ✅ |
| Обломки R_BreakModel | `CL_TENT.C`, `func_breakable` | `CofBreakable` | ✅ |
| Спрайты env_sprite: add / mix / glow, анимация | `dlls`, `tri.cpp` | `CofSprite` | ✅ |
| Режимы отрисовки и renderfx, chrome, additive, flatshade, оболочка 19 | `gl_studiomodel.cpp`, `GL_SetupRenderer` | `CofRenderMode`, `CofStudioLighting` | ✅ |
| Флаги текстур карты { ! + - ~ (прозрачные, вода, анимированные, случайные, светящиеся) | `engine_hw` | `CofAnimatedTexture`, `CofScrollTexture`, вода и прозрачность в шейдерах | ✅ |
| Трава | `grass.cpp` | `CofGrass` | ✅ |

## Камера

| Эффект | Источник в CoF | Где в Godot | Статус |
|---|---|---|---|
| Угол обзора 90° по горизонтали; на широком экране вертикаль меньше (CalcFov, 16:9 → 58.7°) | `hud.cpp:127`, `engine_hw/GL_RMAIN.C:1217` | тестовая карта: камера `fov = 65` по вертикали (≈98° по горизонтали на 16:9) | ⚠️ решение автора 2026-12-05: шире, чем в CoF, — 65° |
| При беге угол не меняется | `view.cpp:2459` (на спринте меняется только качание рук) | `sprint_fov_add = 0` в инспекторе | ✅ исправлено: было +4° |
| Приближение cof_camerazoom, cl_zoomspeed 100, телескоп 35°, прицел | `hud_redraw.cpp:186–240`, `Scope_guess.cpp` | `CofScreen.camera_zoom`, `set_scope` | ✅ |
| Качание головы V_CalcBob: cl_bob 0.01, cl_bobcycle 0.8, cl_bobup 0.5 | `view.cpp` | `player.gd`: cycle 0.65, scale 0.7 | ⚠️ так решил автор: «качание слабее и чаще», коммит 7f88abb |
| Наклон при стрейфе (rollangle / rollspeed) | `view.cpp` | `player.gd` | ✅ |
| Толчки камеры (punch) | `player.cpp`, `pm_shared.c` | `player.gd view_punch` | ✅ (на шагах мягче — решение автора) |

## Настройки (.cfg)

| Настройка | Значение в CoF | У нас | Статус |
|---|---|---|---|
| brightness / gamma / lightgamma | код движка | `cof_gamma.gdshaderinc`, `cof_environment.tres` | ✅ |
| texgamma: движок осветляет все картинки pow(c, texgamma / gamma) = pow(c, 0.8) | `engine_hw/VIEW.C` (BuildGammaTable), `GL_DRAW.C:1449, 1651, 1907`, `GL_WARP.C:709` | `cof_texgamma.gdshaderinc` во всех шейдерах CoF (стены, модели, спрайты, трава, небо, дождь, искры), `CofTexGamma` для свечения ламп и кругов/капель воды | ✅ сделано 2026-12-05 по решению автора. Декали и карты рельефа CoF грузил сам, мимо этой таблицы — им не ставится |
| brightvalue 0.5, skybrightvalue 0.1, gl_contrast 1 (по коду) | `config.cfg` у игрока: 1 / 0.35 / 1.4 | берём значения из кода | ⚠️ `config.cfg` хранит настройки последнего игрока; взяты значения по умолчанию из кода |
| cl_waterspeed_x 32 / y 20 | `config.cfg`: y 50 | в инспекторе `cof_water.tres` 32 / 20 | ⚠️ то же: значения из кода, можно поменять в инспекторе |
| r_dynamiclight 0, gl_texturemode linear_mipmap_linear, gl_max_size 1024 | `autoexec.cfg` | фильтрация Linear + mipmaps, текстуры ≤ 512 (правило PS2) | ✅ |
| cl_ripples 1, gl_glows 1, gl_glowstraces 5, gl_screenblur 1, cg_water 1, gl_posteffects 1 | `config.cfg` | всё включено | ✅ |

## Что не перенесено и почему

1. **Предметы «на голове»** (`StudioModelRenderer.cpp:2262–2400`): противогаз, рамка видеокамеры tv_frame, книга-меню, осмотр предмета, двойное оружие, Книга Смерти. Это модели предметов и меню из геймплея, а таких предметов в игре пока нет. Серость рамки (0.25) уже можно включить через `CofPost.set_grayscale`.
2. **Свет оружия** (флаг 4 — свет рук, флаг 8 — фонарь Maglite) и вспышки выстрелов (`ev_hldm`, `entity.cpp`). Оружия в игре нет. Вспышки появятся вместе с оружием.
3. **Видоискатель видеокамеры** (`cl_cameraeffect`, «cam_vfind») и снимок TakePhoto. Нужен предмет «камера».
4. **Пузыри от гребка при плавании** (событие анимации 5060, `entity.cpp:928`). У игрока нет анимации плавания.
5. **«Пониженный свет» фонарика** (флаг 2). Убран по решению автора.
6. **Пасхалки и читы** (DickMode в `gl_postprocess.cpp`). Не графика игры.

## Карта из игры

Карта `c_apartment1` перенесена из самой игры целиком: стены, запечённый свет, рельеф, предметы,
свечения, живой свет `env_dynlight`, туман `env_fog`, декали `infodecal`
(`docs/design/cof-map-reference.md`). Сверка кадрами с игрой — необязательна. Находки переноса:
- в «Слабом ПК» Godot переводил цвет приближённо и съедал тёмные тона — исправлено в
  `cof_gamma.gdshaderinc` для всех шейдеров CoF (✅ 2026-12-05);
- стены карты импортировались наизнанку — исправлено в `import_cof_map.py` (✅ 2026-12-05).

