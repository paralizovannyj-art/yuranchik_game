class_name CofScreen
extends CanvasLayer
## Экранные эффекты движка Cry of Fear поверх картинки (кроме пост-обработки — она в CofPost):
## - затемнение экрана env_fade (на картах CoF их 459): V_ScreenFade и V_FadeAlpha (VIEW.C),
##   рисует R_PolyBlend (GL_RMAIN.C);
## - тряска камеры env_shake (15 на картах): V_ScreenShake, V_CalcShake, V_ApplyShake (VIEW.C);
## - чёрные полосы катсцен (сообщение BlackBars, HUDControl_guess.cpp);
## - приближение камеры cof_camerazoom (effects.cpp, CCofCameraZoom; плавный переход — hud_redraw.cpp)
##   и покачивание камеры, пока приближено или смотрим в телескоп;
## - картинка прицела телескопа cof_telescope (Scope_guess.cpp: gfx/vgui/telescope_scope.tga
##   в настоящих пикселях по центру, вокруг — чёрное; угол обзора 35).
## - вспышки игрока из player.cpp: красная при ранении, красное затемнение при смерти,
##   чёрное от близкого «незнакомца» (страх), белая при морфине;
## - покачивание взгляда «контузия» (сообщение Concuss → V_AddIdle в view.cpp) — после морфина.
## Один узел на сцену, найти его: CofScreen.find(self). Можно поставить сцену с этим узлом в уровень
## или создать из кода (add_child(CofScreen.new())).

## Флаги затемнения (shake.h): OUT — к цвету (без него — от цвета к картинке), MODULATE — умножение,
## STAYOUT — остаётся, пока не придёт новое.
const FFADE_OUT := 1
const FFADE_MODULATE := 2
const FFADE_STAYOUT := 4
const UNIT := 0.0254
const SCOPE_TEX := preload("res://graphics/cof/textures/telescope_scope.png")
## Обычный угол обзора CoF (iDefaultFOV, по горизонтали для экрана 4:3).
const DEFAULT_FOV := 90.0
## Скорость cl_zoomspeed (градусов в секунду).
const ZOOM_SPEED := 100.0
## Угол обзора телескопа (CoF_Telescope.cpp).
const TELESCOPE_FOV := 35.0

var _fade_rect: ColorRect
var _fade_mat: CanvasItemMaterial
var _bar_top: ColorRect
var _bar_bottom: ColorRect
var _bars_on := false
var _bar_frame := false

# cl.sf
var _fade_end := 0.0
var _fade_reset := 0.0
var _fade_total_end := 0.0
var _fade_speed := 0.0
var _fade_color := Color.BLACK
var _fade_alpha := 0
var _fade_flags := 0

# gVShake
var _sh_time := 0.0
var _sh_duration := 0.0
var _sh_amplitude := 0.0
var _sh_frequency := 0.0
var _sh_next := 0.0
var _sh_offset := Vector3.ZERO
var _sh_angle := 0.0
var _sh_applied := Vector3.ZERO
var _sh_applied_angle := 0.0
var _sh_cam: Camera3D
var _sh_cam_offset := Vector2.ZERO
var _sh_cam_roll := 0.0
var _sh_cam_roll_left := 0.0
var _old_time := 0.0
var _old_time_delta := 0.0

# приближение (gHUD.m_flFOV, g_iGunMode, m_flCameraZoomFOV) и прицел
var _z_cam: Camera3D
var _z_base_vfov := 0.0
var _z_fov := DEFAULT_FOV
var _z_target := DEFAULT_FOV
var _z_speed := 0.0
var _z_last_fixed := DEFAULT_FOV
var _z_return_at := -1.0
var _z_return_speed := 0.0
var _z_zoomed := false
var _z_next_sway := 0.0
var _scope: Control

# V_AddIdle: v_idlescale и что уже добавлено к камере и рукам
var _idle_scale := 0.0
var _idle_cam: Camera3D
var _idle_cam_rot := Vector3.ZERO
var _idle_cam_left := Vector3.ZERO
var _idle_vm := {}  # узел → добавленный поворот
var _trip_until := -1.0


static func find(from: Node) -> CofScreen:
	var list := from.get_tree().get_nodes_in_group("cof_screen")
	return list[0] if not list.is_empty() else null


func _ready() -> void:
	add_to_group("cof_screen")
	layer = 90
	_fade_rect = ColorRect.new()
	_fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade_rect.visible = false
	_fade_mat = CanvasItemMaterial.new()
	_fade_rect.material = _fade_mat
	add_child(_fade_rect)
	for i in 2:
		var r := ColorRect.new()
		r.color = Color.BLACK
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(r)
		if i == 0:
			_bar_top = r
		else:
			_bar_bottom = r
	_place_bars(true)
	_scope = Control.new()
	_scope.set_anchors_preset(Control.PRESET_FULL_RECT)
	_scope.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scope.visible = false
	add_child(_scope)
	var img := TextureRect.new()
	img.name = "Scope"
	img.texture = SCOPE_TEX
	img.stretch_mode = TextureRect.STRETCH_KEEP
	img.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scope.add_child(img)
	for i in 4:
		var r := ColorRect.new()
		r.color = Color.BLACK
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_scope.add_child(r)


func _time() -> float:
	return Time.get_ticks_msec() / 1000.0


## env_fade: цвет и сила (alpha 0..255), за сколько секунд (duration), сколько держится (hold), флаги.
## В env_fade: флаг 1 «Fade From» — без FFADE_OUT, флаг 2 — FFADE_MODULATE, «навсегда» — FFADE_STAYOUT.
func fade(color: Color, alpha: int, duration: float, hold: float, flags := FFADE_OUT) -> void:
	var t := _time()
	_fade_end = duration
	_fade_reset = hold
	_fade_color = color
	_fade_alpha = alpha
	_fade_flags = flags
	_fade_speed = 0.0
	if duration > 0.0:
		if flags & FFADE_OUT:
			if _fade_end != 0.0:
				_fade_speed = -float(_fade_alpha) / _fade_end
			_fade_end += t
			_fade_total_end = _fade_end
			_fade_reset += _fade_end
		else:
			if _fade_end != 0.0:
				_fade_speed = float(_fade_alpha) / _fade_end
			_fade_reset += t
			_fade_end += _fade_reset


## V_FadeAlpha
func _fade_value() -> int:
	var t := _time()
	if t > _fade_reset and t > _fade_end and not (_fade_flags & FFADE_STAYOUT):
		return 0
	var alpha := 0.0
	if _fade_flags & FFADE_STAYOUT:
		if (_fade_flags & FFADE_OUT) and _fade_total_end > t:
			alpha = _fade_alpha + _fade_speed * (_fade_total_end - t)
		else:
			_fade_end = t + 0.1
			alpha = _fade_alpha
	else:
		if _fade_flags & FFADE_OUT:
			alpha = _fade_alpha + _fade_speed * (_fade_end - t)
		else:
			alpha = _fade_speed * (_fade_end - t)
	return int(clampf(alpha, 0.0, _fade_alpha))


## env_shake: amplitude — юниты (до 16), frequency — 0.1…255, duration — секунды.
## radius в env_shake решает, кого трясти; здесь трясётся камера, которая сейчас смотрит.
func shake(amplitude: float, frequency: float, duration: float) -> void:
	_sh_duration = duration
	_sh_time = duration + _time()
	if amplitude > _sh_amplitude:
		_sh_amplitude = amplitude
	_sh_frequency = frequency
	_sh_next = 0.0


## Снять затемнение (в игре — при загрузке/возрождении).
func clear_fade() -> void:
	_fade_flags = 0
	_fade_end = 0.0
	_fade_reset = 0.0
	_fade_total_end = 0.0


## Ранение (player.cpp, TakeDamage): если удар не смертельный и не от падения —
## красная вспышка (48, 0, 0), сила 50, гаснет за 0.2 с.
func damage_flash() -> void:
	fade(Color8(48, 0, 0), 50, 0.2, 0.0, 0)


## Смерть (player.cpp, Killed): экран за 5 с краснеет до (128, 0, 0) силой 64 и остаётся так.
func death_fade() -> void:
	fade(Color8(128, 0, 0), 64, 5.0, 1.0, FFADE_OUT | FFADE_STAYOUT)


## Страх рядом с «незнакомцем» (player.cpp, HeartBeatCheck): чёрная вспышка на 0.5 с с задержкой 1 с,
## сила по расстоянию в юнитах: 200–300 → 64, 100–200 → 96, 75–100 → 128, ближе 75 → 192.
## В игре зовётся каждый кадр, пока он рядом. Дальше 300 — ничего.
func fear_fade(distance_units: float) -> void:
	var a := 0
	if distance_units > 200.0 and distance_units <= 300.0:
		a = 64
	elif distance_units > 100.0 and distance_units <= 200.0:
		a = 96
	elif distance_units > 75.0 and distance_units <= 100.0:
		a = 128
	elif distance_units > 0.0 and distance_units <= 75.0:
		a = 192
	if a > 0:
		fade(Color.BLACK, a, 0.5, 1.0, 0)


## «Контузия» (сообщение Concuss, v_idlescale): взгляд медленно плавает —
## крен scale·sin(t·0.5)·0.1°, наклон scale·sin(t)·0.3°, поворот scale·sin(t·2)·0.3°.
## Руки (узлы в группе "cof_viewmodel" внутри камеры) плавают обратно (V_CalcGunAngle). 0 — выкл.
func concuss(scale: float) -> void:
	_idle_scale = scale


## Морфин (player.cpp, MorphineTrip): белая вспышка 0.25 с силой 64, «туннель» на экране (Blur)
## и контузия 10 — на 30 секунд. stop_morphine_trip() — досрочно.
func morphine_trip(seconds := 30.0) -> void:
	fade(Color8(255, 255, 255), 64, 0.25, 0.0, 0)
	get_tree().call_group("cof_post", "set_tunnel", true)
	concuss(10.0)
	_trip_until = _time() + seconds


func stop_morphine_trip() -> void:
	_trip_until = -1.0
	get_tree().call_group("cof_post", "set_tunnel", false)
	concuss(0.0)


## Чёрные полосы сверху и снизу (катсцена). Въезжают и уезжают на 1/15 высоты каждый второй кадр.
func set_black_bars(on: bool) -> void:
	_bars_on = on


## cof_camerazoom: приблизить до zoom_fov (градусы, как в игре — по горизонтали при 4:3)
## со скоростью zoom_speed градусов/с (в игре поле zoomtime), через return_time секунд вернуть 90:
## smooth_return (флаг 1) — так же плавно, иначе сразу. zoom_speed 666 — мгновенно.
func camera_zoom(zoom_fov: float, zoom_speed: float, return_time: float, smooth_return := false) -> void:
	_z_speed = zoom_speed
	_z_target = zoom_fov
	_z_zoomed = true
	_z_next_sway = _time()
	_z_return_at = _time() + return_time
	_z_return_speed = zoom_speed if smooth_return else 666.0


## Прицел телескопа: картинка по центру, вокруг чёрное, угол обзора 35 (выкл — снова 90, сразу).
func set_scope(on: bool) -> void:
	_scope.visible = on
	_z_return_at = -1.0
	_z_target = TELESCOPE_FOV if on else DEFAULT_FOV
	_z_speed = 0.0  # телескоп меняет угол со скоростью cl_zoomspeed
	_z_zoomed = on
	_z_next_sway = _time()


## Горизонтальный угол CoF (4:3) → вертикальный угол камеры Godot.
static func cof_fov_to_vertical(fov_x: float) -> float:
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(fov_x) * 0.5) * 0.75))


func _place_scope() -> void:
	var size := get_viewport().get_visible_rect().size
	var w := float(SCOPE_TEX.get_width())
	var h := float(SCOPE_TEX.get_height())
	var x := roundf(size.x * 0.5 - w * 0.5)
	var y := roundf(size.y * 0.5 - h * 0.5)
	var img := _scope.get_child(0) as Control
	img.position = Vector2(x, y)
	img.size = Vector2(w, h)
	var rects := [Rect2(0, 0, x, size.y), Rect2(x + w, 0, size.x - x - w, size.y),
		Rect2(x, 0, w, y), Rect2(x, y + h, w, size.y - y - h)]
	for i in 4:
		var r := _scope.get_child(i + 1) as Control
		r.position = rects[i].position
		r.size = rects[i].size


## Переход угла обзора как в hud_redraw.cpp: скорость × max(|разница|, 30) / 30
## (×2 у прицела 30°), 666 — сразу; пока приближено — камера чуть покачивается
## (каждые 0.05 с на ±0.25° вверх-вниз и вбок).
func _update_zoom(frametime: float) -> void:
	var t := _time()
	var cam := get_viewport().get_camera_3d()
	if cam != _z_cam:
		_z_cam = cam
		if cam:
			_z_base_vfov = cam.fov
		_z_fov = DEFAULT_FOV
	if cam == null:
		return
	if _z_return_at >= 0.0 and t >= _z_return_at:
		_z_return_at = -1.0
		_z_target = DEFAULT_FOV
		_z_speed = _z_return_speed
		_z_zoomed = false
	if _z_fov == _z_target and not _z_zoomed and is_equal_approx(_z_fov, DEFAULT_FOV):
		_z_base_vfov = cam.fov  # не приближено — угол камеры свой
		return
	var mod := maxf(absf(_z_target - _z_fov), 30.0)
	if is_equal_approx(_z_last_fixed, 30.0):
		mod *= 2.0
	mod /= 30.0
	var speed := ZOOM_SPEED if _z_speed <= 0.0 else _z_speed
	if speed >= 666.0:
		_z_fov = _z_target
	elif _z_fov < _z_target:
		_z_fov = minf(_z_fov + frametime * speed * mod, _z_target)
	elif _z_fov > _z_target:
		_z_fov = maxf(_z_fov - frametime * speed * mod, _z_target)
	if _z_fov == _z_target:
		_z_last_fixed = _z_fov
	# угол камеры: обычные 90 — это её собственный fov, остальное — в той же пропорции
	var k := tan(deg_to_rad(_z_fov) * 0.5) / tan(deg_to_rad(DEFAULT_FOV) * 0.5)
	cam.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(_z_base_vfov) * 0.5) * k))
	if _z_zoomed and t > _z_next_sway:
		cam.rotation.x -= deg_to_rad(randf_range(-0.25, 0.25))
		cam.rotation.y -= deg_to_rad(randf_range(-0.25, 0.25))
		_z_next_sway = t + 0.05


func _bar_height() -> float:
	return roundf(get_viewport().get_visible_rect().size.y / 480.0 * 25.0)


func _place_bars(hidden: bool) -> void:
	var size := get_viewport().get_visible_rect().size
	var h := _bar_height()
	_bar_top.size = Vector2(size.x, h)
	_bar_bottom.size = Vector2(size.x, h)
	if hidden:
		_bar_top.position = Vector2(0, -h)
		_bar_bottom.position = Vector2(0, size.y)


func _process(_delta: float) -> void:
	# затемнение (R_PolyBlend)
	var a := _fade_value()
	_fade_rect.visible = a > 0
	if a > 0:
		if _fade_flags & FFADE_MODULATE:
			_fade_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
			var c := Color(
				float((_fade_color.r8 * a + (255 - a) * 255) >> 8) / 255.0,
				float((_fade_color.g8 * a + (255 - a) * 255) >> 8) / 255.0,
				float((_fade_color.b8 * a + (255 - a) * 255) >> 8) / 255.0, 1.0)
			_fade_rect.color = c
		else:
			_fade_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_MIX
			_fade_rect.color = Color(_fade_color.r, _fade_color.g, _fade_color.b, a / 255.0)
	# полосы
	_place_bars(false)
	var size := get_viewport().get_visible_rect().size
	var h := _bar_height()
	var speed := maxf(floorf(h / 15.0), 1.0)
	_bar_frame = not _bar_frame
	if _bar_frame:
		var y := _bar_top.position.y
		var y2 := _bar_bottom.position.y
		if _bars_on:
			y = minf(y + speed, 0.0)
			y2 = maxf(y2 - speed, size.y - h)
		else:
			y = maxf(y - speed, -h)
			y2 = minf(y2 + speed, size.y)
		_bar_top.position.y = y
		_bar_bottom.position.y = y2
	if _scope.visible:
		_place_scope()
	_calc_shake()
	_update_zoom(_old_time_delta)
	if _trip_until >= 0.0 and _time() > _trip_until:
		stop_morphine_trip()
	_apply_idle()


## V_AddIdle (камера) и V_CalcGunAngle (руки). Углы GoldSrc: наклон вниз +, поворот влево +.
func _apply_idle() -> void:
	# снять прошлую добавку, только если камеру после нас никто не переставил
	# (игрок каждый кадр задаёт камере поворот заново — тогда снимать нечего)
	if _idle_cam and is_instance_valid(_idle_cam) and _idle_cam.rotation.is_equal_approx(_idle_cam_left):
		_idle_cam.rotation -= _idle_cam_rot
	_idle_cam_rot = Vector3.ZERO
	for n: Node3D in _idle_vm:
		if is_instance_valid(n):
			n.rotation -= _idle_vm[n]
	_idle_vm.clear()
	var cam := get_viewport().get_camera_3d()
	_idle_cam = cam
	if cam == null or _idle_scale == 0.0:
		return
	var t := _time()
	var roll := _idle_scale * sin(t * 0.5) * 0.1
	var pitch := _idle_scale * sin(t * 1.0) * 0.3
	var yaw := _idle_scale * sin(t * 2.0) * 0.3
	_idle_cam_rot = Vector3(deg_to_rad(-pitch), deg_to_rad(yaw), deg_to_rad(roll))
	cam.rotation += _idle_cam_rot
	_idle_cam_left = cam.rotation
	# руки: крен −idle (а камера +idle → относительно камеры −2), поворот 0 (−idle к камере),
	# наклон: в игре вычитается половина, но у модели знак наклона обратный — выходит +0.5 к камере
	var vm_rot := Vector3(deg_to_rad(-0.5 * pitch), deg_to_rad(-yaw), deg_to_rad(-2.0 * roll))
	for n in get_tree().get_nodes_in_group("cof_viewmodel"):
		var n3 := n as Node3D
		if n3 and cam.is_ancestor_of(n3):
			n3.rotation += vm_rot
			_idle_vm[n3] = vm_rot


## V_CalcShake + V_ApplyShake (сдвиг камеры и крен)
func _calc_shake() -> void:
	var t := _time()
	var frametime := t - _old_time
	_old_time_delta = clampf(frametime, 0.0, 0.1)
	_old_time = t
	var cam := get_viewport().get_camera_3d()
	# снять прошлый сдвиг, если камера та же
	if _sh_cam and is_instance_valid(_sh_cam):
		_sh_cam.h_offset -= _sh_cam_offset.x
		_sh_cam.v_offset -= _sh_cam_offset.y
		if is_equal_approx(_sh_cam.rotation.z, _sh_cam_roll_left):
			_sh_cam.rotation.z -= _sh_cam_roll
	_sh_cam_offset = Vector2.ZERO
	_sh_cam_roll = 0.0
	_sh_cam = cam
	if t > _sh_time or _sh_duration <= 0.0 or _sh_amplitude <= 0.0 or _sh_frequency <= 0.0:
		if _sh_time != 0.0:
			_sh_time = 0.0
			_sh_applied = Vector3.ZERO
			_sh_applied_angle = 0.0
		return
	if t > _sh_next:
		_sh_next = t + _sh_duration / _sh_frequency
		_sh_offset = Vector3(randf_range(-_sh_amplitude, _sh_amplitude), randf_range(-_sh_amplitude, _sh_amplitude), randf_range(-_sh_amplitude, _sh_amplitude))
		_sh_angle = randf_range(-_sh_amplitude * 0.25, _sh_amplitude * 0.25)
	var fraction := (t - _sh_time) / _sh_duration
	var freq := (_sh_frequency / fraction) * _sh_frequency if fraction != 0.0 else 0.0
	fraction *= fraction
	fraction = fraction * sin(t * freq)
	_sh_applied = fraction * _sh_offset
	_sh_applied_angle = _sh_angle * fraction
	_sh_amplitude -= _sh_amplitude * (frametime / (_sh_duration * _sh_frequency))
	if cam:
		# GoldSrc x вперёд, y влево, z вверх: вбок — y, вверх — z (вперёд в Godot у камеры не сдвигаем)
		_sh_cam_offset = Vector2(-_sh_applied.y, _sh_applied.z) * UNIT
		_sh_cam_roll = deg_to_rad(_sh_applied_angle)
		cam.h_offset += _sh_cam_offset.x
		cam.v_offset += _sh_cam_offset.y
		cam.rotation.z += _sh_cam_roll
		_sh_cam_roll_left = cam.rotation.z
