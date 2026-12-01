class_name CofStaticDecal
extends Marker3D
## Постоянная декаль, поставленная заранее (env_static_decal в CoF): кровь, грязь на стене.
## Поставить точку у стены (ближе 25 см). При запуске декаль ложится на ближайшую стену.
## Нужен узел CofDecals в сцене. Декаль не пропадает и не заменяется новыми.

## Группа декали из graphics/cof/decals/decals.json (как в decalinfo.txt CoF): shot, redblood,
## bloodofdead1..7, bloodstains, bloodbigsplat1/2, hands, bloodhands, leaves1..3, klotter1..9,
## klister1/2, suicide1, trail1..3, glassbreak1..3.
@export var group := "redblood"
## Куда искать стену: 0 — во все 6 сторон по очереди, 1–6 — −X, +X, −Z, +Z, −Y (пол), +Y (потолок).
## (В CoF «skin»: 1–6 — −X, +X, −Y, +Y, −Z, +Z осей GoldSrc.)
@export_range(0, 6) var direction := 0

const DIRS := [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK, Vector3.DOWN, Vector3.UP]
const REACH := 10.0 * 0.0254


func _ready() -> void:
	_paste.call_deferred()


func _paste() -> void:
	var dec := CofDecals.find(self)
	if dec == null:
		push_warning("CofStaticDecal: в сцене нет CofDecals")
		return
	# в CoF проверка на 10 юнитов
	if direction > 0:
		dec.paste_ray(global_position, global_position + DIRS[direction - 1] * REACH, group, true)
		return
	for d: Vector3 in DIRS:
		if dec.paste_ray(global_position, global_position + d * REACH, group, true):
			return
