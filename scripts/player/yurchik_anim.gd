## Анимации Юрчика — анимации игрока Garry's Mod (assets/animations/gmod/yurchik_gmod.glb,
## собирает tools/blender/retarget_gmod_yurchik.py). В самой модели yurchik.gltf — только три старых клипа
## (Interact, Throw, из Quaternius UAL). Здесь клипы модели и GMod собираются в одну библиотеку без имени —
## они зовутся просто «Idle», «PunchA», «Throw».
## Любой клип библиотеки можно сыграть разово: play_action("Wave"), play_action("GrenadeThrow", true).
## Смешивание — AnimationTree, собирается здесь в коде так же, как анимации игрока складывает GMod
## (QC gmod-animations и движок Source; клипы собирает tools/blender/gmod_qc.py):
##   стойка (holdtype): пустые руки, молоток (melee), кулаки (fist); в каждой — последовательности, как activity GMod:
##   стоит / идёт / бежит / сидит / идёт вприсядку. Ходьба, бег и присед — сетки 3×3 по move_x, move_y
##   (вперёд-назад, вправо-влево), центр сетки — стойка. Смена последовательности и стойки — плавно за 0.3 с.
##   Сверху слои-добавки: прицел (aimlayer_* по aim_yaw / aim_pitch), дыхание, «живая» стойка; удары и
##   приземление — жесты-добавки (OneShot в режиме ADD). Прыжок — клип Jump<стойка> ($MakeJump).
## move_x, move_y и скорость проигрывания — как в Source (CMultiPlayerAnimState) и GM:UpdateAnimation.
## Разовые действия (бросок, получил удар, вырывается, взаимодействие) — play_action(); смерть — play_death().
extends Node3D

const GMOD_LIB := "res://assets/animations/gmod/yurchik_gmod.glb"
## посадка за комп (ChairSit — tools/blender/build_chair_sit.py: откатил кресло, сел, подъехал к столу);
## вставание — тот же клип задом наперёд
const SIT_LIB := "res://assets/animations/sit/yurchik_sit.glb"
const SEAT_CLIP := "ChairSit"
## у стола (клипы-позы из того же yurchik_sit.glb, tools/blender/seat_poses.py): правая рука с мышкой по коврику
## (середина и 8 сдвигов, x — вправо, y — вперёд), клик указательным, пальцы левой на клавишах; тянется к кнопке питания
const DESK_MOUSE := {"DeskMouseC": Vector2(0, 0), "DeskMouseL": Vector2(-1, 0), "DeskMouseR": Vector2(1, 0),
		"DeskMouseF": Vector2(0, 1), "DeskMouseB": Vector2(0, -1), "DeskMouseFL": Vector2(-1, 1),
		"DeskMouseFR": Vector2(1, 1), "DeskMouseBL": Vector2(-1, -1), "DeskMouseBR": Vector2(1, -1)}
const DESK_TAPS := ["Index", "Middle", "Ring", "Thumb"]   ## клипы DeskTap<палец>; desk_keys — по этому порядку
const POWER_CLIP := "PowerReach"
## открывает окно в своей комнате (WindowOpen — tools/blender/build_window_open.py): тянется к ручке, поворачивает,
## ведёт створку до упора, отпускает; закрывает — тот же клип задом наперёд (room_window.gd)
const WINDOW_LIB := "res://assets/animations/window/yurchik_window.glb"
const WINDOW_CLIP := "WindowOpen"
## Скелет Юрчика — Garry's Mod (ValveBiped, 56 костей), имена как в GMod. Пальцы: Finger0 — большой, 1 — указательный,
## 2 — средний, 3 — безымянный, 4 — мизинец; у каждого три фаланги (Finger1, Finger11, Finger12).
const VB := "ValveBiped.Bip01_"
## пальцы, как в GMod: у каждого из пяти три фаланги
const FINGERS_L := [VB + "L_Finger0", VB + "L_Finger01", VB + "L_Finger02", VB + "L_Finger1", VB + "L_Finger11",
		VB + "L_Finger12", VB + "L_Finger2", VB + "L_Finger21", VB + "L_Finger22", VB + "L_Finger3", VB + "L_Finger31",
		VB + "L_Finger32", VB + "L_Finger4", VB + "L_Finger41", VB + "L_Finger42"]
const FINGERS_R := [VB + "R_Finger0", VB + "R_Finger01", VB + "R_Finger02", VB + "R_Finger1", VB + "R_Finger11",
		VB + "R_Finger12", VB + "R_Finger2", VB + "R_Finger21", VB + "R_Finger22", VB + "R_Finger3", VB + "R_Finger31",
		VB + "R_Finger32", VB + "R_Finger4", VB + "R_Finger41", VB + "R_Finger42"]
const ARM_R := [VB + "R_UpperArm", VB + "R_Forearm", VB + "R_Hand"] + FINGERS_R
## Хват молотка (как оружие в GMod: позу пальцев задаёт оружие, а не клип): пока молоток в руке, пальцы
## правой кисти стоят как в позе одноручного оружия ближнего боя GMod — клип HoldMelee
## (9way_central/melee.smd, retarget_gmod_yurchik.py). Без молотка пальцы двигаются по клипам.
const GRIP_CLIP := "HoldMelee"
const HAMMER_SCENE := preload("res://assets/models/items/item_hammer.gltf")
## Молоток в кисти — как оружие в GMod: хват в точке ValveBiped.Anim_Attachment_RH (commonbones.qci:
## $definebone от R_Hand: 2.676, −1.712, 0 дюйма × масштаб Юрчика 0.8957 — середина кулака).
## Оси R_Hand (оси Source): X — к пальцам, −Y — в ладонь, −Z — к большому пальцу.
## Рукоять (ось Y молотка) идёт через кулак к большому пальцу, боёк (−X молотка) смотрит туда же, куда пальцы;
## хват — в 6 см от конца рукояти.
const HAMMER_IN_HAND := Transform3D(
		Basis(Vector3(-1, 0, 0), Vector3(0, 0, -1), Vector3(0, -1, 0)),
		Vector3(0.0609, -0.0389, 0.06))
## пальцы клавиш (DESK_TAPS) → номер пальца ValveBiped
const FINGER_NO := {"Thumb": "0", "Index": "1", "Middle": "2", "Ring": "3", "Pinky": "4"}
## данные клипов: флаг loop, длина цикла и скорость root motion у клипов сеток, углы слоёв прицела
const CLIPS_JSON := "res://assets/animations/gmod/clips.json"
## стойки GMod (holdtype) — суффикс имён клипов: "" — пустые руки (normal), Melee — молоток, Fist — кулаки
const HOLDS := ["", "Melee", "Fist"]
## клипы сетки <последовательность>_<сторона>: ряды move_x −1/0/+1 (назад/—/вперёд), в ряду move_y −1/0/+1 (влево/—/вправо)
const DIRS := ["SW", "S", "SE", "W", "C", "E", "NW", "N", "NE"]
## последовательности стойки (activity GMod): ACT_MP_STAND_IDLE, WALK, RUN, CROUCH_IDLE, CROUCHWALK
## + ACT_MP_JUMP: прыжок — тоже главная последовательность (HandlePlayerJumping)
const SEQS := ["idle", "walk", "run", "cidle", "cwalk", "jump"]
const GRIDS := ["", "Walk", "Run", "", "CWalk", ""]
const JUMP := 5
## addlayer в QC (gm_base_m.qci, gm_anims.qci): [слой прицела, слои-добавки] для каждой последовательности стойки
const LAYERS := {
	"": [["BodyRotZ", ["breath"]], ["BodyRotZ", ["breath"]], ["BodyRotZ", ["breath"]],
		["BodyRotZ", ["breath", "idle"]], ["BodyRotZ", ["breath"]], ["AimSlamCrouch", ["idle_alt"]]],
	"Melee": [["AimMelee", ["breath", "idle"]], ["AimMelee", ["breath", "idle"]], ["AimMelee", []],
		["AimMelee", ["breath", "idle"]], ["AimMelee", ["breath"]], ["AimMelee", ["idle_alt"]]],
	"Fist": [["none", ["idle"]], ["AimDual", ["breath", "fist_rt"]], ["AimDual", ["fist_rt"]],
		["AimDualCrouch", ["breath", "fist_weak"]], ["AimDualCrouch", ["breath", "fist_rt"]], ["AimDual", ["idle_alt"]]],
}
const AIMS := ["none", "BodyRotZ", "AimMelee", "AimDual", "AimDualCrouch", "AimSlamCrouch"]
const LAYER_CLIPS := {"breath": "LayerBreath", "idle": "LayerIdle", "idle_alt": "LayerIdleAlt",
		"fist_rt": "LayerFistRt", "fist_weak": "LayerFistWeak"}
const IDENT := "AimMelee_4"          ## добавка «ничего»: нейтральный кадр слоя прицела минус он сам
const UNIT := 0.0254 * 0.8957        ## юнит Source в метрах у Юрчика (дюйм × масштаб роста)
const LEGS := [VB + "L_Thigh", VB + "L_Calf", VB + "L_Foot", VB + "L_Toe0",
		VB + "R_Thigh", VB + "R_Calf", VB + "R_Foot", VB + "R_Toe0"]
const LOWER := [VB + "Pelvis", VB + "L_Thigh", VB + "L_Calf", VB + "L_Foot", VB + "L_Toe0",
		VB + "R_Thigh", VB + "R_Calf", VB + "R_Foot", VB + "R_Toe0"]
## таз, корпус и руки — без шеи и головы (камера от первого лица)
const BODY := [VB + "Pelvis", VB + "Spine", VB + "Spine1", VB + "Spine2", VB + "Spine4",
		VB + "L_Clavicle", VB + "L_UpperArm", VB + "L_Forearm", VB + "L_Hand",
		VB + "R_Clavicle", VB + "R_UpperArm", VB + "R_Forearm", VB + "R_Hand"] + FINGERS_L + FINGERS_R
## кости рэгдолла (как физмодель игрока GMod): кость → [следующая кость (конец капсулы), радиус, м]
const RAGDOLL := {"Pelvis": ["Spine1", 0.12], "Spine2": ["Neck1", 0.13], "Head1": ["", 0.1],
		"L_UpperArm": ["L_Forearm", 0.05], "L_Forearm": ["L_Hand", 0.045], "L_Hand": ["", 0.04],
		"R_UpperArm": ["R_Forearm", 0.05], "R_Forearm": ["R_Hand", 0.045], "R_Hand": ["", 0.04],
		"L_Thigh": ["L_Calf", 0.07], "L_Calf": ["L_Foot", 0.055], "L_Foot": ["L_Toe0", 0.045],
		"R_Thigh": ["R_Calf", 0.07], "R_Calf": ["R_Foot", 0.055], "R_Foot": ["R_Toe0", 0.045]}

@export_group("GMod")
## base/gamemode/animations.lua (CalcMainActivity): бег — быстрее 150 юнитов/с, шаг — быстрее 0.5 юнита/с
@export var run_from_units := 150.0
@export var walk_from_units := 0.5
@export var seq_fade := 0.3          ## fadein последовательностей в QC
@export var attack_rate := 1.0
@export var fist_keep := 2.5         ## с — сколько кулаки держатся поднятыми после удара
@export var jump_fade := 0.2         ## fadein/fadeout прыжка ($MakeJump: fadeout 0.2, fadein по умолчанию 0.2)

@export_group("Наклоны")
## в GMod процедурных наклонов нет — по умолчанию выключены
@export var lean_turn := 0.0         ## крен в повороте
@export var lean_accel := 0.0        ## наклон при разгоне/торможении
@export var desk_breath := 0.005     ## дыхание за компом (рад наклона корпуса)

var step_phase := 0.0                ## читает камера для покачивания (одна «волна» на шаг)
## ставит player.gd: куда смотрит камера относительно корпуса, ° — как aim_yaw (> 0 — влево) и aim_pitch
## (> 0 — вниз) в Source
var aim_yaw := 0.0
var aim_pitch := 0.0
## ставит player.gd: замах прыжка 0..1 (< 0 — нет замаха); скорость отрыва, м/с (0 — не прыгал, а упал);
## сколько секунд до касания земли при падении
var jump_windup := -1.0
var jump_v0 := 0.0
var land_eta := 9.0
## ставит pc_seat.gd: секунда клипа ChairSit (0 — стоит за креслом, конец — сидит у стола); < 0 — не в кресле
var seat_time := -1.0
## ставит pc_seat.gd: секунда клипа PowerReach (тянется к кнопке питания); < 0 — не тянется
var power_time := -1.0
## ставит room_window.gd: секунда клипа WindowOpen (0 — стоит у окна, конец — открыл и отпустил); < 0 — не у окна
var window_time := -1.0
## ставит pc_seat.gd, пока сидит у стола: живые руки — мышь (−1..1 по коврику: x вправо, y вперёд),
## нажата ли левая кнопка мыши, какие пальцы левой жмут клавиши (DESK_TAPS)
var desk_live := false
var desk_mouse := Vector2.ZERO
var desk_click := false
var desk_keys: Array[bool] = [false, false, false, false]
var desk_w := 0.0                    ## вес живых рук сейчас (по нему pc_seat.gd двигает мышку на столе)

## верх тела: позвоночник, шея, голова, ключицы, руки и пальцы (правую кисть с молотком держит хват — _grip)
const UPPER := [VB + "Spine", VB + "Spine1", VB + "Spine2", VB + "Spine4", VB + "Neck1", VB + "Head1",
		VB + "L_Clavicle", VB + "L_UpperArm", VB + "L_Forearm", VB + "L_Hand",
		VB + "R_Clavicle", VB + "R_UpperArm", VB + "R_Forearm", VB + "R_Hand"] + FINGERS_L + FINGERS_R

var _anim: AnimationPlayer
var _tree: AnimationTree
var _bt: AnimationNodeBlendTree
var _dead := false
var _lean_mod: YurchikLean
var _lean := Vector2.ZERO
var _time := 0.0
var _crouch := 0.0
var _hold := -1
var _seq := -1
var _layer_w := {}
var _cycle := {}                     ## клип сетки → длина цикла в Source, с
var _speed := {}                     ## клип сетки → скорость root motion, м/с
var _aim_meta := {}
var _grid_len := {}                  ## сетка → длина клипов (все клипы сетки одной длины)
var _air := 0.0                      ## совместимость: > 0.5 — в воздухе
var _was_air := false
var _jumping := false                ## m_bJumping (HandlePlayerJumping)
var _jump_start := 0.0               ## m_flJumpStartTime
var _prev_v0 := 0.0
var _feet_yaw := 0.0                 ## m_flCurrentFeetYaw (мир), рад
var _goal_feet := 0.0                ## m_flGoalFeetYaw
var _feet_init := false
var _rot0 := 0.0                     ## поворот модели относительно игрока без отставания
var _head_meta := {}
var _seat := 0.0
var _desk_mouse := Vector2.ZERO
var _click := 0.0
var _taps: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _grip := 0.0
var _hammer: Node3D
var _tree2: AnimationTree              ## то же дерево без слоёв-добавок — для iklock стоп (YurchikFootLock)
var _foot_lock: YurchikFootLock
var _fist_left := 0.0
var _base_skeleton: Skeleton3D


func _ready() -> void:
	var lib := load(GMOD_LIB) as AnimationLibrary
	if lib == null:
		push_error("yurchik_anim: нет %s — Юрчик без анимаций" % GMOD_LIB)
		return
	var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(CLIPS_JSON))
	if typeof(info) == TYPE_DICTIONARY:
		for n: String in info:
			var c: Variant = info[n]
			if n == "_meta":
				_aim_meta = c["aim"]
				_head_meta = _aim_meta.get("HeadRot", {})
				_aim_meta.erase("HeadRot")
				continue
			if c.get("loop", false) and lib.has_animation(n):
				lib.get_animation(n).loop_mode = Animation.LOOP_LINEAR
			if c.has("cycle_s"):
				_cycle[n] = float(c["cycle_s"])
				_speed[n] = float(c["root_speed"])
	else:
		push_warning("yurchik_anim: нет %s" % CLIPS_JSON)
	# корень модели — узел, от которого идут пути дорожек библиотеки («Yurchik/Skeleton3D:ValveBiped.Bip01_Pelvis»)
	var root: Node = self
	for c in get_children():
		if c.has_node("Yurchik/Skeleton3D"):
			root = c
	# общая библиотека: клипы GMod + свои клипы модели (Interact, Throw)
	var all := AnimationLibrary.new()
	for n: StringName in lib.get_animation_list():
		all.add_animation(n, lib.get_animation(n))
	for path: String in [SIT_LIB, WINDOW_LIB]:
		var extra := load(path) as AnimationLibrary if ResourceLoader.exists(path) else null
		if extra:
			for n: StringName in extra.get_animation_list():
				all.add_animation(n, extra.get_animation(n))
	var own := root.find_children("*", "AnimationPlayer", false, false)
	if own.is_empty():
		_anim = AnimationPlayer.new()
		_anim.name = "AnimationPlayer"
		root.add_child(_anim)
		_anim.root_node = NodePath("..")
	else:
		_anim = own[0]
		_anim.stop()
		for ln: StringName in _anim.get_animation_library_list():
			var ml := _anim.get_animation_library(ln)
			for n: StringName in ml.get_animation_list():
				if n != &"RESET" and not all.has_animation(n):
					all.add_animation(n, ml.get_animation(n))
			_anim.remove_animation_library(ln)
	_anim.add_animation_library("", all)
	_hammer = _attach_hammer(root)

	_tree = AnimationTree.new()
	_tree.name = "AnimationTree"
	root.add_child(_tree)
	_tree.anim_player = _tree.get_path_to(_anim)
	_tree.root_node = _tree.get_path_to(root)
	_tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_bt = _build_tree()
	_tree.tree_root = _bt
	_tree.active = true
	_build_base(root)
	_rot0 = rotation.y
	_tset("parameters/seat_ts/scale", 0.0)
	for k: String in LAYER_CLIPS:
		_layer_w[k] = 0.0
	for key: String in ["power", "window"]:
		if _bt.has_node(key + "_ts"):
			_tset("parameters/%s_ts/scale" % key, 0.0)

	var sk := find_children("*", "Skeleton3D", true, false)
	if sk.size() > 0:
		_lean_mod = YurchikLean.new()
		_lean_mod.name = "Lean"
		(sk[0] as Skeleton3D).add_child(_lean_mod)
		_foot_lock = YurchikFootLock.new()      # стопы на месте под слоями (iklock) — до помощников
		_foot_lock.name = "FootLock"
		(sk[0] as Skeleton3D).add_child(_foot_lock)
		_foot_lock.base = _base_skeleton
		var helpers := YurchikHelpers.new()   # кости-помощники локтя и запястья, как в GMod — последним
		helpers.name = "ArmHelpers"
		(sk[0] as Skeleton3D).add_child(helpers)


## Невидимая копия скелета и второе дерево с теми же узлами: там играет только основная последовательность
## (и всё, что не добавка), по ней YurchikFootLock ставит стопы.
func _build_base(root: Node) -> void:
	var sks := root.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return
	var src := sks[0] as Skeleton3D
	var base_root := Node3D.new()
	base_root.name = "FootLockBase"
	base_root.visible = false
	root.add_child(base_root)
	var parent: Node = base_root
	var rel := String(root.get_path_to(src.get_parent()))        # «Yurchik» — как в путях дорожек
	for part in rel.split("/", false):
		var n := Node3D.new()
		n.name = part
		parent.add_child(n)
		parent = n
	var sk := Skeleton3D.new()
	sk.name = src.name
	for i in src.get_bone_count():
		sk.add_bone(src.get_bone_name(i))
	for i in src.get_bone_count():
		sk.set_bone_parent(i, src.get_bone_parent(i))
		sk.set_bone_rest(i, src.get_bone_rest(i))
	sk.reset_bone_poses()
	parent.add_child(sk)
	_tree2 = AnimationTree.new()
	_tree2.name = "AnimationTreeBase"
	root.add_child(_tree2)
	_tree2.anim_player = _tree2.get_path_to(_anim)
	_tree2.root_node = _tree2.get_path_to(base_root)
	_tree2.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_tree2.tree_root = _bt
	_tree2.active = true
	_base_skeleton = sk


## Параметр в оба дерева. Во втором слои-добавки выключены, жесты-добавки не запускаются.
func _tset(path: String, v: Variant) -> void:
	_tree.set(path, v)
	if _tree2 == null:
		return
	if path.ends_with("/add_amount"):
		v = 0.0
	elif path == "parameters/land/request" or path == "parameters/attack/request":
		return
	_tree2.set(path, v)


## Молоток — не часть модели: в правую кисть вешается тот же предмет, что лежит на полу
## (item_hammer.gltf), рукоять в кулаке (точка хвата GMod, под хват HoldMelee).
## Узел называется "Hammer" — по нему его находит player.gd. Видимость ведёт player.gd.
func _attach_hammer(root: Node) -> Node3D:
	var sk := root.find_children("*", "Skeleton3D", true, false)
	if sk.is_empty():
		return null
	var att := BoneAttachment3D.new()
	att.name = "HammerHand"
	att.bone_name = "ValveBiped.Bip01_R_Hand"
	(sk[0] as Skeleton3D).add_child(att)
	var ham := (HAMMER_SCENE.instantiate() as Node3D)
	ham.name = "Hammer"
	ham.transform = HAMMER_IN_HAND
	ham.visible = false
	att.add_child(ham)
	return ham


func _filter(node: AnimationNode, bones: Array, ref_clip := "Idle") -> void:
	node.filter_enabled = true
	var ref := _anim.get_animation(ref_clip)
	for i in ref.get_track_count():
		var path := ref.track_get_path(i)
		if path.get_concatenated_subnames() in bones:
			node.set_filter_path(path, true)


func _clip(n: String) -> AnimationNodeAnimation:
	var a := AnimationNodeAnimation.new()
	a.animation = n
	return a


## Клип, кадр которого задаётся каждый кадр через parameters/<key>_seek/seek_request:
## сам он не идёт (<key>_ts — масштаб времени 0).
func _seek_clip(bt: AnimationNodeBlendTree, key: String, clip: String) -> void:
	bt.add_node(key + "_clip", _clip(clip))
	bt.add_node(key + "_seek", AnimationNodeTimeSeek.new())
	bt.add_node(key + "_ts", AnimationNodeTimeScale.new())
	bt.connect_node(key + "_seek", 0, key + "_clip")
	bt.connect_node(key + "_ts", 0, key + "_seek")


## Сетка 3×3 (blendwidth 3 blend move_y blend move_x): ряд — Blend3 по move_y, ряды — Blend3 по move_x,
## это и есть билинейное смешивание Source. Все клипы сетки одной длины и идут по общей фазе (sync).
func _grid(bt: AnimationNodeBlendTree, key: String, seq: String) -> String:
	var g := AnimationNodeBlend3.new()
	g.sync = true
	bt.add_node(key + "_g", g)
	for r in 3:
		var row := AnimationNodeBlend3.new()
		row.sync = true
		bt.add_node("%s_r%d" % [key, r], row)
		bt.connect_node(key + "_g", r, "%s_r%d" % [key, r])
		for c in 3:
			var clip := "%s_%s" % [seq, DIRS[r * 3 + c]]
			bt.add_node("%s_%d" % [key, r * 3 + c], _clip(clip))
			bt.connect_node("%s_r%d" % [key, r], c, "%s_%d" % [key, r * 3 + c])
	bt.add_node(key + "_ts", AnimationNodeTimeScale.new())
	bt.connect_node(key + "_ts", 0, key + "_g")
	if _anim.has_animation(seq + "_C"):
		_grid_len[seq] = _anim.get_animation(seq + "_C").length
	return key + "_ts"


## Слой прицела: кадры 0–8 aimlayer — вниз/середина/вверх × влево/центр/вправо, минус кадр 4.
## Ряд — Blend3 по рыску (−1 — вправо, +1 — влево), ряды — по тангажу (−1 — вверх, +1 — вниз).
func _aim_grid(bt: AnimationNodeBlendTree, name: String) -> String:
	var key := "aim_" + name
	if name == "none":
		bt.add_node(key, _clip(IDENT))
		return key
	var g := AnimationNodeBlend3.new()
	bt.add_node(key + "_g", g)
	if name == "BodyRotZ":       # body_rot_z: только рыск, blend aim_yaw 60 −60
		for c in 3:
			bt.add_node("%s_%d" % [key, c], _clip(["BodyRotZ_R", IDENT, "BodyRotZ_L"][c]))
			bt.connect_node(key + "_g", c, "%s_%d" % [key, c])
		return key + "_g"
	for r in 3:
		var row := AnimationNodeBlend3.new()
		bt.add_node("%s_r%d" % [key, r], row)
		bt.connect_node(key + "_g", r, "%s_r%d" % [key, r])
		var first: int = [6, 3, 0][r]          # вверх, середина, вниз; в ряду кадры: влево, центр, вправо
		for c in 3:
			var f: int = first + 2 - c
			bt.add_node("%s_%d" % [key, f], _clip("%s_%d" % [name, f]))
			bt.connect_node("%s_r%d" % [key, r], c, "%s_%d" % [key, f])
	return key + "_g"


## Веса трёх точек сетки (−1, 0, +1) при значении a — как Studio_LocalPoseParameter в Source.
static func _w3(a: float) -> Array:
	a = clampf(a, -1.0, 1.0)
	return [maxf(-a, 0.0), 1.0 - absf(a), maxf(a, 0.0)]


## move по направлению dir, при котором скорость сетки = spd (поиск делением пополам до края сетки).
func _grid_move(grid: String, dir: Vector2, spd: float) -> Vector2:
	if dir.length() < 0.001 or spd <= 0.0:
		return Vector2.ZERO
	var kmax := 1.0 / maxf(absf(dir.x), absf(dir.y))
	if _grid_eval(grid, dir * kmax).y <= spd:
		return dir * kmax
	var lo := 0.0
	var hi := kmax
	for i in 14:
		var mid := (lo + hi) * 0.5
		if _grid_eval(grid, dir * mid).y < spd:
			lo = mid
		else:
			hi = mid
	return dir * hi


## Сетка при move (x — move_x, y — move_y): циклов в секунду (Studio_CPS) и скорость root motion, м/с.
func _grid_eval(seq: String, move: Vector2) -> Vector2:
	var wx := _w3(move.x)
	var wy := _w3(move.y)
	var cps := 0.0
	var disp := Vector2.ZERO
	for r in 3:
		for c in 3:
			var w: float = wx[r] * wy[c]
			if w <= 0.0:
				continue
			var clip := "%s_%s" % [seq, DIRS[r * 3 + c]]
			var cyc: float = _cycle.get(clip, 1.0)
			cps += w / cyc
			disp += w * Vector2(r - 1, c - 1).normalized() * float(_speed.get(clip, 0.0)) * cyc
	return Vector2(cps, disp.length() * cps)


func _build_tree() -> AnimationNodeBlendTree:
	var bt := AnimationNodeBlendTree.new()
	# стойки × последовательности: Transition выбирает последовательность (как смена activity в GMod)
	var hold := AnimationNodeTransition.new()
	hold.xfade_time = seq_fade
	bt.add_node("hold", hold)
	for h in HOLDS.size():
		var suf: String = HOLDS[h]
		var tr := AnimationNodeTransition.new()
		tr.xfade_time = seq_fade
		bt.add_node("h%d_seq" % h, tr)
		for q in SEQS.size():
			tr.add_input(SEQS[q])
			var node := "h%d_%s" % [h, SEQS[q]]
			if GRIDS[q] != "":
				bt.connect_node("h%d_seq" % h, q, _grid(bt, node, GRIDS[q] + suf))
			elif q == JUMP:           # $MakeJump: не зациклен, доигрывает и стоит на последнем кадре
				var jc := "Jump" + suf
				bt.add_node(node, _clip(jc if _anim.has_animation(jc) else "Jump"))
				bt.add_node(node + "_ts", AnimationNodeTimeScale.new())
				bt.connect_node(node + "_ts", 0, node)
				bt.connect_node("h%d_seq" % h, q, node + "_ts")
			else:
				var idle: String = ("Idle" if q == 0 else "CrouchIdle") if suf == "" else ("Idle" if q == 0 else "CIdle") + suf
				bt.add_node(node, _clip(idle))
				bt.connect_node("h%d_seq" % h, q, node)
		hold.add_input("h%d" % h)
		bt.connect_node("hold", h, "h%d_seq" % h)
	var base := "hold"

	# приземление: жест ACT_LAND (HandlePlayerLanding, слот GESTURE_SLOT_JUMP) — добавка без плавного входа
	var land := AnimationNodeOneShot.new()
	land.fadein_time = 0.0
	land.fadeout_time = 0.0
	var land_clip := "GestureLand"
	if _anim.has_animation(land_clip):     # jump_land — добавка (gm_sequences.qci), на всё тело
		land.mix_mode = AnimationNodeOneShot.MIX_MODE_ADD
	else:
		land_clip = "JumpLand"
		_filter(land, LOWER)
	bt.add_node("land", land)
	bt.add_node("land_clip", _clip(land_clip))
	bt.add_node("land_ts", AnimationNodeTimeScale.new())
	bt.connect_node("land_ts", 0, "land_clip")
	bt.connect_node("land", 0, base)
	bt.connect_node("land", 1, "land_ts")
	base = "land"

	# слой прицела (aimlayer_* / body_rot_z): одна из сеток добавок, смена — плавно
	var aim_sel := AnimationNodeTransition.new()
	aim_sel.xfade_time = seq_fade
	bt.add_node("aim_sel", aim_sel)
	for i in AIMS.size():
		aim_sel.add_input(AIMS[i])
		bt.connect_node("aim_sel", i, _aim_grid(bt, AIMS[i]))
	var aim_add := AnimationNodeAdd2.new()
	bt.add_node("aim_add", aim_add)
	bt.connect_node("aim_add", 0, base)
	bt.connect_node("aim_add", 1, "aim_sel")
	base = "aim_add"
	# слои-добавки: дыхание, «живая» стойка, кулаки — вес задаёт текущая последовательность
	for k: String in LAYER_CLIPS:
		bt.add_node("lay_%s_clip" % k, _clip(LAYER_CLIPS[k]))
		bt.add_node("lay_" + k, AnimationNodeAdd2.new())
		bt.connect_node("lay_" + k, 0, base)
		bt.connect_node("lay_" + k, 1, "lay_%s_clip" % k)
		base = "lay_" + k
	# голова: head_rot_z (head_yaw) и head_rot_y (head_pitch) — autoplay-добавки на всех последовательностях
	if _anim.has_animation("HeadRotZ_L"):
		for k: String in ["head_yaw", "head_pitch"]:
			var b3 := AnimationNodeBlend3.new()
			bt.add_node(k + "_b", b3)
			var clips: Array = ["HeadRotZ_R", IDENT, "HeadRotZ_L"] if k == "head_yaw" else ["HeadRotY_Up", IDENT, "HeadRotY_Dn"]
			for c in 3:
				bt.add_node("%s_%d" % [k, c], _clip(clips[c]))
				bt.connect_node(k + "_b", c, "%s_%d" % [k, c])
			bt.add_node(k, AnimationNodeAdd2.new())
			bt.connect_node(k, 0, base)
			bt.connect_node(k, 1, k + "_b")
			base = k

	# удар — жест-добавка: range_melee (молоток) или range_fists_r / _l (кулаки, три высоты по aim_pitch −45…45)
	var att := AnimationNodeBlend3.new()
	att.sync = true
	bt.add_node("attack_b", att)
	for i in 3:
		var key: String = ["attack_up", "attack_mid", "attack_lo"][i]
		bt.add_node(key, _clip("GestureMelee"))
		bt.connect_node("attack_b", i, key)
	bt.add_node("attack_clip_ts", AnimationNodeTimeScale.new())
	bt.connect_node("attack_clip_ts", 0, "attack_b")

	var shot := AnimationNodeOneShot.new()      # жест GMod: вес 1 сразу, autokill в конце
	shot.fadein_time = 0.0
	shot.fadeout_time = 0.0
	shot.mix_mode = AnimationNodeOneShot.MIX_MODE_ADD
	bt.add_node("attack", shot)
	bt.connect_node("attack", 0, base)
	bt.connect_node("attack", 1, "attack_clip_ts")
	# старые удары кулаками (PunchA / PunchB) — клип на всё тело поверх
	var full := AnimationNodeOneShot.new()
	full.fadein_time = 0.06
	full.fadeout_time = 0.22
	bt.add_node("attack_full", full)
	bt.add_node("attack_full_clip", _clip("PunchA"))
	bt.add_node("attack_full_ts", AnimationNodeTimeScale.new())
	bt.connect_node("attack_full_ts", 0, "attack_full_clip")
	bt.connect_node("attack_full", 0, "attack")
	bt.connect_node("attack_full", 1, "attack_full_ts")

	# разовые действия поверх всего: act_upper — только верх тела (бросок, лечение), act_full — всё тело
	for key: String in ["act_upper", "act_full"]:
		var os := AnimationNodeOneShot.new()
		os.fadein_time = 0.08
		os.fadeout_time = 0.22
		if key == "act_upper":
			_filter(os, UPPER)
		bt.add_node(key, os)
		bt.add_node(key + "_clip", _clip("FlinchStomach"))
		bt.add_node(key + "_ts", AnimationNodeTimeScale.new())
		bt.connect_node(key + "_ts", 0, key + "_clip")
		bt.connect_node(key, 1, key + "_ts")
	bt.connect_node("act_upper", 0, "attack_full")
	bt.connect_node("act_full", 0, "act_upper")
	var top := "act_full"
	if _anim.has_animation(GRIP_CLIP):
		var grip := AnimationNodeBlend2.new()
		_filter(grip, FINGERS_R)
		bt.add_node("grip", grip)
		bt.add_node("grip_pose", _clip(GRIP_CLIP))
		bt.connect_node("grip", 0, "act_full")
		bt.connect_node("grip", 1, "grip_pose")
		top = "grip"

	# посадка за комп: кадр клипа ChairSit задаёт seat_time (pc_seat.gd ведёт его вперёд — садится,
	# назад — встаёт), всё тело. Вес ветки — _seat: на краях клипа поза — обычная стойка, поэтому
	# pc_seat.gd включает и выключает ветку сразу (snap_seat), когда переносит игрока в начало клипа.
	if _anim.has_animation(SEAT_CLIP):
		_seek_clip(bt, "seat", SEAT_CLIP)
		bt.add_node("seat", AnimationNodeBlend2.new())
		bt.connect_node("seat", 0, top)
		bt.connect_node("seat", 1, "seat_ts")
		base = "seat"
	else:
		base = top
	base = _build_desk(bt, base)
	# окно: кадр клипа WindowOpen задаёт window_time, всё тело. Края клипа — обычная стойка на месте у окна,
	# поэтому ветка включается и выключается сразу (snap_window), когда игрок встаёт на это место.
	if _anim.has_animation(WINDOW_CLIP):
		_seek_clip(bt, "window", WINDOW_CLIP)
		bt.add_node("window_mix", AnimationNodeBlend2.new())
		bt.connect_node("window_mix", 0, base)
		bt.connect_node("window_mix", 1, "window_ts")
		base = "window_mix"
	bt.connect_node("output", 0, base)
	return bt


## У стола: правая рука ходит за мышкой (BlendSpace2D по позам DeskMouse*, только правая рука), указательный
## кликает, пальцы левой жмут клавиши (только эти пальцы), поверх — тянется к кнопке питания (PowerReach, всё тело).
## Края всех поз совпадают с концом ChairSit, поэтому ветки включаются без рывка.
func _build_desk(bt: AnimationNodeBlendTree, base: String) -> String:
	if not _anim.has_animation("DeskMouseC"):
		return base
	var bs := AnimationNodeBlendSpace2D.new()
	for clip: String in DESK_MOUSE:
		if _anim.has_animation(clip):
			bs.add_blend_point(_clip(clip), DESK_MOUSE[clip])
	bt.add_node("mouse_bs", bs)
	var mouse := AnimationNodeBlend2.new()
	_filter(mouse, ARM_R, "DeskMouseC")
	bt.add_node("mouse", mouse)
	bt.connect_node("mouse", 0, base)
	bt.connect_node("mouse", 1, "mouse_bs")
	base = "mouse"
	var keys := {"click": ["DeskClick", [VB + "R_Finger1", VB + "R_Finger11", VB + "R_Finger12"]]}
	for f: String in DESK_TAPS:
		var fl: String = VB + "L_Finger" + FINGER_NO[f]
		keys["tap_" + f.to_lower()] = ["DeskTap" + f, [fl, fl + "1", fl + "2"]]
	for key: String in keys:
		if not _anim.has_animation(keys[key][0]):
			continue
		var b := AnimationNodeBlend2.new()
		_filter(b, keys[key][1], "DeskMouseC")
		bt.add_node(key, b)
		bt.add_node(key + "_clip", _clip(keys[key][0]))
		bt.connect_node(key, 0, base)
		bt.connect_node(key, 1, key + "_clip")
		base = key
	if _anim.has_animation(POWER_CLIP):
		_seek_clip(bt, "power", POWER_CLIP)
		bt.add_node("power_mix", AnimationNodeBlend2.new())
		bt.connect_node("power_mix", 0, base)
		bt.connect_node("power_mix", 1, "power_ts")
		base = "power_mix"
	return base


## Разовое действие: имя клипа (свои — Interact, Throw; GMod — FlinchStomach, FlinchHead, Wave, Laugh…);
## upper — только верх тела (жесты с предметами в GMod играются только на верх).
func play_action(clip: String, upper := false, rate := 1.0) -> void:
	if _tree == null or _dead or not _anim.has_animation(clip):
		return
	var key := "act_upper" if upper else "act_full"
	(_bt.get_node(key + "_clip") as AnimationNodeAnimation).animation = clip
	_tset("parameters/%s_ts/scale" % key, rate)
	_tset("parameters/%s/request" % key, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


func stop_action() -> void:
	if _tree == null or _dead:
		return
	for key: String in ["act_upper", "act_full"]:
		_tset("parameters/%s/request" % key, AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)


## Смерть — как в GMod: анимации нет, тело сразу становится рэгдоллом (физические кости),
## со скоростью, с которой двигался герой.
func play_death() -> void:
	if _tree == null or _dead:
		return
	_dead = true
	_tree.active = false
	if _tree2:
		_tree2.active = false
	if _foot_lock:
		_foot_lock.active = false
	if _lean_mod:
		_lean_mod.spine = Vector3.ZERO
		_lean_mod.hips_yaw = 0.0
	var sk_list := find_children("*", "Skeleton3D", true, false)
	if sk_list.is_empty():
		return
	var sk := sk_list[0] as Skeleton3D
	var body := get_parent() as CollisionObject3D
	var vel := Vector3.ZERO
	if body is CharacterBody3D:
		vel = (body as CharacterBody3D).velocity
	var sim := PhysicalBoneSimulator3D.new()
	sim.name = "Ragdoll"
	sk.add_child(sim)
	var made := {}
	for short: String in RAGDOLL:
		var bone := sk.find_bone(VB + short)
		if bone < 0:
			continue
		var spec: Array = RAGDOLL[short]
		var sc := sk.global_transform.basis.get_scale().x       # размеры — в метрах мира
		var g := sk.get_bone_global_pose(bone)                   # в осях скелета
		var r := float(spec[1]) / sc
		var end := sk.find_bone(VB + String(spec[0])) if spec[0] != "" else -1
		var tip_local: Vector3                                   # конец капсулы в осях кости
		if end >= 0:
			tip_local = g.affine_inverse() * sk.get_bone_global_pose(end).origin
		else:
			tip_local = Vector3(0.0, r * 2.0, 0.0)
		if tip_local.length() < r:
			tip_local = tip_local.normalized() * r * 2.0 if tip_local.length() > 0.001 else Vector3(0.0, r * 2.0, 0.0)
		var pb := PhysicalBone3D.new()
		pb.name = "PB_" + short
		pb.bone_name = VB + short
		pb.mass = 4.0 if short in ["Pelvis", "Spine2"] else 1.5
		pb.joint_type = PhysicalBone3D.JOINT_TYPE_HINGE if short.ends_with("Calf") or short.ends_with("Forearm") 				else PhysicalBone3D.JOINT_TYPE_CONE
		if pb.joint_type == PhysicalBone3D.JOINT_TYPE_CONE:
			pb.set("joint_constraints/swing_span", 50.0)
			pb.set("joint_constraints/twist_span", 30.0)
		else:
			pb.set("joint_constraints/angular_limit_enabled", true)
		# как «Создать физический скелет» в редакторе Godot: тело посередине кости, −Z смотрит на конец
		var off := Transform3D.IDENTITY
		var up := Vector3.UP if absf(tip_local.normalized().dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
		off = off.looking_at(tip_local, up)
		off.origin = tip_local * 0.5
		pb.body_offset = off
		var cs := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = r
		cap.height = maxf(tip_local.length() + r, r * 2.0)
		cs.shape = cap
		cs.transform = Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(0, -1, 0)), Vector3.ZERO)
		pb.add_child(cs)
		if body:
			pb.collision_layer = 0
			pb.collision_mask = body.collision_mask
		sim.add_child(pb)
		pb.linear_velocity = vel
		made[short] = pb
	if body:
		body.set_deferred("collision_layer", 0)
	sim.physical_bones_start_simulation()


## clip — удар молотком или кулаком (имена клипов задаёт player.gd).
func play_attack(clip: String) -> void:
	if _tree and not clip.begins_with("Gesture"):   # обычный клип на всё тело (старые удары кулаками)
		if _anim.has_animation(clip):
			(_bt.get_node("attack_full_clip") as AnimationNodeAnimation).animation = clip
		_tset("parameters/attack_full_ts/scale", attack_rate)
		_tset("parameters/attack_full/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
		return
	if _tree:
		# жест в трёх высотах (кулаки: _Up/_Mid/_Lo по aim_pitch −45…45) или один клип (молоток)
		var three := _anim.has_animation(clip + "_Mid")
		for i in 3:
			var n := _bt.get_node(["attack_up", "attack_mid", "attack_lo"][i]) as AnimationNodeAnimation
			var c: String = clip + ["_Up", "_Mid", "_Lo"][i] if three else clip
			if _anim.has_animation(c):
				n.animation = c
		_tset("parameters/attack_b/blend_amount", clampf(aim_pitch / 45.0, -1.0, 1.0) if three else 0.0)
		_tset("parameters/attack_clip_ts/scale", attack_rate)
		_tset("parameters/attack/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


## Длина удара в секундах — по ней player.gd считает, когда удар закончится.
func attack_length(clip: String) -> float:
	for c: String in [clip, clip + "_Mid"]:
		if _anim and _anim.has_animation(c):
			return _anim.get_animation(c).length / attack_rate
	return 0.83


## speed — со знаком (назад < 0); sprint 0..1; state: 0 обычный, 1 замах (ПКМ), 2 удар;
## move_angle — куда идёт герой относительно взгляда, рад (0 — вперёд, > 0 — влево);
## crouching — сидит на корточках; air — в воздухе (прыжок, падение); vy — вертикальная скорость, м/с.
func update_anim(delta: float, speed: float, _sprint: float, state: int, yaw_rate: float, accel: float,
		move_angle := 0.0, crouching := false, air := false, vy := 0.0) -> void:
	if _tree == null or _dead:
		return
	_time += delta
	var spd := absf(speed)
	var units := spd / UNIT
	var units3 := Vector2(spd, vy).length() / UNIT      # GM:UpdateAnimation берёт полную скорость (с вертикалью)
	_update_body_yaw(delta, units3)
	move_angle += aim_yaw_rad()                         # направление шага — относительно ног, а не взгляда
	_update_jump(air, units)
	# стойка: молоток в руке — melee; ПКМ или удар без молотка — кулаки; иначе пустые руки
	var holding := _hammer != null and _hammer.is_visible_in_tree()
	var hold := 1 if holding else (2 if state != 0 else 0)
	# после удара кулаком (или ПКМ) руки ещё fist_keep с держатся в боевой стойке, потом опускаются
	if hold == 2:
		_fist_left = fist_keep
	elif hold == 0 and _fist_left > 0.0:
		_fist_left -= delta
		hold = 2
	# последовательность — CalcMainActivity (base/gamemode/animations.lua)
	var seq := 0
	if _jumping:
		seq = JUMP
	elif crouching:
		seq = 4 if units > walk_from_units else 3
	elif units > run_from_units:
		seq = 2
	elif units > walk_from_units:
		seq = 1
	_set_hold_seq(hold, seq)

	# move_x, move_y — ComputePoseParam_MoveYaw: направление движения относительно взгляда × скорость / наибольшая
	# скорость сетки в этом направлении; скорость проигрывания — GM:UpdateAnimation: min(скорость / она же, 2)
	var dir := Vector2(cos(move_angle), -sin(move_angle))
	var grid: String = GRIDS[seq] + HOLDS[hold]
	var move := Vector2.ZERO
	var rate := 1.0
	if GRIDS[seq] != "":
		# move_x / move_y — такие, чтобы сетка шла ровно со скоростью героя (стопы не скользят), а скорость
		# проигрывания растёт только когда сетка уже на краю. Источник делит на скорость сетки в единичном
		# направлении, и по диагонали (там в смеси есть центр-стойка) ноги крутились в 1.5 раза быстрее.
		move = _grid_move(grid, dir, spd)
		var gs := _grid_eval(grid, move).y
		if units3 > 0.2 and gs > 0.01:
			rate = clampf(spd / gs, 1.0, 2.0) if units > walk_from_units else 1.0
	elif units3 > 0.2 and seq == JUMP:
		rate = 2.0             # у прыжка нет своей скорости: скорость / 0 → min(…, 2)
	if air and units3 >= 1000.0:
		rate = 0.1
	for h in HOLDS.size():
		_tset("parameters/h%d_jump_ts/scale" % h, rate)
	for h in HOLDS.size():
		for q in SEQS.size():
			if GRIDS[q] == "":
				continue
			var key := "h%d_%s" % [h, SEQS[q]]
			var g: String = GRIDS[q] + HOLDS[h]
			for r in 3:
				_tset("parameters/%s_r%d/blend_amount" % [key, r], move.y)
			_tset("parameters/%s_g/blend_amount" % key, move.x)
			_tset("parameters/%s_ts/scale" % key, rate * _grid_len.get(g, 1.0) * _grid_eval(g, move).x)
	_crouch = lerpf(_crouch, 1.0 if crouching and not air else 0.0, 1.0 - exp(-8.0 * delta))
	_update_layers(delta, hold, seq)

	# фаза шагов для покачивания камеры: π на шаг (|sin| — одна волна на шаг)
	var cycles := rate * _grid_eval(grid, move).x if GRIDS[seq] != "" else 0.0
	if air:
		cycles = 0.0
	step_phase += delta * TAU * cycles

	# процедурные наклоны (в GMod их нет, по умолчанию 0) и дыхание за компом
	var lean_fwd := clampf(accel * lean_accel, -0.15, 0.15)
	var lean_roll := clampf(-yaw_rate * lean_turn * clampf(spd / 2.0, 0.0, 1.5), -0.25, 0.25)
	_lean = _lean.lerp(Vector2(lean_fwd, lean_roll), 1.0 - exp(-6.0 * delta))
	if _lean_mod:
		var br := sin(_time * 1.3) * desk_breath * desk_w   # за компом — еле заметно
		_lean_mod.spine = Vector3(_lean.x + br, 0.0, _lean.y)
		_lean_mod.hips_yaw = 0.0

	# хват молотка: пока молоток виден в руке (не в сумке, рука не с телефоном, не за компом)
	_grip = move_toward(_grip, 1.0 if holding else 0.0, delta * 8.0)
	_tset("parameters/grip/blend_amount", _grip)

	# кресло: клип стоит на кадре seat_time; вес быстро набирается в начале и уходит, когда встал
	_seat = move_toward(_seat, 1.0 if seat_time >= 0.0 else 0.0, delta * 6.0)
	_tset("parameters/seat/blend_amount", _seat)
	if seat_time >= 0.0:
		_tset("parameters/seat_seek/seek_request", seat_time)
	_update_desk(delta)
	if _bt.has_node("window_mix"):
		# начало и конец WindowOpen — стойка, как у Idle: включаем сразу
		_tset("parameters/window_mix/blend_amount", 1.0 if window_time >= 0.0 else 0.0)
		if window_time >= 0.0:
			_tset("parameters/window_seek/seek_request", window_time)

	_tree.advance(delta)
	if _tree2:
		_tree2.advance(delta)


## Смена стойки и последовательности (как смена sequence в GMod: новая плавно проявляется за seq_fade).
func _set_hold_seq(hold: int, seq: int) -> void:
	if seq != _seq:
		# переход — за fadein новой последовательности (прыжок 0.2), из прыжка — за его fadeout
		var fade := jump_fade if seq == JUMP or _seq == JUMP else seq_fade
		_seq = seq
		for h in HOLDS.size():
			(_bt.get_node("h%d_seq" % h) as AnimationNodeTransition).xfade_time = fade
			_tset("parameters/h%d_seq/transition_request" % h, SEQS[seq])
	if hold != _hold:
		_hold = hold
		_tset("parameters/hold/transition_request", "h%d" % hold)


## Отставание тела от взгляда — CMultiPlayerAnimState::ComputePoseParam_AimYaw: пока стоит, ноги на месте,
## а когда взгляд уходит дальше 45°, цель ног сдвигается на 45° и ноги доворачивают (ConvergeYawAngles,
## 720°/с, медленнее у самой цели). На ходу ноги смотрят туда же, куда взгляд. Разница — aim_yaw.
func _update_body_yaw(delta: float, units3: float) -> void:
	var p := get_parent() as Node3D
	if p == null:
		return
	var eye := p.global_rotation.y
	var forced := seat_time >= 0.0 or window_time >= 0.0 or power_time >= 0.0
	if not _feet_init or forced or units3 > 1.0:
		_goal_feet = eye
		if not _feet_init or forced:
			_feet_yaw = eye
		_feet_init = true
	else:
		var d := angle_difference(eye, _goal_feet)        # goal − eye
		if absf(d) > deg_to_rad(45.0):
			_goal_feet += deg_to_rad(45.0) * (-1.0 if d > 0.0 else 1.0)
	_goal_feet = wrapf(_goal_feet, -PI, PI)
	var dy := angle_difference(_feet_yaw, _goal_feet)
	if dy != 0.0:
		var step := deg_to_rad(720.0) * delta * clampf(absf(dy) / deg_to_rad(60.0), 0.01, 1.0)
		_feet_yaw = _goal_feet if absf(dy) < step else wrapf(_feet_yaw + step * signf(dy), -PI, PI)
	rotation.y = _rot0 + angle_difference(eye, _feet_yaw)
	aim_yaw = rad_to_deg(angle_difference(_feet_yaw, eye))   # > 0 — взгляд левее ног


func aim_yaw_rad() -> float:
	return deg_to_rad(aim_yaw)


## HandlePlayerJumping + HandlePlayerLanding (base/gamemode/animations.lua): прыжок — с толчка до касания
## (не раньше 0.2 с); падение без прыжка — ноги «идут по воздуху», пока скорость по горизонтали не упадёт
## до 0.5 юнита/с. Касание земли — жест ACT_LAND.
func _update_jump(air: bool, units: float) -> void:
	_air = 1.0 if air else 0.0
	if jump_v0 > 0.0 and _prev_v0 <= 0.0:       # PLAYERANIMEVENT_JUMP
		_jumping = true
		_jump_start = _time
		_restart_main()
	_prev_v0 = jump_v0
	if not _jumping and air and _was_air and units * units < 0.25:
		_jumping = true
		_jump_start = -1.0
	if _jumping and not air and _time - _jump_start > 0.2:
		_jumping = false
		_restart_main()
	if _was_air and not air:
		_tset("parameters/land_ts/scale", 1.0)
		_tset("parameters/land/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	_was_air = air


## AnimRestartMainSequence: текущая последовательность — с начала.
func _restart_main() -> void:
	if _seq >= 0:
		var q: String = SEQS[_seq]
		for h in HOLDS.size():
			_tset("parameters/h%d_seq/transition_request" % h, q)


## Слои поверх последовательности: прицел (по aim_yaw / aim_pitch) и добавки с весом 0…1.
func _update_layers(delta: float, hold: int, seq: int) -> void:
	var lay: Array = LAYERS[HOLDS[hold]][seq]
	var aim: String = lay[0]
	var adds: Array = lay[1]
	_tset("parameters/aim_sel/transition_request", aim)
	for k: String in LAYER_CLIPS:
		_layer_w[k] = move_toward(_layer_w[k], 1.0 if k in adds else 0.0, delta / seq_fade)
		_tset("parameters/lay_%s/add_amount" % k, _layer_w[k])
	_tset("parameters/aim_add/add_amount", 1.0)
	for name: String in AIMS:
		if name == "none" or not _aim_meta.has(name):
			continue
		var m: Dictionary = _aim_meta[name]
		var ay := clampf(aim_yaw / float(m["yaw_left"]), 0.0, 1.0) if aim_yaw >= 0.0 \
				else -clampf(aim_yaw / float(m["yaw_right"]), 0.0, 1.0)
		if name == "BodyRotZ":
			_tset("parameters/aim_BodyRotZ_g/blend_amount", ay)
			continue
		var ap := clampf(aim_pitch / float(m["pitch_down"]), 0.0, 1.0) if aim_pitch >= 0.0 \
				else -clampf(aim_pitch / float(m["pitch_up"]), 0.0, 1.0)
		for r in 3:
			_tset("parameters/aim_%s_r%d/blend_amount" % [name, r], ay)
		_tset("parameters/aim_%s_g/blend_amount" % name, ap)
	# голова смотрит туда же, куда взгляд (head_yaw 75…−75, head_pitch 60…−60)
	if _bt.has_node("head_yaw") and not _head_meta.is_empty():
		_tset("parameters/head_yaw_b/blend_amount", clampf(aim_yaw / 75.0, -1.0, 1.0))
		_tset("parameters/head_pitch_b/blend_amount", clampf(aim_pitch / 60.0, -1.0, 1.0))
		_tset("parameters/head_yaw/add_amount", 1.0)
		_tset("parameters/head_pitch/add_amount", 1.0)


## Живые руки у стола и клип кнопки питания (см. _build_desk).
func _update_desk(delta: float) -> void:
	if not _bt.has_node("mouse"):
		return
	var live := desk_live and seat_time >= 0.0 and power_time < 0.0
	desk_w = move_toward(desk_w, 1.0 if live else 0.0, delta * 4.0)
	_desk_mouse = _desk_mouse.lerp(desk_mouse.clamp(-Vector2.ONE, Vector2.ONE), 1.0 - exp(-20.0 * delta))
	_tset("parameters/mouse_bs/blend_position", _desk_mouse)
	_tset("parameters/mouse/blend_amount", desk_w)
	# палец доходит до кнопки/клавиши за ~60 мс и так же отпускает
	_click = move_toward(_click, 1.0 if desk_click and live else 0.0, delta * 16.0)
	if _bt.has_node("click"):
		_tset("parameters/click/blend_amount", smoothstep(0.0, 1.0, _click) * desk_w)
	for i in DESK_TAPS.size():
		_taps[i] = move_toward(_taps[i], 1.0 if desk_keys[i] and live else 0.0, delta * 16.0)
		var key := "tap_" + String(DESK_TAPS[i]).to_lower()
		if _bt.has_node(key):
			_tset("parameters/%s/blend_amount" % key, smoothstep(0.0, 1.0, _taps[i]) * desk_w)
	if _bt.has_node("power_mix"):
		# начало и конец PowerReach — поза у стола, как конец ChairSit: включаем сразу
		_tset("parameters/power_mix/blend_amount", 1.0 if power_time >= 0.0 else 0.0)
		if power_time >= 0.0:
			_tset("parameters/power_seek/seek_request", power_time)


## Длина клипа PowerReach, с (0 — клипа нет).
func power_length() -> float:
	if _anim and _anim.has_animation(POWER_CLIP):
		return _anim.get_animation(POWER_CLIP).length
	return 0.0


## Длина клипа WindowOpen, с (0 — клипа нет).
func window_length() -> float:
	if _anim and _anim.has_animation(WINDOW_CLIP):
		return _anim.get_animation(WINDOW_CLIP).length
	return 0.0


## Длина клипа посадки, с (0 — клипа нет).
func seat_length() -> float:
	if _anim and _anim.has_animation(SEAT_CLIP):
		return _anim.get_animation(SEAT_CLIP).length
	return 0.0


## Сразу включить (true) или выключить ветку посадки, без плавного перехода: тело переносится
## из обычной стойки в начало клипа ChairSit (там та же стойка, но на другом месте относительно узла игрока).
func snap_seat(on: bool) -> void:
	_seat = 1.0 if on else 0.0
	if _tree:
		_tset("parameters/seat/blend_amount", _seat)
		if on and seat_time >= 0.0:
			_tset("parameters/seat_seek/seek_request", seat_time)
		# поза — сразу, в этом же кадре: иначе голова кадр стоит в старой позе на новом месте,
		# и взгляд, посчитанный от неё (pc_seat.gd), дёргается на ~20°
		_tree.advance(0.0)
		if _tree2:
			_tree2.advance(0.0)
	_hide_until_skinned()


## Кости уже в новой позе, но скиннинг меша скелет пересчитывает только в своём шаге обработки следующего
## кадра (у него есть модификаторы — Lean, PhoneArm). Узел игрока при этом уже перенесён, и один кадр меш
## рисуется на новом месте со старым скином: тело в стойке стоит прямо в кресле. Прячем тело на этот кадр.
func _hide_until_skinned() -> void:
	if not visible:
		return
	visible = false
	await get_tree().process_frame     # в этом кадре скелет пересчитает скин до отрисовки
	visible = true
