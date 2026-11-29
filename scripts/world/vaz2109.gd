@tool
## ВАЗ-2109 «девятка» (задача YUR-52). Модель — assets/models/props/vaz2109.gltf (tools/blender/build_vaz2109.py).
## Цвет кузова выбирается в инспекторе полем paint: светло-серый, чёрный, красный, зелёный.
## Все четыре цвета — атласы на одной развёртке (assets/textures/vaz2109_body_<цвет>.png),
## поэтому скрипт просто подменяет текстуру в материале кузова. Материал освещаемый — лампы и фонари на него действуют.
extends Node3D

enum Paint { LIGHT_GRAY, BLACK, RED, GREEN }

const TEXTURES := {
	Paint.LIGHT_GRAY: preload("res://assets/textures/vaz2109_body_lightgray.png"),
	Paint.BLACK: preload("res://assets/textures/vaz2109_body_black.png"),
	Paint.RED: preload("res://assets/textures/vaz2109_body_red.png"),
	Paint.GREEN: preload("res://assets/textures/vaz2109_body_green.png"),
}

@export var paint := Paint.LIGHT_GRAY:   ## цвет кузова
	set(v):
		paint = v
		_apply()


func _ready() -> void:
	_apply()


func _apply() -> void:
	if not is_inside_tree():
		return
	var body := find_child("Vaz2109_Body", true, false) as MeshInstance3D
	if body == null or body.mesh == null:
		return
	var base := body.mesh.surface_get_material(0) as StandardMaterial3D
	if base == null:
		return
	var mat := base.duplicate() as StandardMaterial3D
	mat.albedo_texture = TEXTURES[paint]
	body.set_surface_override_material(0, mat)
