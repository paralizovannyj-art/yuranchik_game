extends Node
## Поправки света для режима «Слабый ПК» (OpenGL / Compatibility), чтобы картинка была как в обычном.
## В OpenGL нет мягких теней по размеру лампы, SSAO, отражённого света и дымки, а свет с тенью
## выходит ярче. Поэтому здесь: яркость отдельных ламп умножается, у некоторых ламп выключаются
## тени, некоторые предметы перестают отбрасывать тень, у некоторых светящихся предметов меняется
## сила свечения (полупрозрачное светящееся стекло в OpenGL выходит ярче). В обычном режиме скрипт
## ничего не делает.
##
## Узел должен быть ПЕРВЫМ ребёнком корня сцены: поправки делаются в _enter_tree, до _ready
## выключателей (они запоминают яркость ламп) и ShadowCasters. Пути — от корня сцены.
## Подбирались ночными снимками обоих режимов рядом (средняя яркость кадра почти одинаковая).

## Лампа → во сколько раз изменить яркость в OpenGL.
@export var energy: Dictionary[NodePath, float] = {}
## Лампы без тени в OpenGL (резкие тени без размытия выглядят хуже, чем без тени).
@export var no_shadow: Array[NodePath] = []
## Предметы, которые в OpenGL не отбрасывают тень (абажуры, которые в обычном режиме свет обтекает).
@export var no_cast: Array[NodePath] = []
## Светящийся предмет → во сколько раз изменить свечение (emission) его материалов в OpenGL.
@export var glow: Dictionary[NodePath, float] = {}


func _enter_tree() -> void:
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		return
	var root := get_parent()
	for p: NodePath in energy:
		var l := root.get_node_or_null(p) as Light3D
		if l:
			l.light_energy *= energy[p]
	for p: NodePath in no_shadow:
		var l := root.get_node_or_null(p) as Light3D
		if l:
			l.shadow_enabled = false
	for p: NodePath in no_cast:
		var g := root.get_node_or_null(p) as GeometryInstance3D
		if g:
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for p: NodePath in glow:
		var mi := root.get_node_or_null(p) as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var m := mi.get_active_material(i) as StandardMaterial3D
			if m and m.emission_enabled:
				var d: StandardMaterial3D = m.duplicate()
				d.emission_energy_multiplier *= glow[p]
				mi.set_surface_override_material(i, d)
