@tool
class_name CofReferenceCamera
extends Camera3D
## Камера сцены-эталона карты Cry of Fear (CofMap). Ставится ровно туда, откуда снят кадр в игре:
## в консоли CoF команда spec_pos печатает «spec_pos x y z pitch yaw» (место глаз и взгляд,
## engine_hw/CL_MAIN.C GetPos) — эту строку вставить в «Место из spec_pos».
## Пусто — встаёт в info_player_start (глаза на 28 юнитов выше, VEC_VIEW).
## Угол обзора как в CoF: 90° по горизонтали при любом экране (CalcFov, Vert−).
## В игре: правая кнопка мыши — смотреть, WASD/Q/E — лететь, Shift — быстрее,
## P — напечатать своё место строкой spec_pos (для сверки с игрой).

@export var map: CofMap
@export var spec_pos := "":
	set(v):
		spec_pos = v
		if is_inside_tree():
			place()
@export var speed := 4.0

var _look := false


func _ready() -> void:
	keep_aspect = Camera3D.KEEP_WIDTH
	fov = 90.0
	near = 4.0 * CofMap.UNIT
	far = 4096.0 * CofMap.UNIT
	place.call_deferred()


func place() -> void:
	var p := spec_pos.replace("spec_pos", "").strip_edges().split(" ", false)
	if p.size() >= 5:
		var o := Vector3(float(p[0]), float(p[1]), float(p[2]))
		global_transform = Transform3D(CofMap.basis_from_angles(float(p[3]), float(p[4])), CofMap.to_godot(o))
		return
	if map == null or map.meta.is_empty():
		return
	for e: Dictionary in map.entities("info_player_start"):
		var o: PackedStringArray = str(e.get("origin", "0 0 0")).split(" ")
		var a: PackedStringArray = str(e.get("angles", "0 0 0")).split(" ")
		var gs := Vector3(float(o[0]), float(o[1]), float(o[2]) + 28.0)
		global_transform = Transform3D(CofMap.basis_from_angles(float(a[0]), float(a[1])), CofMap.to_godot(gs))
		return


func current_spec_pos() -> String:
	var gs := CofMap.to_goldsrc(global_position)
	var e := global_basis.get_euler(EULER_ORDER_YXZ)
	return "spec_pos %.1f %.1f %.1f %.1f %.1f" % [gs.x, gs.y, gs.z, -rad_to_deg(e.x), fposmod(rad_to_deg(e.y), 360.0)]


func _unhandled_input(event: InputEvent) -> void:
	if Engine.is_editor_hint():
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		_look = event.pressed
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _look else Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and _look:
		var e := global_basis.get_euler(EULER_ORDER_YXZ)
		e.y -= event.relative.x * 0.003
		e.x = clampf(e.x - event.relative.y * 0.003, -1.55, 1.55)
		global_basis = Basis.from_euler(Vector3(e.x, e.y, 0.0), EULER_ORDER_YXZ)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_P:
		print(current_spec_pos())


func _process(delta: float) -> void:
	if Engine.is_editor_hint():
		return
	var d := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): d -= global_basis.z
	if Input.is_key_pressed(KEY_S): d += global_basis.z
	if Input.is_key_pressed(KEY_A): d -= global_basis.x
	if Input.is_key_pressed(KEY_D): d += global_basis.x
	if Input.is_key_pressed(KEY_E): d += Vector3.UP
	if Input.is_key_pressed(KEY_Q): d -= Vector3.UP
	var s := speed * (3.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
	global_position += d.normalized() * s * delta
