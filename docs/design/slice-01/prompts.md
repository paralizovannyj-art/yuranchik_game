# Кусок 1 · промпты для нейронки

> Промпты на английском: так нейронки понимают точнее. Перед каждым промптом по-русски написано, что он даёт.
> Слова в `[квадратных скобках]` поменяй, когда ответишь на вопросы в [README.md](README.md). Дом уже известен: 10-этажный, с лифтом, Юрчик на 9-м этаже. Цвет низа стен пока предположение (зелёный).
> Нейронки знают «хрущёвку» как 5-этажный дом без лифта, поэтому в промптах написано «10-storey Soviet apartment building with a lift», без слова «khrushchyovka».
> Каждый промпт сгенерируй 3–4 раза и оставь 1–2 лучших картинки в [`references/`](references/).

Какие бывают промпты:
- **A — «фото»**: реальный подъезд. Даёт настроение, свет и материалы, а позже по нему делаются текстуры.
- **B — «кадр игры»**: как это место должно выглядеть в нашей игре в PS2-стиле. Это цель для готовой сцены.
- **C — «предмет»**: одна вещь спереди при ровном свете. По такой картинке делается модель.

Сначала делай **A и B**: по ним мы решаем, каким будет подъезд. **C** делаем позже, по одному на предмет из [assets.md](assets.md).

---

## A · фото

**A1. Площадка у квартиры ночью.** Главная картинка: то, что Юрчик видит, когда выходит из квартиры.
```
Amateur photo, 2005, inside the stairwell of a 10-storey Soviet apartment building with a lift, at night, Odesa, Ukraine. Landing on the 9th floor with three worn apartment doors (brown leatherette padded door, grey steel door, old painted wooden door), door numbers, doormats. Walls painted [dark green] oil paint on the lower half, peeling whitewash on the upper half, a single bare incandescent bulb on the ceiling giving weak warm yellow light, deep shadows, dirty tiled floor, scribbles on the walls. Cold winter night, quiet, nobody around. Shot on a cheap digital camera with flash off, noisy, slightly blurry.
```

**A2. Лестница вниз.** Длинный тёмный пролёт, свет только с площадки.
```
Amateur photo, 2005, looking down the staircase of a 10-storey Soviet apartment building with a lift at night, Odesa. Concrete stairs with worn edges, metal railing with a brown wooden handrail, walls [dark green] below and dirty white above, the lower landing is almost completely dark, only a faint warm bulb light from above. Cigarette butts on the steps, a dusty window between floors showing a black winter night. Eerie, empty, cheap digital camera, high ISO noise.
```

**A3. Окно между этажами.** Подоконник, батарея, банка-пепельница; за окном — двор в снегу.
```
Amateur photo, 2005, a window between floors in a Soviet apartment building stairwell at night, Odesa, winter. Old wooden window frame with cracked paint, a glass jar used as an ashtray on the windowsill, a cast-iron radiator below, outside the window a snowy courtyard lit by one orange street lamp, other panel buildings with a few lit windows far away. Cold, lonely mood, cheap digital camera.
```

**A4. Первый этаж и выход.** Почтовые ящики и дверь на улицу.
```
Amateur photo, 2005, ground floor entrance hall of a 10-storey Soviet apartment building with a lift at night, Odesa. Rows of dented metal mailboxes, [a heavy steel entrance door with an intercom panel], an electrical cabinet, ads glued on the wall, a broken lift door. Dim bulb, wet dirty floor from snow brought in on boots. Winter night, cheap digital camera, noisy.
```

**A5. Крупно: стена и дверь.** Для текстур: краска, побелка, дерматин.
```
Close-up photo of a wall in a Soviet apartment stairwell: [dark green] oil paint on the lower half with chips and scratches, a painted dividing stripe, cracked whitewash above, handwritten scribbles, next to a brown leatherette padded apartment door with decorative nails. Flat even light, straight-on view, high detail texture reference.
```

## B · кадр игры

**B1. Площадка у квартиры как в игре.**
```
Screenshot of a PlayStation 2 survival horror game, 2004, like Silent Hill 3 and Obscure, first-person view. A dark Soviet apartment stairwell landing at night, three worn apartment doors, walls [dark green] below and whitewashed above, one weak yellow bulb, dense darkness at the edges, cold grey-green colour tone. Low-poly models, low-resolution hand-painted textures with baked soft shadows, no reflections, slight blur like a CRT TV, 4:3 image.
```

**B2. Лестница вниз как в игре.**
```
Screenshot of a PlayStation 2 survival horror game, 2004, like Silent Hill 3 and Cry of Fear, first-person view. Looking down a dark staircase in a Soviet apartment building, metal railing with wooden handrail, the landing below is pitch black, faint warm light from the bulb above, a frosted window with snowy night outside. Low-poly, low-resolution painted textures, baked lighting, grainy, cold and lonely.
```

**B3. Выход на улицу как в игре.**
```
Screenshot of a PlayStation 2 survival horror game, 2004, first-person view. Ground floor of a Soviet apartment building at night, metal mailboxes, an open [steel entrance door] showing a snowy courtyard with an orange street lamp in fog outside. Low-poly, low-resolution textures, baked shadows, fog, cold grey-green tone, slight CRT blur.
```

## C · предмет

Шаблон: подставь предмет из [assets.md](assets.md) вместо `[ПРЕДМЕТ]`.
```
Reference photo of [ПРЕДМЕТ] from a Soviet apartment building, Ukraine, 2000s, worn and dirty. Straight front view, centered, plain neutral grey background, flat even lighting, no shadows, full object visible, high detail.
```

Примеры:
- `[ПРЕДМЕТ]` = `a brown leatherette padded apartment door with number 47 and a peephole`
- `[ПРЕДМЕТ]` = `a row of dented grey metal mailboxes with numbers`
- `[ПРЕДМЕТ]` = `a bare incandescent light bulb in a cheap ceiling socket with wires`

Для дверей и почтовых ящиков сделай ещё и вид **сбоку** (замени `Straight front view` на `Side view`), чтобы было видно толщину.
