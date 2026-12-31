"""Local message catalogs for the deterministic game brief.

Only human-facing brief text is localized. JSON keys, option values and user text
stay unchanged. The catalog never contacts a model or a translation service.
"""

from __future__ import annotations

from pixelforge.brief_i18n_asia import ASIA_CATALOG_SOURCES
from pixelforge.brief_i18n_assets import ASSET_CATALOG_SOURCES
from pixelforge.brief_i18n_camera import CAMERA_CATALOG_SOURCES
from pixelforge.brief_i18n_extra import ADDITIONAL_CATALOG_SOURCES
from pixelforge.brief_i18n_undecided import UNDECIDED_CATALOG_SOURCES


def _catalog(source: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for row in source.strip().splitlines():
        key, separator, value = row.partition("|")
        if not separator or key in result:
            raise ValueError("Invalid brief translation catalog.")
        result[key] = value
    return result


_CATALOGS = {
    "en": _catalog("""
step.new-game.core-loop|Pick one repeated player action, its goal, and immediate feedback.
step.new-game.scene-flow|Define how the player starts, wins or loses, and restarts the playable slice.
step.new-game.pixel-art|Propose a sprite or tile scale, a small palette, and original or local assets.
step.feature.mechanic|Define the input, game-state change, player feedback, and edge cases.
step.feature.compatibility|Name the existing scene, core loop, and controls the feature must preserve.
step.feature.pixel-art|Keep the existing sprite scale and palette. List any new local assets needed.
step.fix.player-observation|State what the player does, what happens, and what should happen.
step.fix.smallest-change|Identify the single in-game rule, scene or feedback channel to correct.
step.fix.pixel-art|Preserve existing assets and visual scale unless the reported defect needs a fix.
check.new-game.first|Complete one start-to-outcome loop and see the intended score or game feedback.
check.new-game.second|Restart from the outcome and verify that the new run starts with its initial state.
check.feature.first|Trigger the feature and observe its planned state change and feedback.
check.feature.second|Repeat the relevant existing play sequence and verify that it still works.
check.fix.first|Repeat the original in-game scenario and observe the expected game state.
check.fix.second|Check a neighboring normal action to confirm that its behavior still works.
control.keyboard.check|Play the relevant sequence using the keyboard and check that input releases cleanly.
control.touch.check|Play the relevant sequence on a short touch viewport; controls must remain reachable.
control.both.check|Play the same sequence with keyboard and touch; each control mode must reach the outcome.
layout.portrait.label|Portrait
layout.portrait.decide|Keep the play area, HUD, and primary controls visible in a narrow portrait viewport.
layout.portrait.check|Complete the relevant play sequence in portrait without clipped game or control elements.
layout.landscape.label|Landscape
layout.landscape.decide|Fit the play area and HUD into a short landscape viewport, leaving room for controls.
layout.landscape.check|Complete the relevant play sequence in landscape without clipped game or control elements.
layout.auto.label|Auto (portrait and landscape)
layout.auto.decide|Plan both orientations and keep the current game state if the viewport rotates.
layout.auto.check|Switch between portrait and landscape mid-play; game state and usable controls must persist.
genre.platformer.label|Platformer
genre.platformer.decide|Propose traversal and landing rules for the requested slice, if relevant; do not add jumping unless it belongs to the request.
genre.platformer.check|Check traversal and landing where those mechanics are in scope; preserve unrelated controls.
genre.top-down.label|Top-down
genre.top-down.decide|Propose movement axes, map boundaries, and interaction feedback for the requested slice, if relevant.
genre.top-down.check|For movement or interaction in scope, try an allowed route and check the declared boundaries.
genre.puzzle.label|Puzzle
genre.puzzle.decide|Propose valid actions, state changes, and solve feedback for the requested rules, if relevant.
genre.puzzle.check|If puzzle rules are in scope, try a valid action and check state and feedback; test reset only when specified.
default.kind|Feature-sized change; choose new-game for a full starter or fix for a bug.
default.controls|Keyboard and touch; set --controls if only one input mode is in scope.
note|Offline draft to edit before asking the agent. No model or project files were used.
tile.new|Use a {grid} px tile grid; choose sprite sizes independently.
tile.existing|Use a {grid} px grid for affected tile assets; confirm the existing grid before changing it, and preserve unrelated sprite dimensions.
tile.check|Check affected tile assets against the {grid} px grid: tile edges align without gaps at the intended display scale.
canvas.decide|Propose a {width} x {height} logical-pixel canvas, not a device resolution. Plan crisp pixel-art scaling with nearest-neighbor sampling where appropriate.
canvas.existing|Confirm the existing canvas before changing it.
canvas.aspect|Review the aspect mismatch with the selected {layout} layout; decide how to fit it before implementation rather than silently changing either preference.
canvas.tile_remainder|Review tile-grid framing: {horizontal} px horizontal and {vertical} px vertical remainder on the chosen {tile_size} px grid.
canvas.small_tile|The canvas is smaller than one tile on at least one axis.
canvas.partial_question|Are partial edge tiles intentional, or is full-tile framing required?
canvas.check|At the proposed {width} x {height} logical pixels, check readable HUD and crisp, aligned pixel-art scaling while preserving the intended aspect ratio.
palette.decide|Propose a palette budget of up to {size} opaque colors for the requested pixel-art assets, treating transparency separately.
palette.existing|Confirm the existing palette first and preserve unrelated artwork.
palette.check|Review the relevant source artwork for at most {size} distinct opaque colors and readable contrast; exclude transparency and display-scaling artifacts from the count.
md.title|PixelForge game-development brief
md.work_type|Work type
md.controls|Controls
md.genre|Genre
md.layout|Layout
md.tile_size|Tile size
md.logical_canvas|Logical canvas
md.palette_budget|Palette budget
md.palette_value|Up to {size} opaque colors
md.request|Request
md.design|Design decisions
md.acceptance|Acceptance checklist
md.defaults|Defaults to review
label.kind.new-game|New game
label.kind.feature|Feature
label.kind.fix|Fix
label.controls.keyboard|Keyboard
label.controls.touch|Touch
label.controls.both|Both
section.core-loop|Core loop
section.scene-flow|Scene flow
section.pixel-art|Pixel art
section.mechanic|Mechanic
section.compatibility|Compatibility
section.player-observation|Player observation
section.smallest-change|Smallest change
section.viewport|Viewport
section.tile-grid|Tile grid
section.genre|Genre
section.logical-canvas|Logical canvas
section.palette-budget|Palette budget
md.profile|Design profile
profile.sprite-animation.label|Sprite animation
section.sprite-animation|Sprite animation
profile.sprite-animation.decide|For the requested animated sprites, specify frame width and height in logical pixels (independent of tile and display size), sprite sheet or atlas layout, and ordered frame identifiers. Decide animation FPS or per-frame duration, loop versus one-shot playback, and relevant state transitions; use elapsed game time, not rendered-frame count. Leave undecided values open.
profile.sprite-animation.existing|Confirm existing frame geometry, animation keys and timing first; preserve unrelated artwork and animation states.
profile.sprite-animation.frames_check|Check the affected frames at the intended viewport size: logical frame geometry and alignment, correct frame order, and no unintended clipping or visual jitter. Keep the intended sprite anchor and collision bounds stable across poses.
profile.sprite-animation.timing_check|Check playback at the chosen animation FPS or per-frame durations across different render rates; verify each relevant loop, one-shot completion and transition without resetting unrelated game state. Verify that held input does not restart playback each update and interrupted one-shots do not trigger completion effects.
profile.tilemap.label|Tilemap
section.tilemap|Tilemap
profile.tilemap.decide|For the requested tilemap, specify logical tile width and height, grid origin, map bounds in tiles where applicable, relevant tileset and tile IDs, and layer roles and draw order. Identify walkable and blocked cells or legal tile interactions without adding unrelated mechanics. If an import is in scope, decide how source tiles and layers align to the runtime grid. Leave undecided values open.
profile.tilemap.existing|Confirm the existing map format, tileset IDs, grid origin, layer order and collision rules before making changes; preserve unrelated layers and map data.
profile.tilemap.grid_check|At the intended viewport, check adjacent tile edges and layer alignment, correct tileset IDs, and absence of unintended gaps or offsets. When importing, verify import alignment with the source grid and layer roles.
profile.tilemap.collision_check|For movement or tile interactions in scope, test permitted and blocked cells and the applicable map boundary; ensure decorative layers do not introduce unintended collisions.
profile.scene-flow.label|Scene flow and lifecycle
section.scene-lifecycle|Scene lifecycle
profile.scene-flow.decide|Name the requested scene roles and keys (menu, play, pause or result only if in scope). Specify entry and exit triggers, transitions, and state ownership by scenes or shared session; decide how input handlers are attached and released. Determine which round state resets and which session state persists through transitions or restart. Plan pause and resume only if supported, including time and held-input behavior. Leave undecided scenes and state values open.
profile.scene-flow.existing|Confirm existing scene keys, lifecycle hooks, transitions and state ownership before any change; preserve unrelated scenes, assets and controls.
profile.scene-flow.transition_check|Exercise each approved entry and exit trigger and transition; check that the intended scene receives input and there are no unintended overlapping scenes or duplicate input handlers.
profile.scene-flow.state_check|For relevant transitions, restart and resume, verify which round state resets and which session state persists; check for stale input or unintended loss or duplication of unrelated state.
profile.input-accessibility.label|Input and accessibility
section.input-accessibility|Input and accessibility
profile.input-accessibility.decide|For the selected input modes, plan action bindings (keyboard or touch as selected; gamepad only if explicitly requested), resolve binding conflicts, and distinguish one-shot presses, held actions and relevant simultaneous actions. Define release, cancellation, focus loss and resume behavior where applicable. For controls in scope, choose touch target sizes and spacing if touch is in scope, readable labels or recognizable icons at the intended scale, visible focus where relevant and meaningful feedback not color alone. Leave undecided values open.
profile.input-accessibility.existing|Confirm existing bindings, input state handling, control layout and feedback first; preserve unrelated controls and visual layout.
profile.input-accessibility.binding_check|Exercise each approved binding, relevant simultaneous actions and mode switching if supported; check press, hold, release, cancellation, focus loss and resume where relevant, without duplicate actions or stuck input.
profile.input-accessibility.usability_check|At the smallest intended viewport and chosen display scale, check the relevant controls have recognizable labels or icons, readable non-color feedback, visible focus where applicable, reachable and separated touch targets where in scope, and no clipped action. Keep device and assistive-technology checks unconfirmed until tested.
"""),
    "tg": _catalog("""
step.new-game.core-loop|Як амали такрории бозингар, ҳадафи он ва бозхӯрди фавриро муайян кунед.
step.new-game.scene-flow|Муайян кунед, ки бозингар чӣ гуна ин қисми бозиро оғоз мекунад, мебарад ё мебозад ва аз нав оғоз мекунад.
step.new-game.pixel-art|Андозаи спрайт ё тайл, палитраи хурд ва дороиҳои аслӣ ё маҳаллиро пешниҳод кунед.
step.feature.mechanic|Идоракунӣ, тағйири ҳолати бозӣ, бозхӯрд ба бозингар ва ҳолатҳои ғайримаъмулиро муайян кунед.
step.feature.compatibility|Саҳна, даври асосии бозӣ ва идоракунии мавҷударо, ки бояд нигоҳ дошта шаванд, номбар кунед.
step.feature.pixel-art|Андозаи спрайтҳо ва палитраи мавҷударо нигоҳ доред. Дороиҳои нави маҳаллиро, ки заруранд, номбар кунед.
step.fix.player-observation|Бинависед, ки бозингар чӣ мекунад, чӣ ҳодиса рӯй медиҳад ва натиҷаи дуруст чӣ бояд бошад.
step.fix.smallest-change|Як қоида, саҳна ё воситаи бозхӯрди бозиро барои ислоҳ муайян кунед.
step.fix.pixel-art|Дороиҳо ва андозаи визуалии мавҷударо нигоҳ доред, магар барои ислоҳи камбудии зикршуда зарур бошад.
check.new-game.first|Як даври бозиро аз оғоз то натиҷа ба анҷом расонед ва хол ё бозхӯрди пешбинишударо бинед.
check.new-game.second|Пас аз натиҷа бозиро аз нав оғоз кунед ва санҷед, ки ҳолати аввала барқарор мешавад.
check.feature.first|Имкониятро фаъол кунед ва тағйири пешбинишудаи ҳолат ва бозхӯрдро мушоҳида кунед.
check.feature.second|Пайдарпайии дахлдори бозии мавҷударо такрор кунед ва дуруст кор карданашро санҷед.
check.fix.first|Ҳолати аслии бозиро такрор кунед ва натиҷаи пешбинишударо мушоҳида кунед.
check.fix.second|Амали муқаррарии ба он наздикро санҷед, то боварӣ ҳосил кунед, ки он ҳанӯз дуруст кор мекунад.
control.keyboard.check|Амали дахлдорро бо клавиатура иҷро кунед ва санҷед, ки ҳангоми раҳо кардани тугма идоракунӣ қатъ мешавад.
control.touch.check|Амали дахлдорро дар экрани кӯтоҳи сенсорӣ иҷро кунед; тугмаҳо бояд дастрас бошанд.
control.both.check|Ҳамон амалро бо клавиатура ва ламс иҷро кунед; ҳар ду тарз бояд ба натиҷа расанд.
layout.portrait.label|Амудӣ
layout.portrait.decide|Майдони бозӣ, HUD ва тугмаҳои асосиро дар экрани амудии борик намоён нигоҳ доред.
layout.portrait.check|Амали дахлдорро дар самти амудӣ иҷро кунед, то ягон қисми бозӣ ё идоракунӣ бурида нашавад.
layout.landscape.label|Уфуқӣ
layout.landscape.decide|Майдони бозӣ ва HUD-ро дар экрани уфуқии кӯтоҳ ҷойгир кунед ва барои идоракунӣ ҷой гузоред.
layout.landscape.check|Амали дахлдорро дар самти уфуқӣ иҷро кунед, то ягон қисми бозӣ ё идоракунӣ бурида нашавад.
layout.auto.label|Худкор (амудӣ ва уфуқӣ)
layout.auto.decide|Ҳар ду самтро ба нақша гиред ва ҳангоми гардиши экран ҳолати ҷории бозиро нигоҳ доред.
layout.auto.check|Дар вақти бозӣ самти экранро иваз кунед; ҳолати бозӣ ва идоракунии дастрас бояд нигоҳ дошта шаванд.
genre.platformer.label|Платформер
genre.platformer.decide|Агар дахл дошта бошад, қоидаҳои ҳаракат ва фуруд омаданро барои қисми дархостшуда пешниҳод кунед; ҷаҳишро бе зарурат илова накунед.
genre.platformer.check|Агар ҳаракат ва фуруд омадан ба доираи дархост дохил бошанд, онҳоро санҷед; идоракунии ба вазифа дахлнадоштаро тағйир надиҳед.
genre.top-down.label|Намоиш аз боло
genre.top-down.decide|Агар дахл дошта бошад, самтҳои ҳаракат, ҳудуди харита ва бозхӯрди ҳамкориро барои қисми дархостшуда пешниҳод кунед.
genre.top-down.check|Агар ҳаракат ё ҳамкорӣ ба доираи вазифа дохил бошад, аз роҳи иҷозатдодашуда гузаред ва ҳудуди муайяншударо санҷед.
genre.puzzle.label|Муаммо
genre.puzzle.decide|Агар дахл дошта бошад, амалҳои иҷозатдодашуда, тағйири ҳолат ва бозхӯрди ҳалли муамморо барои қоидаҳои дархостшуда пешниҳод кунед.
genre.puzzle.check|Агар қоидаҳои муаммо ба доираи вазифа дохил бошанд, амали дурустро санҷед ва ҳолат ва бозхӯрдро бинед; аз нав оғоз карданро танҳо агар зикр шуда бошад, санҷед.
default.kind|Тағйир дар сатҳи як имконият; барои лоиҳаи нави ибтидоӣ new-game ё барои хато fix-ро интихоб кунед.
default.controls|Клавиатура ва ламс; агар танҳо як тарзи идоракунӣ лозим бошад, --controls-ро муайян кунед.
note|Тарҳи офлайн барои таҳрир пеш аз муроҷиат ба агент. Модел ё файлҳои лоиҳа истифода нашуданд.
tile.new|Шабакаи тайлҳои {grid} px-ро истифода баред; андозаи спрайтҳоро мустақилона интихоб кунед.
tile.existing|Барои тайлҳои дахлдор шабакаи {grid} px-ро истифода баред; пеш аз тағйир шабакаи мавҷударо тасдиқ кунед ва андозаи спрайтҳои дигарро нигоҳ доред.
tile.check|Тайлҳои дахлдорро аз рӯи шабакаи {grid} px санҷед: канорҳояшон дар миқёси интихобшуда бе холигӣ пайваст шаванд.
canvas.decide|Майдони мантиқии {width} x {height} пикселро пешниҳод кунед, на андозаи экрани дастгоҳро. Дар ҷойҳои мувофиқ миқёсгирии равшани графикаи пикселиро бо усули наздиктарин ҳамсоя ба нақша гиред.
canvas.existing|Пеш аз тағйир додан майдони мантиқии мавҷударо тасдиқ кунед.
canvas.aspect|Номувофиқии таносубро бо самти интихобшуда ({layout}) баррасӣ кунед; пеш аз иҷро тарзи ҷойгиркуниро интихоб кунед, на он ки яке аз интихобҳоро хомӯшона иваз кунед.
canvas.tile_remainder|Ҷойгиркунии тайлҳоро баррасӣ кунед: дар шабакаи {tile_size} px бақияи уфуқӣ {horizontal} px ва амудӣ {vertical} px аст.
canvas.small_tile|Майдони мантиқӣ ҳадди ақал дар як самт аз як тайл хурдтар аст.
canvas.partial_question|Оё тайлҳои нопурраи канорӣ қасдан пешбинӣ шудаанд ё танҳо тайлҳои пурра лозиманд?
canvas.check|Дар {width} x {height} пиксели мантиқии пешниҳодшуда, хондашавии HUD ва миқёсгирии равшану ҳамоҳанги графикаи пикселиро бо нигоҳ доштани таносуби интихобшуда санҷед.
palette.decide|Барои дороиҳои графикаи пикселии дархостшуда то {size} ранги ношаффофро пешниҳод кунед; шаффофият алоҳида ҳисоб карда шавад.
palette.existing|Аввал палитраи мавҷударо тасдиқ кунед ва графикаи ба вазифа дахлнадоштаро нигоҳ доред.
palette.check|Дар тасвирҳои аслии дахлдор на бештар аз {size} ранги ношаффоф ва контрасти хондашавандаро санҷед; шаффофият ва осори миқёсгирии намоишро ҳисоб накунед.
md.title|Тарҳи бозисозӣ — PixelForge
md.work_type|Навъи кор
md.controls|Идоракунӣ
md.genre|Жанр
md.layout|Самти экран
md.tile_size|Андозаи тайл
md.logical_canvas|Майдони мантиқӣ
md.palette_budget|Ҳадди палитра
md.palette_value|То {size} ранги ношаффоф
md.request|Дархост
md.design|Қарорҳои тарҳрезӣ
md.acceptance|Рӯйхати санҷишҳои қабул
md.defaults|Пешфарзҳо барои баррасӣ
label.kind.new-game|Бозии нав
label.kind.feature|Имконияти нав
label.kind.fix|Ислоҳ
label.controls.keyboard|Клавиатура
label.controls.touch|Ламс
label.controls.both|Ҳар ду
section.core-loop|Даври асосии бозӣ
section.scene-flow|Пайдарпайии саҳнаҳо
section.pixel-art|Графикаи пикселӣ
section.mechanic|Механика
section.compatibility|Мувофиқат
section.player-observation|Мушоҳидаи бозингар
section.smallest-change|Тағйири хурдтарин
section.viewport|Майдони намоиш
section.tile-grid|Шабакаи тайлҳо
section.genre|Жанр
section.logical-canvas|Майдони мантиқӣ
section.palette-budget|Ҳадди палитра
md.profile|Самти тарҳрезӣ
profile.sprite-animation.label|Аниматсияи спрайтҳо
section.sprite-animation|Аниматсияи спрайтҳо
profile.sprite-animation.decide|Барои спрайтҳои аниматсияшавандаи дархостшуда паҳно ва баландии ҳар кадрро бо пикселҳои мантиқӣ (ҷудо аз андозаи тайл ва экран), тарҳи варақи спрайтҳо ё атлас ва тартиби шиносаҳои кадрҳоро муайян кунед. FPS-и аниматсия ё давомнокии ҳар кадр, такроршавӣ ё иҷрои яккарата ва гузаришҳои дахлдори ҳолатҳоро интихоб кунед; вақти гузаштаи бозиро истифода баред, на шумораи кадрҳои намоишдодашударо. Қиматҳои ҳанӯз муайяннашударо худсарона таъин накунед.
profile.sprite-animation.existing|Аввал шаклу андозаи кадрҳо, калидҳои аниматсия ва вақти амалкунандаро тасдиқ кунед; графика ва ҳолатҳои аниматсияи ба ин кор иртиботнадоштаро нигоҳ доред.
profile.sprite-animation.frames_check|Кадрҳои дахлдорро дар андозаи пешбинишудаи намоиш санҷед: шаклу андозаи мантиқӣ ва ҳамсафии кадрҳо, тартиби дурусти онҳо ва набудани буриш ё ларзиши номатлуб. Нуқтаи такяи спрайт ва ҳудуди бархӯрдро дар ҳолатҳои гуногун устувор нигоҳ доред.
profile.sprite-animation.timing_check|Иҷроро бо FPS-и интихобшудаи аниматсия ё давомнокии ҳар кадр дар суръатҳои гуногуни намоиш санҷед; ҳар такрор, анҷоми яккарата ва гузариши дахлдорро бе аз нав танзим кардани ҳолати дигари бозӣ тасдиқ кунед. Санҷед, ки нигоҳ доштани тугма аниматсияро дар ҳар навсозӣ аз нав оғоз намекунад ва аниматсияи яккаратаи қатъшуда таъсири анҷомро ба вуҷуд намеорад.
profile.tilemap.label|Харитаи тайлӣ
section.tilemap|Харитаи тайлӣ
profile.tilemap.decide|Барои харитаи тайлии дархостшуда паҳно ва баландии мантиқии тайл, нуқтаи ибтидои шабака, ҳудуди харита бо тайлҳо дар ҷойҳои мувофиқ, маҷмӯаи тайлҳо ва шиносаҳои онҳо, инчунин вазифа ва тартиби намоиши қабатҳоро муайян кунед. Ҳуҷайраҳои роҳгузар ва басташуда ё амалҳои иҷозатдодашуда бо тайлҳоро муайян кунед, бе иловаи механикаи бегона. Агар воридкунии харита дар доираи дархост бошад, муайян кунед, ки тайлҳо ва қабатҳои манбаъ бо шабакаи бозӣ чӣ гуна ҳамоҳанг мешаванд. Қиматҳои ҳанӯз муайяннашударо худсарона таъин накунед.
profile.tilemap.existing|Пеш аз тағйирот формати харитаи мавҷуда, шиносаҳои тайлҳо, нуқтаи ибтидои шабака, тартиби қабатҳо ва қоидаҳои бархӯрдро тасдиқ кунед; қабатҳо ва маълумоти харитаи ба ин кор иртиботнадоштаро нигоҳ доред.
profile.tilemap.grid_check|Дар андозаи пешбинишудаи намоиш канорҳои тайлҳои ҳамсоя ва ҳамсафии қабатҳо, дурустии шиносаҳои тайлҳо ва набудани фосила ё ҷойивазшавии номатлубро санҷед. Ҳангоми воридкунӣ ҳамоҳангиро бо шабака ва вазифаи қабатҳои манбаъ тасдиқ кунед.
profile.tilemap.collision_check|Барои ҳаракат ё амал бо тайлҳо дар доираи дархост ҳуҷайраҳои иҷозатдодашуда ва басташуда ва ҳудуди дахлдори харитаро санҷед; боварӣ ҳосил кунед, ки қабатҳои ороишӣ бархӯрди номатлуб ба вуҷуд намеоранд.
profile.scene-flow.label|Гузариш ва давраи кори саҳнаҳо
section.scene-lifecycle|Давраи кори саҳнаҳо
profile.scene-flow.decide|Вазифа ва калидҳои саҳнаҳои дархостшударо номбар кунед (меню, бозӣ, таваққуф ё натиҷа танҳо агар дар доираи дархост бошанд). Сабаби воридшавӣ ва баромадан, гузаришҳо ва масъулияти нигоҳ доштани ҳолатро дар саҳна ё сессияи умумӣ муайян кунед; тарзи пайваст ва ҷудо кардани коркардкунандагони идоракуниро интихоб кунед. Муайян кунед, ки ҳангоми гузариш ё оғози дубора кадом ҳолати даври бозӣ аз нав танзим мешавад ва кадом ҳолати сессия нигоҳ дошта мешавад. Таваққуф ва идомаро танҳо агар пешбинӣ шуда бошанд ба нақша гиред, аз ҷумла рафтори вақт ва тугмаҳои нигоҳдошташуда. Саҳнаҳо ва қиматҳои ҳолати ҳанӯз муайяннашударо худсарона интихоб накунед.
profile.scene-flow.existing|Пеш аз тағйирот калидҳои саҳнаҳои мавҷуда, нуқтаҳои давраи кор, гузаришҳо ва масъулияти нигоҳдории ҳолатро тасдиқ кунед; саҳнаҳо, дороиҳо ва идоракунии ба ин кор иртиботнадоштаро нигоҳ доред.
profile.scene-flow.transition_check|Ҳар сабаби тасдиқшудаи воридшавӣ, баромадан ва гузаришро санҷед; боварӣ ҳосил кунед, ки саҳнаи пешбинишуда идоракуниро қабул мекунад ва саҳнаҳои болои ҳам ё коркардкунандагони такрории номатлуб вуҷуд надоранд.
profile.scene-flow.state_check|Дар гузаришҳо, оғози дубора ва идомаи дахлдор тасдиқ кунед, ки кадом ҳолати давр аз нав танзим ва кадом ҳолати сессия нигоҳ дошта мешавад; идоракунии дармонда, гумшавӣ ё такрори номатлуби дигар ҳолати бозиро санҷед.
profile.input-accessibility.label|Идоракунӣ ва дастрасӣ
section.input-accessibility|Идоракунӣ ва дастрасӣ
profile.input-accessibility.decide|Барои тарзҳои интихобшудаи идоракунӣ вобастагии амалҳоро ба тугмаҳо ба нақша гиред (клавиатура ё ламс мувофиқи интихоб; геймпад танҳо агар ошкоро дархост шуда бошад), ихтилофи тугмаҳоро ҳал кунед ва пахши якдафъаина, нигоҳ доштани тугма ва амалҳои ҳамзамони дахлдорро фарқ кунед. Дар ҳолатҳои мувофиқ рафтор ҳангоми раҳо кардан, бекоркунӣ, аз даст додани фокус ва идомаи бозиро муайян кунед. Барои идоракунии дахлдор андоза ва фосилаи майдонҳои ламс агар ламс ба доираи дархост дохил бошад, навиштаҷоти хонданӣ ё нишонаҳои шинохташаванда дар миқёси пешбинишуда, фокуси намоён дар ҷойҳои мувофиқ ва бозхӯрди фаҳмо на танҳо бо рангро интихоб кунед. Арзишҳои ҳанӯз муайяннашударо кушода гузоред.
profile.input-accessibility.existing|Аввал вобастагии тугмаҳо, коркарди ҳолати идоракунӣ, ҷойгиршавии тугмаҳо ва бозхӯрди мавҷударо тасдиқ кунед; идоракунӣ ва тарҳи визуалии ба вазифа дахлнадоштаро нигоҳ доред.
profile.input-accessibility.binding_check|Ҳар як тугмаи тасдиқшуда, амалҳои ҳамзамони дахлдор ва иваз кардани тарзи идоракунӣ, агар дастгирӣ шавад, санҷед; дар ҳолатҳои мувофиқ пахш, нигоҳ доштан, раҳо кардан, бекоркунӣ, аз даст додани фокус ва идомаи бозиро бе такрори нохоста ё дармондани идоракунӣ санҷед.
profile.input-accessibility.usability_check|Дар хурдтарин майдони намоиши пешбинишуда ва миқёси интихобшуда санҷед, ки идоракунии дахлдор навиштаҷот ё нишонаҳои шинохташаванда, бозхӯрди хонданӣ на танҳо бо ранг, фокуси намоён дар ҷойҳои мувофиқ ва майдонҳои ламси дастрасу ҷудо аз ҳам дар доираи дархост дошта бошад ва ягон амал бурида нашавад. Санҷишҳои дастгоҳ ва воситаҳои ёрирасони дастрасиро то иҷрояшон тасдиқшуда ҳисоб накунед.
"""),
    "ru": _catalog("""
step.new-game.core-loop|Выберите одно повторяющееся действие игрока, его цель и мгновенную обратную связь.
step.new-game.scene-flow|Определите, как игрок начинает этот фрагмент игры, побеждает или проигрывает и запускает его заново.
step.new-game.pixel-art|Предложите масштаб спрайтов или тайлов, небольшую палитру и оригинальные или локальные ресурсы.
step.feature.mechanic|Определите ввод, изменение игрового состояния, обратную связь и граничные случаи.
step.feature.compatibility|Укажите существующую сцену, основной игровой цикл и управление, которые нужно сохранить.
step.feature.pixel-art|Сохраните масштаб спрайтов и существующую палитру. Перечислите необходимые новые локальные ресурсы.
step.fix.player-observation|Опишите, что делает игрок, что происходит и какой результат ожидается.
step.fix.smallest-change|Определите конкретное игровое правило, сцену или элемент обратной связи, который нужно исправить.
step.fix.pixel-art|Сохраните существующие ресурсы и визуальный масштаб, если исправление ошибки не требует иного.
check.new-game.first|Пройдите один игровой цикл от начала до результата и проверьте ожидаемые очки или обратную связь.
check.new-game.second|Запустите игру заново после результата и убедитесь, что начальное состояние восстановлено.
check.feature.first|Воспользуйтесь новой возможностью и проверьте ожидаемое изменение состояния и обратную связь.
check.feature.second|Повторите соответствующую последовательность действий в существующей игре и убедитесь, что она работает.
check.fix.first|Повторите исходный игровой сценарий и проверьте ожидаемое состояние игры.
check.fix.second|Проверьте соседнее обычное действие, чтобы убедиться, что оно по-прежнему работает.
control.keyboard.check|Выполните нужную последовательность с клавиатуры и проверьте прекращение ввода при отпускании клавиши.
control.touch.check|Выполните нужную последовательность на невысоком сенсорном экране; элементы управления должны оставаться доступными.
control.both.check|Выполните одинаковую последовательность с клавиатуры и сенсорным управлением; оба способа должны привести к результату.
layout.portrait.label|Портретная
layout.portrait.decide|Сохраните видимость игрового поля, HUD и основных элементов управления в узкой портретной области.
layout.portrait.check|Выполните нужную игровую последовательность в портретной ориентации без обрезки поля и элементов управления.
layout.landscape.label|Альбомная
layout.landscape.decide|Разместите игровое поле и HUD в невысокой альбомной области, оставив место для управления.
layout.landscape.check|Выполните нужную игровую последовательность в альбомной ориентации без обрезки поля и элементов управления.
layout.auto.label|Авто (портретная и альбомная)
layout.auto.decide|Предусмотрите обе ориентации и сохранение текущего игрового состояния при повороте экрана.
layout.auto.check|Смените ориентацию во время игры; состояние игры и доступность управления должны сохраниться.
genre.platformer.label|Платформер
genre.platformer.decide|При необходимости предложите правила перемещения и приземления для запрошенного фрагмента; не добавляйте прыжки, если они не входят в запрос.
genre.platformer.check|Проверьте перемещение и приземление, если они входят в задачу; сохраните остальные элементы управления.
genre.top-down.label|Вид сверху
genre.top-down.decide|При необходимости предложите направления движения, границы карты и обратную связь при взаимодействии для запрошенного фрагмента.
genre.top-down.check|Если задача включает движение или взаимодействие, пройдите разрешённый маршрут и проверьте заданные границы.
genre.puzzle.label|Головоломка
genre.puzzle.decide|При необходимости предложите допустимые действия, изменения состояния и обратную связь о решении в рамках запрошенных правил.
genre.puzzle.check|Если правила головоломки входят в задачу, выполните допустимое действие и проверьте состояние и обратную связь; проверяйте сброс только при необходимости.
default.kind|Изменение в рамках одной возможности; выберите new-game для нового стартового проекта или fix для исправления ошибки.
default.controls|Клавиатура и сенсорное управление; укажите --controls, если требуется только один способ ввода.
note|Черновик для редактирования офлайн перед обращением к агенту. Модель и файлы проекта не использовались.
tile.new|Используйте сетку тайлов {grid} px; размеры спрайтов выбирайте отдельно.
tile.existing|Используйте сетку {grid} px для затронутых тайлов; сначала подтвердите существующую сетку и сохраните размеры остальных спрайтов.
tile.check|Проверьте затронутые тайлы по сетке {grid} px: края должны стыковаться без зазоров в выбранном масштабе отображения.
canvas.decide|Предложите логический холст {width} x {height} пикселей, а не разрешение устройства. Предусмотрите чёткое масштабирование пиксельной графики методом ближайшего соседа, где это уместно.
canvas.existing|Подтвердите существующий холст, прежде чем его менять.
canvas.aspect|Проверьте несоответствие пропорций выбранной ориентации ({layout}); заранее определите способ вписывания, не меняя оба параметра без согласования.
canvas.tile_remainder|Проверьте кадрирование сетки тайлов: остаток по горизонтали {horizontal} px, по вертикали {vertical} px при выбранном размере {tile_size} px.
canvas.small_tile|Хотя бы по одной оси холст меньше одного тайла.
canvas.partial_question|Частичные крайние тайлы предусмотрены намеренно или нужно кадрирование целыми тайлами?
canvas.check|При предложенном логическом размере {width} x {height} пикселей проверьте читаемость HUD, чёткость и выравнивание пиксельной графики с сохранением пропорций.
palette.decide|Предложите для запрошенных пиксельных ресурсов палитру до {size} непрозрачных цветов, учитывая прозрачность отдельно.
palette.existing|Сначала подтвердите существующую палитру и сохраните графику, не относящуюся к задаче.
palette.check|Проверьте исходную графику: не более {size} разных непрозрачных цветов и читаемый контраст; не учитывайте прозрачность и артефакты масштабирования.
md.title|План разработки игры — PixelForge
md.work_type|Тип работы
md.controls|Управление
md.genre|Жанр
md.layout|Ориентация
md.tile_size|Размер тайла
md.logical_canvas|Логический холст
md.palette_budget|Лимит палитры
md.palette_value|До {size} непрозрачных цветов
md.request|Запрос
md.design|Проектные решения
md.acceptance|Список приёмочных проверок
md.defaults|Предустановки для проверки
label.kind.new-game|Новая игра
label.kind.feature|Новая возможность
label.kind.fix|Исправление
label.controls.keyboard|Клавиатура
label.controls.touch|Сенсорное
label.controls.both|Оба способа
section.core-loop|Основной игровой цикл
section.scene-flow|Переходы между сценами
section.pixel-art|Пиксельная графика
section.mechanic|Механика
section.compatibility|Совместимость
section.player-observation|Наблюдение игрока
section.smallest-change|Минимальное изменение
section.viewport|Видимая область
section.tile-grid|Сетка тайлов
section.genre|Жанр
section.logical-canvas|Логический холст
section.palette-budget|Лимит палитры
md.profile|Профиль проектирования
profile.sprite-animation.label|Анимация спрайтов
section.sprite-animation|Анимация спрайтов
profile.sprite-animation.decide|Для запрошенных анимированных спрайтов определите ширину и высоту кадра в логических пикселях (независимо от размера тайла и экрана), раскладку листа спрайтов или атласа и порядок идентификаторов кадров. Выберите частоту анимации (FPS) или длительность каждого кадра, циклическое или однократное воспроизведение и нужные переходы состояний; используйте прошедшее игровое время, а не число отрисованных кадров. Оставьте нерешённые параметры открытыми.
profile.sprite-animation.existing|Сначала подтвердите существующую геометрию кадров, ключи анимаций и тайминги; сохраните не относящиеся к задаче графику и состояния анимаций.
profile.sprite-animation.frames_check|Проверьте затронутые кадры при целевом размере области просмотра: логическую геометрию и выравнивание, правильный порядок кадров, отсутствие нежелательного обрезания и визуального дрожания. Сохраняйте опорную точку спрайта и границы столкновений при смене поз.
profile.sprite-animation.timing_check|Проверьте воспроизведение с выбранной частотой анимации или длительностью отдельных кадров при разной частоте отрисовки; убедитесь, что нужные циклы, одноразовые анимации и переходы завершаются корректно без сброса постороннего состояния игры. Проверьте, что удержание ввода не перезапускает анимацию на каждом обновлении, а прерывание одноразовой анимации не вызывает эффект завершения.
profile.tilemap.label|Тайловая карта
section.tilemap|Тайловая карта
profile.tilemap.decide|Для запрошенной тайловой карты определите логическую ширину и высоту тайла, начало сетки, границы карты в тайлах, где это применимо, нужный набор тайлов и их идентификаторы, назначение слоёв и порядок отрисовки. Определите проходимые и заблокированные клетки или разрешённые действия с тайлами без добавления посторонних механик. Если импорт входит в задачу, решите, как тайлы и слои источника совмещаются с сеткой игры. Оставьте нерешённые параметры открытыми.
profile.tilemap.existing|До изменений подтвердите существующий формат карты, идентификаторы тайлов, начало сетки, порядок слоёв и правила столкновений; сохраните не относящиеся к задаче слои и данные карты.
profile.tilemap.grid_check|При целевом размере области просмотра проверьте соседние края тайлов, выравнивание слоёв, правильность идентификаторов и отсутствие нежелательных зазоров или смещений. При импорте проверьте совмещение с исходной сеткой и назначение слоёв.
profile.tilemap.collision_check|Для движения или действий с тайлами в рамках задачи проверьте разрешённые и заблокированные клетки и соответствующую границу карты; убедитесь, что декоративные слои не создают нежелательных столкновений.
profile.scene-flow.label|Переходы и жизненный цикл сцен
section.scene-lifecycle|Жизненный цикл сцен
profile.scene-flow.decide|Назовите роли и ключи запрошенных сцен (меню, игра, пауза или результат только если входят в задачу). Определите триггеры входа и выхода, переходы и владельца состояния в сцене или общей сессии; решите, как подключаются и отключаются обработчики ввода. Уточните, какое состояние раунда сбрасывается и какое состояние сессии сохраняется при переходах или перезапуске. Планируйте паузу и продолжение только если они поддерживаются, включая поведение времени и удерживаемого ввода. Оставьте нерешённые сцены и значения состояния открытыми.
profile.scene-flow.existing|До изменений подтвердите существующие ключи сцен, точки жизненного цикла, переходы и владельца состояния; сохраните не относящиеся к задаче сцены, ресурсы и управление.
profile.scene-flow.transition_check|Выполните каждый согласованный триггер входа, выхода и перехода; проверьте, что ввод получает нужная сцена и нет непредусмотренного наложения сцен или дублирования обработчиков ввода.
profile.scene-flow.state_check|При нужных переходах, перезапуске и продолжении проверьте, какое состояние раунда сбрасывается и какое состояние сессии сохраняется; убедитесь в отсутствии залипшего ввода, непредусмотренной потери или дублирования постороннего состояния.
profile.input-accessibility.label|Управление и доступность
section.input-accessibility|Управление и доступность
profile.input-accessibility.decide|Для выбранных способов ввода спланируйте привязки действий (клавиатура или касания согласно выбору; геймпад только по явному запросу), разрешите конфликты привязок, различайте одиночные нажатия, удержание и соответствующие одновременные действия. Определите поведение при отпускании, отмене, потере фокуса и возобновлении, где применимо. Для затронутых элементов управления выберите размеры и интервалы сенсорных зон, если касания входят в задачу, читаемые подписи или узнаваемые значки в нужном масштабе, видимый фокус где уместно и понятную обратную связь не только цветом. Оставьте нерешённые значения открытыми.
profile.input-accessibility.existing|Сначала подтвердите текущие привязки, обработку состояния ввода, расположение элементов управления и обратную связь; сохраните остальные элементы управления и визуальную компоновку.
profile.input-accessibility.binding_check|Проверьте каждую согласованную привязку, нужные одновременные действия и переключение способов ввода, если оно поддерживается; проверьте нажатие, удержание, отпускание, отмену, потерю фокуса и возобновление где применимо, без повторных действий или зависшего ввода.
profile.input-accessibility.usability_check|В наименьшей предусмотренной области экрана и выбранном масштабе проверьте узнаваемость подписей или значков, читаемую обратную связь не только цветом, видимый фокус где уместно, доступные разделённые сенсорные зоны в пределах задачи и отсутствие обрезанных действий. Не подтверждайте проверки устройств и ассистивных технологий до их проведения.
"""),
    "uz": _catalog("""
step.new-game.core-loop|O‘yinchining takrorlanadigan bitta harakatini, uning maqsadini va darhol qaytariladigan javobni belgilang.
step.new-game.scene-flow|O‘yinchi o‘yinning shu qismini qanday boshlashi, yutishi yoki yutqazishi va qayta boshlashini belgilang.
step.new-game.pixel-art|Sprayt yoki tayl o‘lchamini, kichik palitrani va original yoki mahalliy resurslarni taklif qiling.
step.feature.mechanic|Kiritish amali, o‘yin holatining o‘zgarishi, o‘yinchiga javob va chegara holatlarini belgilang.
step.feature.compatibility|Saqlanishi kerak bo‘lgan mavjud sahna, asosiy o‘yin sikli va boshqaruvni ko‘rsating.
step.feature.pixel-art|Mavjud sprayt o‘lchami va palitrani saqlang. Zarur yangi mahalliy resurslarni sanang.
step.fix.player-observation|O‘yinchi nima qilishi, nima yuz berishi va nima yuz berishi kerakligini bayon qiling.
step.fix.smallest-change|Tuzatilishi kerak bo‘lgan bitta o‘yin qoidasi, sahna yoki javob kanalini aniqlang.
step.fix.pixel-art|Xabar qilingan nuqson talab qilmasa, mavjud resurslar va vizual o‘lchamni saqlang.
check.new-game.first|Bitta o‘yin siklini boshidan natijagacha bajaring va kutilgan hisob yoki javobni ko‘ring.
check.new-game.second|Natijadan so‘ng qayta boshlang va yangi urinish boshlang‘ich holatga qaytishini tekshiring.
check.feature.first|Imkoniyatni ishga tushiring va rejalashtirilgan holat o‘zgarishi hamda javobni kuzating.
check.feature.second|Mavjud tegishli o‘yin ketma-ketligini takrorlang va u hanuz ishlashini tekshiring.
check.fix.first|Asl o‘yin stsenariysini takrorlang va kutilgan o‘yin holatini kuzating.
check.fix.second|Yaqin oddiy amalni tekshirib, u ham to‘g‘ri ishlashini tasdiqlang.
control.keyboard.check|Tegishli ketma-ketlikni klaviatura bilan bajaring va tugma qo‘yib yuborilganda boshqaruv to‘xtashini tekshiring.
control.touch.check|Tegishli ketma-ketlikni bo‘yi qisqa sensorli ekranda bajaring; boshqaruv tugmalari yetarli darajada ochiq bo‘lsin.
control.both.check|Bir xil ketma-ketlikni klaviatura va sensorli boshqaruv bilan bajaring; har ikkisi ham natijaga yetishi kerak.
layout.portrait.label|Tik
layout.portrait.decide|Tor tik ekranda o‘yin maydoni, HUD va asosiy boshqaruvni ko‘rinadigan qilib saqlang.
layout.portrait.check|Tegishli ketma-ketlikni tik yo‘nalishda o‘yin yoki boshqaruv qismlari kesilmasdan bajaring.
layout.landscape.label|Yotiq
layout.landscape.decide|O‘yin maydoni va HUDni bo‘yi qisqa yotiq ekranga joylang, boshqaruv uchun joy qoldiring.
layout.landscape.check|Tegishli ketma-ketlikni yotiq yo‘nalishda o‘yin yoki boshqaruv qismlari kesilmasdan bajaring.
layout.auto.label|Avto (tik va yotiq)
layout.auto.decide|Ikkala yo‘nalishni rejalashtiring va ekran aylanganda joriy o‘yin holatini saqlang.
layout.auto.check|O‘yin davomida tik va yotiq yo‘nalishni almashtiring; o‘yin holati va ishlaydigan boshqaruv saqlansin.
genre.platformer.label|Platformer
genre.platformer.decide|Agar tegishli bo‘lsa, so‘ralgan qism uchun yurish va qo‘nish qoidalarini taklif qiling; sakrash so‘rovga kirmasa, uni qo‘shmang.
genre.platformer.check|Yurish va qo‘nish vazifa doirasida bo‘lsa, ularni tekshiring; boshqa boshqaruvni saqlang.
genre.top-down.label|Yuqoridan ko‘rinish
genre.top-down.decide|Agar tegishli bo‘lsa, so‘ralgan qism uchun harakat yo‘nalishlari, xarita chegaralari va o‘zaro aloqa javobini taklif qiling.
genre.top-down.check|Harakat yoki o‘zaro aloqa vazifa doirasida bo‘lsa, ruxsat etilgan yo‘ldan o‘ting va belgilangan chegaralarni tekshiring.
genre.puzzle.label|Boshqotirma
genre.puzzle.decide|Agar tegishli bo‘lsa, so‘ralgan qoidalar uchun ruxsat etilgan amallar, holat o‘zgarishi va yechim javobini taklif qiling.
genre.puzzle.check|Boshqotirma qoidalari vazifa doirasida bo‘lsa, to‘g‘ri amalni sinab holat va javobni tekshiring; faqat ko‘rsatilgan bo‘lsa qayta boshlashni sinang.
default.kind|Bitta imkoniyat hajmidagi o‘zgarish; yangi boshlang‘ich loyiha uchun new-game, xato uchun fix ni tanlang.
default.controls|Klaviatura va sensorli boshqaruv; faqat bir usul kerak bo‘lsa --controls ni belgilang.
note|Agentga murojaat qilishdan oldin oflayn tahrirlanadigan qoralama. Model yoki loyiha fayllari ishlatilmadi.
tile.new|{grid} px o‘lchamli tayl kataklaridan foydalaning; sprayt hajmini alohida tanlang.
tile.existing|Ta’sirlangan tayllar uchun {grid} px kataklardan foydalaning; o‘zgartirishdan oldin mavjud kataklarni tasdiqlang va boshqa sprayt o‘lchamlarini saqlang.
tile.check|Tegishli tayllarni {grid} px kataklarga mos tekshiring: qirralar tanlangan ko‘rsatish masshtabida bo‘shliqsiz tutashsin.
canvas.decide|Qurilma ekranining o‘lchami emas, {width} x {height} mantiqiy pikselli maydonni taklif qiling. Kerakli joylarda eng yaqin qo‘shni usuli bilan tiniq piksel grafikasini masshtablang.
canvas.existing|O‘zgartirishdan oldin mavjud mantiqiy maydonni tasdiqlang.
canvas.aspect|Tanlangan {layout} yo‘nalishiga nisbat mos kelishini ko‘rib chiqing; ikkala tanlovni indamay o‘zgartirmasdan joylashtirish usulini oldindan belgilang.
canvas.tile_remainder|Tayl kataklari bo‘yicha kadrni ko‘rib chiqing: tanlangan {tile_size} px katakda gorizontal qoldiq {horizontal} px, vertikal qoldiq {vertical} px.
canvas.small_tile|Mantiqiy maydon kamida bitta o‘qda bir tayldan kichik.
canvas.partial_question|Chekka tayllarning qisman ko‘rinishi ataylabmi yoki faqat butun tayllar kerakmi?
canvas.check|Taklif qilingan {width} x {height} mantiqiy pikselda HUD o‘qilishi va piksel grafikasining nisbat saqlangan holda tiniq, tekis masshtablanishini tekshiring.
palette.decide|So‘ralgan piksel grafikasi resurslari uchun ko‘pi bilan {size} ta shaffof bo‘lmagan rangni taklif qiling, shaffoflikni alohida hisoblang.
palette.existing|Avval mavjud palitrani tasdiqlang va vazifaga aloqasiz grafikani saqlang.
palette.check|Tegishli asl grafikada ko‘pi bilan {size} ta turli shaffof bo‘lmagan rang va o‘qiladigan kontrastni tekshiring; shaffoflik va masshtablash artefaktlarini hisoblamang.
md.title|PixelForge — o‘yin ishlab chiqish rejasi
md.work_type|Ish turi
md.controls|Boshqaruv
md.genre|Janr
md.layout|Ekran yo‘nalishi
md.tile_size|Tayl o‘lchami
md.logical_canvas|Mantiqiy maydon
md.palette_budget|Palitra chegarasi
md.palette_value|Ko‘pi bilan {size} ta shaffof bo‘lmagan rang
md.request|So‘rov
md.design|Dizayn qarorlari
md.acceptance|Qabul tekshiruvlari ro‘yxati
md.defaults|Ko‘rib chiqiladigan standart tanlovlar
label.kind.new-game|Yangi o‘yin
label.kind.feature|Yangi imkoniyat
label.kind.fix|Tuzatish
label.controls.keyboard|Klaviatura
label.controls.touch|Sensorli
label.controls.both|Ikkalasi ham
section.core-loop|Asosiy o‘yin sikli
section.scene-flow|Sahnalar ketma-ketligi
section.pixel-art|Piksel grafikasi
section.mechanic|Mexanika
section.compatibility|Moslik
section.player-observation|O‘yinchi kuzatuvi
section.smallest-change|Eng kichik o‘zgarish
section.viewport|Ko‘rish maydoni
section.tile-grid|Tayl kataklari
section.genre|Janr
section.logical-canvas|Mantiqiy maydon
section.palette-budget|Palitra chegarasi
md.profile|Loyihalash profili
profile.sprite-animation.label|Sprayt animatsiyasi
section.sprite-animation|Sprayt animatsiyasi
profile.sprite-animation.decide|So‘ralgan animatsiyali spraytlar uchun kadrning eni va bo‘yini mantiqiy piksellarda (tayl va ekran o‘lchamidan mustaqil), sprayt varag‘i yoki atlas joylashuvini va kadr identifikatorlarining tartibini belgilang. Animatsiya FPSini yoki har bir kadr davomiyligini, siklli yoki bir martalik ijroni va tegishli holat o‘tishlarini tanlang; chizilgan kadrlar sonini emas, o‘tgan o‘yin vaqtini ishlating. Hali aniqlanmagan qiymatlarni ochiq qoldiring.
profile.sprite-animation.existing|Avval mavjud kadr geometriyasi, animatsiya kalitlari va vaqt sozlamalarini tasdiqlang; vazifaga aloqasiz grafikani va animatsiya holatlarini saqlang.
profile.sprite-animation.frames_check|Tegishli kadrlarni mo‘ljallangan ko‘rinish o‘lchamida tekshiring: mantiqiy geometriya va tekislanish, kadrlarning to‘g‘ri tartibi hamda ortiqcha kesilish yoki tasvir titrashi yo‘qligi. Pozalar almashganda sprayt tayanch nuqtasi va to‘qnashuv chegaralari barqaror qolsin.
profile.sprite-animation.timing_check|Tanlangan animatsiya FPSida yoki har bir kadr davomiyligida turli chizish tezliklarida ijroni tekshiring; tegishli sikl, bir martalik ijroning tugashi va holat o‘tishini o‘yinning boshqa holatini qayta boshlatmasdan tekshiring. Tugmani ushlab turish animatsiyani har yangilanishda qayta boshlamasligini, uzilgan bir martalik animatsiya tugash effektini keltirmasligini tekshiring.
profile.tilemap.label|Tayl xaritasi
section.tilemap|Tayl xaritasi
profile.tilemap.decide|So‘ralgan tayl xaritasi uchun taylning mantiqiy eni va bo‘yini, to‘rning boshlanish nuqtasini, kerakli joylarda xarita chegaralarini tayllarda, tegishli tayllar to‘plami va identifikatorlarini, qatlamlar vazifasi hamda chizish tartibini belgilang. Begona mexanikalarni qo‘shmasdan o‘tish mumkin va to‘silgan kataklarni yoki ruxsat etilgan tayl amallarini aniqlang. Import vazifaga kirsa, manba tayllari va qatlamlarini o‘yin to‘riga qanday moslashni belgilang. Hali aniqlanmagan qiymatlarni ochiq qoldiring.
profile.tilemap.existing|O‘zgartirishdan oldin mavjud xarita formati, tayl identifikatorlari, to‘r boshlanish nuqtasi, qatlamlar tartibi va to‘qnashuv qoidalarini tasdiqlang; vazifaga aloqasiz qatlamlar va xarita ma’lumotlarini saqlang.
profile.tilemap.grid_check|Mo‘ljallangan ko‘rinish o‘lchamida qo‘shni tayl chetlari va qatlamlarning tekislanishini, tayl identifikatorlari to‘g‘riligini hamda keraksiz bo‘shliq yoki siljish yo‘qligini tekshiring. Importda manba to‘ri va qatlam vazifalariga moslashni tekshiring.
profile.tilemap.collision_check|Vazifaga tegishli harakat yoki tayl amallarida ruxsat etilgan va to‘silgan kataklarni hamda mos xarita chegarasini sinang; bezak qatlamlari keraksiz to‘qnashuvlarga sabab bo‘lmasin.
profile.scene-flow.label|Sahnalar ketma-ketligi va hayot sikli
section.scene-lifecycle|Sahnalar hayot sikli
profile.scene-flow.decide|So‘ralgan sahnalarning vazifalari va kalitlarini belgilang (menyu, o‘yin, pauza yoki natija faqat vazifaga kirsa). Kirish va chiqish shartlarini, o‘tishlarni va holat sahna yoki umumiy seansga tegishli ekanini aniqlang; kiritish ishlovchilari qanday ulanib va uzilishini belgilang. O‘tish yoki qayta boshlashda qaysi raund holatlari boshlang‘ich holatga qaytarilishi va qaysi seans holatlari saqlanishini aniqlang. Pauza va davom etishni faqat qo‘llansa, vaqt va ushlab turilgan boshqaruvning xatti-harakatlari bilan rejalang. Hali aniqlanmagan sahna va holat qiymatlarini ochiq qoldiring.
profile.scene-flow.existing|O‘zgartirishdan oldin mavjud sahna kalitlari, hayot sikli nuqtalari, o‘tishlar va holat egasini tasdiqlang; vazifaga aloqasiz sahnalar, resurslar va boshqaruvni saqlang.
profile.scene-flow.transition_check|Har bir tasdiqlangan kirish, chiqish va o‘tish shartini bajaring; kiritish tegishli sahnaga yetishini, keraksiz ustma-ust sahnalar yoki takroriy kiritish ishlovchilari yo‘qligini tekshiring.
profile.scene-flow.state_check|Tegishli o‘tish, qayta boshlash va davom etishda qaysi raund holati boshlang‘ich holatga qaytarilishi va qaysi seans holati saqlanishini tekshiring; qotib qolgan boshqaruv hamda boshqa holatlarning keraksiz yo‘qolishi yoki takrorlanishini tekshiring.
profile.input-accessibility.label|Boshqaruv va foydalanish imkoniyati
section.input-accessibility|Boshqaruv va foydalanish imkoniyati
profile.input-accessibility.decide|Tanlangan kiritish usullari uchun harakatlarning tugmalarga bog‘lanishini rejalang (tanlovga ko‘ra klaviatura yoki teginish; geympad faqat aniq so‘ralgan bo‘lsa), bog‘lanishlar to‘qnashuvini bartaraf eting, bir martalik bosish, ushlab turish va tegishli bir vaqtdagi harakatlarni farqlang. Kerakli hollarda qo‘yib yuborish, bekor qilish, fokusni yo‘qotish va davom ettirishdagi xatti-harakatni belgilang. Tegishli boshqaruv elementlari uchun teginish vazifaga kirsa teginish maydonlari o‘lchami va oralig‘i, mo‘ljallangan masshtabda o‘qiladigan yozuv yoki taniqli belgilar, kerakli hollarda ko‘rinadigan fokus hamda faqat rangga asoslanmagan tushunarli javobni tanlang. Hali belgilanmagan qiymatlarni ochiq qoldiring.
profile.input-accessibility.existing|Avval mavjud tugma bog‘lanishlari, kiritish holatini qayta ishlash, boshqaruv elementlarining joylashuvi va javobini tasdiqlang; aloqasiz boshqaruv va vizual joylashuvni saqlang.
profile.input-accessibility.binding_check|Har bir tasdiqlangan bog‘lanishni, tegishli bir vaqtdagi harakatlarni va qo‘llab-quvvatlansa kiritish usullari orasida o‘tishni sinang; kerakli hollarda bosish, ushlab turish, qo‘yib yuborish, bekor qilish, fokusni yo‘qotish va davom ettirishni takroriy harakat yoki qotib qolgan kiritishsiz tekshiring.
profile.input-accessibility.usability_check|Eng kichik mo‘ljallangan ko‘rish sohasi va tanlangan masshtabda tegishli boshqaruv yozuv yoki taniqli belgilarga, faqat rangga tayanmagan o‘qiladigan javobga, kerakli hollarda ko‘rinadigan fokusga va vazifaga kirsa yetib borish mumkin bo‘lgan alohida teginish maydonlariga ega ekanini, harakatlar kesilmaganini tekshiring. Qurilma va yordamchi texnologiya sinovlarini bajarilmaguncha tasdiqlangan deb hisoblamang.
"""),
    "tr": _catalog("""
step.new-game.core-loop|Tekrarlanan bir oyuncu eylemini, hedefini ve anlık geri bildirimini belirleyin.
step.new-game.scene-flow|Oyuncunun bu oyun bölümünü nasıl başlattığını, kazandığını veya kaybettiğini ve yeniden başlattığını tanımlayın.
step.new-game.pixel-art|Sprite ya da karo ölçeği, küçük bir palet ve özgün ya da yerel varlıklar önerin.
step.feature.mechanic|Girdiyi, oyun durumu değişikliğini, oyuncuya verilen geri bildirimi ve sınır durumlarını tanımlayın.
step.feature.compatibility|Özelliğin koruması gereken mevcut sahneyi, temel oyun döngüsünü ve kontrolleri belirtin.
step.feature.pixel-art|Mevcut sprite ölçeğini ve paleti koruyun. Gerekli yeni yerel varlıkları listeleyin.
step.fix.player-observation|Oyuncunun ne yaptığını, ne olduğunu ve ne olması gerektiğini açıklayın.
step.fix.smallest-change|Düzeltilmesi gereken tek oyun kuralını, sahneyi veya geri bildirim kanalını belirleyin.
step.fix.pixel-art|Bildirilen hata gerektirmedikçe mevcut varlıkları ve görsel ölçeği koruyun.
check.new-game.first|Başlangıçtan sonuca kadar bir oyun döngüsünü tamamlayın ve beklenen puanı veya geri bildirimi görün.
check.new-game.second|Sonuçtan sonra yeniden başlatın ve yeni oyunun ilk durumuyla başladığını doğrulayın.
check.feature.first|Özelliği kullanın ve planlanan durum değişikliğini ve geri bildirimi gözlemleyin.
check.feature.second|İlgili mevcut oyun sırasını tekrarlayın ve hâlâ çalıştığını doğrulayın.
check.fix.first|İlk oyun senaryosunu tekrarlayın ve beklenen oyun durumunu gözlemleyin.
check.fix.second|Benzer bir normal eylemi kontrol ederek davranışının hâlâ çalıştığını doğrulayın.
control.keyboard.check|İlgili sırayı klavyeyle oynayın ve tuş bırakıldığında girdinin düzgün sonlandığını kontrol edin.
control.touch.check|İlgili sırayı kısa bir dokunmatik görünüm alanında oynayın; kontrollere ulaşılabilmelidir.
control.both.check|Aynı sırayı klavye ve dokunmatik kontrollerle oynayın; her iki kontrol yöntemi de sonuca ulaşabilmelidir.
layout.portrait.label|Dikey
layout.portrait.decide|Dar dikey görünümde oyun alanını, HUD'ı ve temel kontrolleri görünür tutun.
layout.portrait.check|İlgili oyun sırasını, oyun veya kontrol öğeleri kırpılmadan dikey görünümde tamamlayın.
layout.landscape.label|Yatay
layout.landscape.decide|Oyun alanını ve HUD'ı kısa yatay görünüme sığdırın, kontrollere yer bırakın.
layout.landscape.check|İlgili oyun sırasını, oyun veya kontrol öğeleri kırpılmadan yatay görünümde tamamlayın.
layout.auto.label|Otomatik (dikey ve yatay)
layout.auto.decide|Her iki yönü de planlayın ve ekran döndüğünde mevcut oyun durumunu koruyun.
layout.auto.check|Oyun sırasında dikey ve yatay yönler arasında geçiş yapın; oyun durumu ve kullanılabilir kontroller korunmalıdır.
genre.platformer.label|Platform oyunu
genre.platformer.decide|İlgiliyse istenen bölüm için hareket ve yere iniş kuralları önerin; isteğe dahil değilse zıplamayı eklemeyin.
genre.platformer.check|Hareket ve yere iniş kapsamdaysa bunları kontrol edin; ilgisiz kontrolleri koruyun.
genre.top-down.label|Üstten görünüm
genre.top-down.decide|İlgiliyse istenen bölüm için hareket eksenleri, harita sınırları ve etkileşim geri bildirimi önerin.
genre.top-down.check|Hareket veya etkileşim kapsamdaysa izin verilen bir rotayı deneyin ve belirtilen sınırları kontrol edin.
genre.puzzle.label|Bulmaca
genre.puzzle.decide|İlgiliyse istenen kurallar için geçerli eylemler, durum değişiklikleri ve çözüm geri bildirimi önerin.
genre.puzzle.check|Bulmaca kuralları kapsamdaysa geçerli bir eylemi deneyin, durumu ve geri bildirimi kontrol edin; sıfırlamayı yalnızca belirtilmişse test edin.
default.kind|Bir özellik boyutunda değişiklik; yeni başlangıç projesi için new-game, hata düzeltmesi için fix seçin.
default.controls|Klavye ve dokunmatik; yalnızca bir giriş yöntemi kapsanacaksa --controls seçeneğini ayarlayın.
note|Ajana sormadan önce çevrimdışı düzenlenebilen taslak. Model veya proje dosyası kullanılmadı.
tile.new|{grid} px karo ızgarası kullanın; sprite boyutlarını bağımsız seçin.
tile.existing|Etkilenen karo varlıkları için {grid} px ızgara kullanın; değiştirmeden önce mevcut ızgarayı doğrulayın ve ilgisiz sprite boyutlarını koruyun.
tile.check|Etkilenen karoları {grid} px ızgaraya göre kontrol edin: kenarlar, hedef görüntüleme ölçeğinde boşluksuz birleşmelidir.
canvas.decide|Cihaz çözünürlüğü yerine {width} x {height} mantıksal piksellik bir tuval önerin. Uygun yerlerde en yakın komşu örneklemesi ile keskin piksel sanatı ölçeklendirmesi planlayın.
canvas.existing|Değiştirmeden önce mevcut tuvali doğrulayın.
canvas.aspect|Seçilen {layout} yerleşiminin en-boy uyumsuzluğunu inceleyin; iki tercihi de sessizce değiştirmeden önce sığdırma yöntemine karar verin.
canvas.tile_remainder|Karo ızgarası çerçevesini inceleyin: seçilen {tile_size} px ızgarada yatayda {horizontal} px, dikeyde {vertical} px kalan vardır.
canvas.small_tile|Tuval en az bir eksende tek karodan daha küçüktür.
canvas.partial_question|Kısmi kenar karoları kasıtlı mı, yoksa yalnızca tam karolar mı gerekiyor?
canvas.check|Önerilen {width} x {height} mantıksal pikselde, hedef en-boy oranını koruyarak okunabilir HUD ve keskin, hizalı piksel sanatı ölçeklendirmesini kontrol edin.
palette.decide|İstenen piksel sanatı varlıkları için en fazla {size} opak renk içeren bir palet bütçesi önerin; saydamlığı ayrı değerlendirin.
palette.existing|Önce mevcut paleti doğrulayın ve ilgisiz çizimleri koruyun.
palette.check|İlgili kaynak çizimlerde en fazla {size} farklı opak renk ve okunabilir kontrastı kontrol edin; saydamlığı ve görüntü ölçeklendirme bozulmalarını saymayın.
md.title|PixelForge oyun geliştirme özeti
md.work_type|İş türü
md.controls|Kontroller
md.genre|Tür
md.layout|Yerleşim
md.tile_size|Karo boyutu
md.logical_canvas|Mantıksal tuval
md.palette_budget|Palet bütçesi
md.palette_value|En fazla {size} opak renk
md.request|İstek
md.design|Tasarım kararları
md.acceptance|Kabul kontrol listesi
md.defaults|Gözden geçirilecek varsayılanlar
label.kind.new-game|Yeni oyun
label.kind.feature|Yeni özellik
label.kind.fix|Düzeltme
label.controls.keyboard|Klavye
label.controls.touch|Dokunmatik
label.controls.both|Her ikisi
section.core-loop|Temel oyun döngüsü
section.scene-flow|Sahne akışı
section.pixel-art|Piksel sanatı
section.mechanic|Mekanik
section.compatibility|Uyumluluk
section.player-observation|Oyuncu gözlemi
section.smallest-change|En küçük değişiklik
section.viewport|Görünüm alanı
section.tile-grid|Karo ızgarası
section.genre|Tür
section.logical-canvas|Mantıksal tuval
section.palette-budget|Palet bütçesi
md.profile|Tasarım profili
profile.sprite-animation.label|Sprite animasyonu
section.sprite-animation|Sprite animasyonu
profile.sprite-animation.decide|İstenen hareketli sprite'lar için kare genişliği ve yüksekliğini mantıksal piksel olarak (karo ve ekran boyutundan bağımsız), sprite sayfası veya atlas düzenini ve kare kimliklerinin sırasını belirleyin. Animasyon FPS değerini veya kare sürelerini, döngülü ya da tek seferlik oynatmayı ve ilgili durum geçişlerini seçin; çizilen kare sayısını değil, geçen oyun süresini kullanın. Kararlaştırılmamış değerleri açık bırakın.
profile.sprite-animation.existing|Önce mevcut kare geometrisini, animasyon anahtarlarını ve zamanlamayı doğrulayın; ilgisiz görselleri ve animasyon durumlarını koruyun.
profile.sprite-animation.frames_check|Etkilenen kareleri hedef görüntü alanında kontrol edin: mantıksal kare geometrisi ve hizalama, doğru kare sırası, istenmeyen kırpılma veya görsel titreşimin olmaması. Pozlar arasında sprite bağlantı noktasını ve çarpışma sınırlarını sabit tutun.
profile.sprite-animation.timing_check|Seçilen animasyon FPS değerinde veya kare sürelerinde farklı çizim hızlarıyla oynatmayı kontrol edin; ilgili her döngüyü, tek seferlik animasyonun tamamlanmasını ve geçişini ilgisiz oyun durumunu sıfırlamadan doğrulayın. Basılı girişin her güncellemede oynatmayı yeniden başlatmadığını ve kesilen tek seferlik animasyonun tamamlanma etkisini tetiklemediğini doğrulayın.
profile.tilemap.label|Karo haritası
section.tilemap|Karo haritası
profile.tilemap.decide|İstenen karo haritası için mantıksal karo genişliği ve yüksekliğini, ızgara başlangıcını, uygun olduğunda karo cinsinden harita sınırlarını, ilgili karo setini ve kimliklerini, katman görevlerini ve çizim sırasını belirleyin. İlgisiz mekanikler eklemeden geçilebilir ve engelli hücreleri veya izin verilen karo etkileşimlerini tanımlayın. İçe aktarma kapsamdaysa kaynak karoların ve katmanların oyun ızgarasıyla nasıl hizalanacağını belirleyin. Kararlaştırılmamış değerleri açık bırakın.
profile.tilemap.existing|Değişiklikten önce mevcut harita biçimini, karo kimliklerini, ızgara başlangıcını, katman sırasını ve çarpışma kurallarını doğrulayın; ilgisiz katmanları ve harita verilerini koruyun.
profile.tilemap.grid_check|Hedef görüntü alanında komşu karo kenarlarını, katman hizalamasını, doğru karo kimliklerini ve istenmeyen boşluk veya kayma olmadığını kontrol edin. İçe aktarmada kaynak ızgarası ve katman görevleriyle hizalamayı doğrulayın.
profile.tilemap.collision_check|Kapsamdaki hareket veya karo etkileşimleri için izin verilen ve engelli hücreleri ve ilgili harita sınırını test edin; dekoratif katmanların istenmeyen çarpışmalara yol açmadığından emin olun.
profile.scene-flow.label|Sahne akışı ve yaşam döngüsü
section.scene-lifecycle|Sahne yaşam döngüsü
profile.scene-flow.decide|İstenen sahnelerin rollerini ve anahtarlarını belirtin (menü, oyun, duraklatma veya sonuç yalnızca kapsamdaysa). Giriş ve çıkış tetikleyicilerini, geçişleri ve durumun sahneye ya da ortak oturuma ait olmasını belirleyin; girdi işleyicilerinin nasıl bağlanıp kaldırılacağına karar verin. Geçişlerde veya yeniden başlatmada hangi tur durumunun sıfırlanacağını ve hangi oturum durumunun korunacağını belirleyin. Duraklatma ve devam etmeyi yalnızca destekleniyorsa, zaman ve basılı tutulan girdilerin davranışıyla birlikte planlayın. Kararlaştırılmamış sahneleri ve durum değerlerini açık bırakın.
profile.scene-flow.existing|Değişiklikten önce mevcut sahne anahtarlarını, yaşam döngüsü noktalarını, geçişleri ve durum sahipliğini doğrulayın; ilgisiz sahneleri, varlıkları ve kontrolleri koruyun.
profile.scene-flow.transition_check|Onaylanan her giriş, çıkış tetikleyicisini ve geçişi uygulayın; girdiyi hedef sahnenin aldığını, istenmeyen üst üste sahneler veya yinelenen girdi işleyicileri bulunmadığını kontrol edin.
profile.scene-flow.state_check|İlgili geçişler, yeniden başlatma ve devam etmede hangi tur durumunun sıfırlandığını ve hangi oturum durumunun korunduğunu doğrulayın; takılı kalan girdiyi veya ilgisiz durumun istenmeden kaybolmasını ya da yinelenmesini kontrol edin.
profile.input-accessibility.label|Girdi ve erişilebilirlik
section.input-accessibility|Girdi ve erişilebilirlik
profile.input-accessibility.decide|Seçilen girdi yöntemleri için eylem eşlemelerini planlayın (seçime göre klavye veya dokunma; oyun kumandası yalnızca açıkça istendiyse), eşleme çakışmalarını çözün, tek basışı, basılı tutmayı ve ilgili eşzamanlı eylemleri ayırın. Uygun olduğunda bırakma, iptal, odak kaybı ve oyuna devam davranışını belirleyin. Kapsamdaki kontroller için dokunma kapsama giriyorsa dokunma hedeflerinin boyut ve aralıklarını, amaçlanan ölçekte okunaklı etiketleri veya tanınabilir simgeleri, ilgili yerlerde görünür odağı ve yalnızca renge dayanmayan anlamlı geri bildirimi seçin. Karar verilmemiş değerleri açık bırakın.
profile.input-accessibility.existing|Önce mevcut eşlemeleri, girdi durumunun işlenmesini, kontrol düzenini ve geri bildirimi doğrulayın; ilgisiz kontrolleri ve görsel düzeni koruyun.
profile.input-accessibility.binding_check|Onaylanan her eşlemeyi, ilgili eşzamanlı eylemleri ve destekleniyorsa girdi yöntemleri arasında geçişi deneyin; uygun olduğunda basma, basılı tutma, bırakma, iptal, odak kaybı ve devam etme davranışını yinelenen eylem veya takılı kalan girdi olmadan kontrol edin.
profile.input-accessibility.usability_check|Amaçlanan en küçük görünüm alanında ve seçilen ölçekte, ilgili kontrollerin tanınabilir etiket veya simgelerini, yalnızca renge dayanmayan okunaklı geri bildirimi, uygun yerlerde görünür odağı, kapsamdaki erişilebilir ve birbirinden ayrılmış dokunma hedeflerini ve kesilmeyen eylemleri kontrol edin. Cihaz ve yardımcı teknoloji kontrollerini yapılana kadar doğrulanmış saymayın.
"""),
    "es": _catalog("""
step.new-game.core-loop|Elige una acción repetida del jugador, su objetivo y la respuesta inmediata del juego.
step.new-game.scene-flow|Define cómo el jugador inicia la sección jugable, gana o pierde y vuelve a empezar.
step.new-game.pixel-art|Propón una escala de sprites o teselas, una paleta pequeña y recursos originales o locales.
step.feature.mechanic|Define la entrada, el cambio de estado del juego, la respuesta al jugador y los casos límite.
step.feature.compatibility|Identifica la escena, el bucle principal y los controles existentes que la función debe conservar.
step.feature.pixel-art|Conserva la escala de sprites y la paleta existentes. Enumera los nuevos recursos locales necesarios.
step.fix.player-observation|Describe qué hace el jugador, qué sucede y qué debería suceder.
step.fix.smallest-change|Identifica la única regla, escena o respuesta del juego que debe corregirse.
step.fix.pixel-art|Conserva los recursos y la escala visual existentes salvo que el defecto requiera corregirlos.
check.new-game.first|Completa un ciclo jugable desde el inicio hasta el resultado y comprueba la puntuación o respuesta prevista.
check.new-game.second|Reinicia tras el resultado y verifica que la nueva partida comienza en su estado inicial.
check.feature.first|Activa la función y observa el cambio de estado y la respuesta previstos.
check.feature.second|Repite la secuencia relevante del juego existente y verifica que sigue funcionando.
check.fix.first|Repite el escenario original y observa el estado de juego esperado.
check.fix.second|Comprueba una acción normal próxima para confirmar que su comportamiento sigue funcionando.
control.keyboard.check|Juega la secuencia relevante con el teclado y comprueba que la entrada termina al soltar la tecla.
control.touch.check|Juega la secuencia relevante en una pantalla táctil de poca altura; los controles deben seguir al alcance.
control.both.check|Juega la misma secuencia con teclado y controles táctiles; ambos modos deben alcanzar el resultado.
layout.portrait.label|Vertical
layout.portrait.decide|Mantén visibles el área de juego, el HUD y los controles principales en una pantalla vertical estrecha.
layout.portrait.check|Completa la secuencia relevante en vertical sin recortar elementos del juego ni controles.
layout.landscape.label|Horizontal
layout.landscape.decide|Ajusta el área de juego y el HUD a una pantalla horizontal de poca altura, dejando espacio para los controles.
layout.landscape.check|Completa la secuencia relevante en horizontal sin recortar elementos del juego ni controles.
layout.auto.label|Automática (vertical y horizontal)
layout.auto.decide|Planifica ambas orientaciones y conserva el estado de juego actual si gira la pantalla.
layout.auto.check|Cambia entre vertical y horizontal durante la partida; el estado del juego y los controles utilizables deben mantenerse.
genre.platformer.label|Plataformas
genre.platformer.decide|Si procede, propón reglas de desplazamiento y aterrizaje para la sección solicitada; no añadas saltos si no forman parte del encargo.
genre.platformer.check|Comprueba el desplazamiento y el aterrizaje si forman parte del alcance; conserva los controles no relacionados.
genre.top-down.label|Vista cenital
genre.top-down.decide|Si procede, propón ejes de movimiento, límites del mapa y respuesta a la interacción para la sección solicitada.
genre.top-down.check|Si el alcance incluye movimiento o interacción, prueba una ruta permitida y comprueba los límites definidos.
genre.puzzle.label|Rompecabezas
genre.puzzle.decide|Si procede, propón acciones válidas, cambios de estado y respuestas al resolver el rompecabezas según las reglas solicitadas.
genre.puzzle.check|Si el alcance incluye las reglas del rompecabezas, prueba una acción válida y verifica el estado y la respuesta; prueba el reinicio solo si se especifica.
default.kind|Cambio del tamaño de una función; elige new-game para un nuevo proyecto inicial o fix para un error.
default.controls|Teclado y táctil; indica --controls si solo se requiere un modo de entrada.
note|Borrador sin conexión para editar antes de consultar al agente. No se han usado modelos ni archivos del proyecto.
tile.new|Usa una cuadrícula de teselas de {grid} px; elige los tamaños de los sprites por separado.
tile.existing|Usa una cuadrícula de {grid} px para las teselas afectadas; confirma la cuadrícula existente antes de cambiarla y conserva las dimensiones de los demás sprites.
tile.check|Comprueba las teselas afectadas con la cuadrícula de {grid} px: los bordes deben unirse sin huecos a la escala de visualización prevista.
canvas.decide|Propón un lienzo de {width} x {height} píxeles lógicos, no una resolución de dispositivo. Planifica un escalado nítido del arte de píxeles mediante vecino más cercano cuando proceda.
canvas.existing|Confirma el lienzo existente antes de cambiarlo.
canvas.aspect|Revisa la discrepancia de proporciones con la orientación elegida ({layout}); decide cómo encajarlo antes de implementar, sin modificar ninguna preferencia en silencio.
canvas.tile_remainder|Revisa el encuadre de la cuadrícula: sobran {horizontal} px en horizontal y {vertical} px en vertical con las teselas de {tile_size} px elegidas.
canvas.small_tile|El lienzo es menor que una tesela en al menos un eje.
canvas.partial_question|¿Se prevén teselas parciales en los bordes o se requiere un encuadre de teselas completas?
canvas.check|Con los {width} x {height} píxeles lógicos propuestos, comprueba la legibilidad del HUD y un escalado nítido y alineado que conserve la proporción prevista.
palette.decide|Propón un límite de hasta {size} colores opacos para los recursos de arte de píxeles solicitados, tratando la transparencia por separado.
palette.existing|Confirma primero la paleta existente y conserva el arte que no forma parte del encargo.
palette.check|Revisa el arte original relevante para comprobar que no supera {size} colores opacos diferentes y mantiene un contraste legible; excluye del recuento la transparencia y los artefactos de escalado.
md.title|Plan de desarrollo de juego — PixelForge
md.work_type|Tipo de trabajo
md.controls|Controles
md.genre|Género
md.layout|Orientación
md.tile_size|Tamaño de tesela
md.logical_canvas|Lienzo lógico
md.palette_budget|Límite de paleta
md.palette_value|Hasta {size} colores opacos
md.request|Solicitud
md.design|Decisiones de diseño
md.acceptance|Lista de comprobación de aceptación
md.defaults|Valores predeterminados para revisar
label.kind.new-game|Juego nuevo
label.kind.feature|Nueva función
label.kind.fix|Corrección
label.controls.keyboard|Teclado
label.controls.touch|Táctil
label.controls.both|Ambos
section.core-loop|Bucle principal
section.scene-flow|Flujo de escenas
section.pixel-art|Arte de píxeles
section.mechanic|Mecánica
section.compatibility|Compatibilidad
section.player-observation|Observación del jugador
section.smallest-change|Cambio mínimo
section.viewport|Área de visualización
section.tile-grid|Cuadrícula de teselas
section.genre|Género
section.logical-canvas|Lienzo lógico
section.palette-budget|Límite de paleta
md.profile|Perfil de diseño
profile.sprite-animation.label|Animación de sprites
section.sprite-animation|Animación de sprites
profile.sprite-animation.decide|Para los sprites animados solicitados, define el ancho y alto de cada fotograma en píxeles lógicos (independientes del tamaño de las teselas y de la pantalla), la disposición de la hoja de sprites o atlas y el orden de los identificadores de fotogramas. Decide los FPS de animación o la duración por fotograma, la reproducción en bucle o una sola vez y las transiciones de estado pertinentes; usa el tiempo de juego transcurrido, no el número de fotogramas renderizados. Deja abiertos los valores sin decidir.
profile.sprite-animation.existing|Confirma primero la geometría de los fotogramas, las claves de animación y los tiempos actuales; conserva el arte y los estados de animación ajenos al cambio.
profile.sprite-animation.frames_check|Comprueba los fotogramas afectados al tamaño de visualización previsto: geometría lógica y alineación, orden correcto de fotogramas y ausencia de recortes o saltos visuales involuntarios. Mantén estables el punto de anclaje del sprite y los límites de colisión entre poses.
profile.sprite-animation.timing_check|Comprueba la reproducción con los FPS de animación o las duraciones por fotograma seleccionados a distintas frecuencias de renderizado; verifica cada bucle, finalización única y transición pertinentes sin reiniciar otros estados del juego. Verifica que mantener pulsado el control no reinicie la animación en cada actualización y que interrumpir una reproducción única no active efectos de finalización.
profile.tilemap.label|Mapa de teselas
section.tilemap|Mapa de teselas
profile.tilemap.decide|Para el mapa de teselas solicitado, define el ancho y alto lógicos de la tesela, el origen de la cuadrícula, los límites del mapa en teselas cuando corresponda, el conjunto de teselas y sus identificadores pertinentes, la función de las capas y su orden de renderizado. Identifica las celdas transitables y bloqueadas o las interacciones permitidas con las teselas sin añadir mecánicas ajenas. Si la importación está en el alcance, decide cómo se alinean las teselas y capas de origen con la cuadrícula del juego. Deja abiertos los valores sin decidir.
profile.tilemap.existing|Antes de modificar, confirma el formato del mapa existente, los identificadores de teselas, el origen de la cuadrícula, el orden de capas y las reglas de colisión; conserva las capas y datos del mapa ajenos al cambio.
profile.tilemap.grid_check|Al tamaño de visualización previsto, comprueba los bordes de teselas adyacentes, la alineación de capas, la corrección de los identificadores y la ausencia de huecos o desplazamientos involuntarios. Si importas, verifica la alineación con la cuadrícula y funciones de capas de origen.
profile.tilemap.collision_check|Para el movimiento o las interacciones con teselas en alcance, prueba las celdas permitidas y bloqueadas y el límite del mapa correspondiente; asegúrate de que las capas decorativas no generen colisiones involuntarias.
profile.scene-flow.label|Flujo y ciclo de vida de escenas
section.scene-lifecycle|Ciclo de vida de escenas
profile.scene-flow.decide|Nombra las funciones y claves de las escenas solicitadas (menú, juego, pausa o resultado solo si están en el alcance). Especifica los activadores de entrada y salida, las transiciones y qué escena o sesión compartida posee el estado; decide cómo se conectan y liberan los manejadores de entrada. Determina qué estado de la ronda se restablece y qué estado de sesión permanece durante transiciones o reinicios. Planifica pausa y reanudación solo si se admiten, incluido el comportamiento del tiempo y de entradas mantenidas. Deja abiertas las escenas y los valores de estado sin decidir.
profile.scene-flow.existing|Antes de modificar, confirma las claves de escenas existentes, los puntos del ciclo de vida, las transiciones y la propiedad del estado; conserva escenas, recursos y controles ajenos al cambio.
profile.scene-flow.transition_check|Ejecuta cada activador de entrada, salida y transición aprobado; comprueba que la escena prevista recibe la entrada y que no hay superposición involuntaria de escenas ni manejadores de entrada duplicados.
profile.scene-flow.state_check|En las transiciones, reinicios y reanudaciones pertinentes, verifica qué estado de ronda se restablece y qué estado de sesión permanece; comprueba que no haya entradas atascadas ni pérdida o duplicación involuntaria de otros estados.
profile.input-accessibility.label|Entrada y accesibilidad
section.input-accessibility|Entrada y accesibilidad
profile.input-accessibility.decide|Para los modos de entrada seleccionados, planifica las asignaciones de acciones (teclado o táctil según la selección; mando solo si se pide explícitamente), resuelve conflictos de asignación y distingue pulsaciones únicas, acciones mantenidas y acciones simultáneas pertinentes. Define el comportamiento al soltar, cancelar, perder el foco y reanudar cuando corresponda. Para los controles en cuestión, elige tamaños y separación de áreas táctiles si el control táctil está en el alcance, etiquetas legibles o iconos reconocibles a la escala prevista, foco visible cuando proceda y retroalimentación significativa que no dependa solo del color. Deja abiertos los valores aún sin decidir.
profile.input-accessibility.existing|Confirma primero las asignaciones, la gestión del estado de entrada, la disposición de controles y la retroalimentación existentes; conserva los controles y la disposición visual no relacionados.
profile.input-accessibility.binding_check|Prueba cada asignación aprobada, las acciones simultáneas pertinentes y el cambio de modo si se admite; comprueba pulsar, mantener, soltar, cancelar, perder el foco y reanudar cuando corresponda, sin acciones duplicadas ni entradas bloqueadas.
profile.input-accessibility.usability_check|En el área de visualización más pequeña prevista y a la escala elegida, comprueba las etiquetas o iconos reconocibles de los controles pertinentes, la retroalimentación legible que no dependa solo del color, el foco visible cuando proceda, las áreas táctiles accesibles y separadas si están en el alcance y que ninguna acción quede recortada. No des por confirmadas las pruebas de dispositivos ni de tecnologías de asistencia hasta realizarlas.
"""),
    "fr": _catalog("""
step.new-game.core-loop|Choisissez une action répétée du joueur, son objectif et son retour immédiat.
step.new-game.scene-flow|Définissez comment le joueur commence cette portion jouable, gagne ou perd, puis recommence.
step.new-game.pixel-art|Proposez une échelle de sprites ou de tuiles, une petite palette et des ressources originales ou locales.
step.feature.mechanic|Définissez la commande, le changement d'état du jeu, le retour au joueur et les cas limites.
step.feature.compatibility|Identifiez la scène, la boucle principale et les commandes existantes que la fonctionnalité doit préserver.
step.feature.pixel-art|Conservez l'échelle des sprites et la palette existantes. Listez les nouvelles ressources locales nécessaires.
step.fix.player-observation|Décrivez ce que fait le joueur, ce qui se passe et le résultat attendu.
step.fix.smallest-change|Identifiez la règle de jeu, la scène ou le canal de retour précis à corriger.
step.fix.pixel-art|Préservez les ressources et l'échelle visuelle existantes, sauf si le défaut signalé nécessite une correction.
check.new-game.first|Terminez une boucle du début au résultat et observez le score ou le retour prévu.
check.new-game.second|Recommencez après le résultat et vérifiez que la nouvelle partie revient à son état initial.
check.feature.first|Déclenchez la fonctionnalité et observez le changement d'état ainsi que le retour prévus.
check.feature.second|Répétez la séquence de jeu existante et vérifiez qu'elle fonctionne toujours.
check.fix.first|Reproduisez le scénario de jeu initial et observez l'état de jeu attendu.
check.fix.second|Vérifiez une action normale voisine afin de confirmer qu'elle fonctionne encore correctement.
control.keyboard.check|Jouez la séquence concernée avec le clavier et vérifiez que la commande cesse au relâchement de la touche.
control.touch.check|Jouez la séquence concernée sur un écran tactile de faible hauteur ; les commandes doivent rester accessibles.
control.both.check|Jouez la même séquence au clavier et en tactile ; les deux modes de commande doivent permettre d'atteindre le résultat.
layout.portrait.label|Portrait
layout.portrait.decide|Gardez la zone de jeu, le HUD et les commandes principales visibles sur un écran portrait étroit.
layout.portrait.check|Terminez la séquence concernée en portrait sans rogner le jeu ni les commandes.
layout.landscape.label|Paysage
layout.landscape.decide|Adaptez la zone de jeu et le HUD à un écran paysage de faible hauteur, en laissant de la place aux commandes.
layout.landscape.check|Terminez la séquence concernée en paysage sans rogner le jeu ni les commandes.
layout.auto.label|Auto (portrait et paysage)
layout.auto.decide|Prévoyez les deux orientations et conservez l'état de jeu courant si l'écran pivote.
layout.auto.check|Passez du portrait au paysage pendant la partie ; l'état de jeu et les commandes utilisables doivent être conservés.
genre.platformer.label|Jeu de plateformes
genre.platformer.decide|Si pertinent, proposez des règles de déplacement et d'atterrissage pour la portion demandée ; n'ajoutez pas de saut s'il ne fait pas partie de la demande.
genre.platformer.check|Vérifiez le déplacement et l'atterrissage si ces mécaniques entrent dans le périmètre ; préservez les autres commandes.
genre.top-down.label|Vue de dessus
genre.top-down.decide|Si pertinent, proposez les axes de déplacement, les limites de la carte et le retour d'interaction pour la portion demandée.
genre.top-down.check|Si le déplacement ou l'interaction entre dans le périmètre, essayez un trajet autorisé et vérifiez les limites définies.
genre.puzzle.label|Casse-tête
genre.puzzle.decide|Si pertinent, proposez des actions valides, des changements d'état et un retour de résolution pour les règles demandées.
genre.puzzle.check|Si les règles du casse-tête entrent dans le périmètre, essayez une action valide et vérifiez l'état et le retour ; ne testez la réinitialisation que si elle est spécifiée.
default.kind|Modification à l'échelle d'une fonctionnalité ; choisissez new-game pour un nouveau projet de départ ou fix pour une erreur.
default.controls|Clavier et tactile ; utilisez --controls si un seul mode de commande est nécessaire.
note|Brouillon hors ligne à modifier avant de consulter l'agent. Aucun modèle ni fichier de projet n'a été utilisé.
tile.new|Utilisez une grille de tuiles de {grid} px ; choisissez séparément la taille des sprites.
tile.existing|Utilisez une grille de {grid} px pour les tuiles concernées ; confirmez la grille existante avant de la changer et conservez les dimensions des autres sprites.
tile.check|Vérifiez les tuiles concernées sur la grille de {grid} px : leurs bords doivent s'aligner sans espace à l'échelle d'affichage prévue.
canvas.decide|Proposez un canevas de {width} x {height} pixels logiques, et non une résolution d'appareil. Prévoyez un redimensionnement net du pixel art par plus proche voisin si cela convient.
canvas.existing|Confirmez le canevas existant avant de le modifier.
canvas.aspect|Examinez l'écart de proportions avec l'orientation choisie ({layout}) ; décidez comment ajuster l'affichage avant la mise en œuvre plutôt que de modifier une préférence sans le signaler.
canvas.tile_remainder|Examinez le cadrage de la grille : il reste {horizontal} px horizontalement et {vertical} px verticalement sur la grille choisie de {tile_size} px.
canvas.small_tile|Le canevas est plus petit qu'une tuile sur au moins un axe.
canvas.partial_question|Les tuiles partielles sur les bords sont-elles voulues, ou faut-il cadrer des tuiles entières ?
canvas.check|Aux {width} x {height} pixels logiques proposés, vérifiez la lisibilité du HUD et la netteté du pixel art aligné en préservant les proportions prévues.
palette.decide|Proposez une palette allant jusqu'à {size} couleurs opaques pour les ressources de pixel art demandées, en traitant séparément la transparence.
palette.existing|Confirmez d'abord la palette existante et préservez les graphismes sans rapport avec la demande.
palette.check|Examinez le graphisme source concerné : au plus {size} couleurs opaques différentes et un contraste lisible ; excluez la transparence et les artefacts de redimensionnement du comptage.
md.title|Plan de développement de jeu — PixelForge
md.work_type|Type de travail
md.controls|Commandes
md.genre|Genre
md.layout|Orientation
md.tile_size|Taille des tuiles
md.logical_canvas|Canevas logique
md.palette_budget|Limite de palette
md.palette_value|Jusqu'à {size} couleurs opaques
md.request|Demande
md.design|Décisions de conception
md.acceptance|Liste des vérifications d'acceptation
md.defaults|Choix par défaut à revoir
label.kind.new-game|Nouveau jeu
label.kind.feature|Nouvelle fonctionnalité
label.kind.fix|Correction
label.controls.keyboard|Clavier
label.controls.touch|Tactile
label.controls.both|Les deux
section.core-loop|Boucle principale
section.scene-flow|Enchaînement des scènes
section.pixel-art|Pixel art
section.mechanic|Mécanique
section.compatibility|Compatibilité
section.player-observation|Observation du joueur
section.smallest-change|Modification minimale
section.viewport|Zone d'affichage
section.tile-grid|Grille de tuiles
section.genre|Genre
section.logical-canvas|Canevas logique
section.palette-budget|Limite de palette
md.profile|Profil de conception
profile.sprite-animation.label|Animation de sprites
section.sprite-animation|Animation de sprites
profile.sprite-animation.decide|Pour les sprites animés demandés, indiquez la largeur et la hauteur des images en pixels logiques (indépendamment de la taille des tuiles et de l’écran), l’agencement de la planche de sprites ou de l’atlas et l’ordre des identifiants d’images. Choisissez la fréquence d’animation (FPS) ou la durée de chaque image, la lecture en boucle ou unique et les transitions d’état pertinentes ; utilisez le temps de jeu écoulé, non le nombre d’images rendues. Laissez ouvertes les valeurs non décidées.
profile.sprite-animation.existing|Confirmez d’abord la géométrie des images, les clés d’animation et les durées existantes ; préservez les graphismes et les états d’animation sans rapport avec la demande.
profile.sprite-animation.frames_check|Vérifiez les images concernées à la taille d’affichage prévue : géométrie logique et alignement, ordre correct des images, absence de rognage ou de sautillement visuel involontaire. Gardez stables le point d’ancrage du sprite et les limites de collision entre les poses.
profile.sprite-animation.timing_check|Vérifiez la lecture avec la fréquence d’animation ou les durées par image choisies à différentes cadences de rendu ; contrôlez chaque boucle, fin d’animation unique et transition pertinentes sans réinitialiser d’autres états du jeu. Vérifiez qu’une commande maintenue ne relance pas la lecture à chaque mise à jour et qu’une animation unique interrompue ne déclenche pas les effets de fin.
profile.tilemap.label|Carte de tuiles
section.tilemap|Carte de tuiles
profile.tilemap.decide|Pour la carte de tuiles demandée, définissez la largeur et la hauteur logiques d’une tuile, l’origine de la grille, les limites de la carte en tuiles si pertinent, le jeu de tuiles et leurs identifiants, le rôle des couches et leur ordre de rendu. Identifiez les cellules praticables et bloquées ou les interactions autorisées avec les tuiles sans ajouter de mécaniques étrangères. Si l’importation est demandée, décidez comment les tuiles et couches source s’alignent sur la grille du jeu. Laissez ouvertes les valeurs non décidées.
profile.tilemap.existing|Avant toute modification, confirmez le format de carte existant, les identifiants des tuiles, l’origine de la grille, l’ordre des couches et les règles de collision ; préservez les couches et données de carte hors du périmètre.
profile.tilemap.grid_check|À la taille d’affichage prévue, vérifiez les bords des tuiles adjacentes, l’alignement des couches, les identifiants corrects et l’absence d’espaces ou de décalages involontaires. En cas d’importation, vérifiez l’alignement avec la grille et les rôles des couches source.
profile.tilemap.collision_check|Pour les déplacements ou interactions avec les tuiles concernés, testez les cellules autorisées et bloquées et la limite de carte pertinente ; assurez-vous que les couches décoratives n’introduisent pas de collisions involontaires.
profile.scene-flow.label|Enchaînement et cycle de vie des scènes
section.scene-lifecycle|Cycle de vie des scènes
profile.scene-flow.decide|Nommez les rôles et les clés des scènes demandées (menu, jeu, pause ou résultat uniquement si concernés). Définissez les déclencheurs d’entrée et de sortie, les transitions et la responsabilité de l’état par scène ou session partagée ; décidez comment les gestionnaires d’entrée sont attachés et libérés. Déterminez quel état de manche est réinitialisé et quel état de session est conservé lors des transitions ou du redémarrage. Prévoyez pause et reprise uniquement si prises en charge, y compris le comportement du temps et des entrées maintenues. Laissez ouvertes les scènes et valeurs d’état non décidées.
profile.scene-flow.existing|Avant toute modification, confirmez les clés de scènes existantes, les points du cycle de vie, les transitions et la responsabilité de l’état ; préservez les scènes, ressources et commandes hors périmètre.
profile.scene-flow.transition_check|Testez chaque déclencheur d’entrée et de sortie et chaque transition approuvés ; vérifiez que la scène prévue reçoit les entrées et qu’il n’y a ni chevauchement de scènes involontaire ni gestionnaires d’entrée en double.
profile.scene-flow.state_check|Lors des transitions, redémarrages et reprises pertinents, vérifiez quel état de manche est réinitialisé et quel état de session reste conservé ; contrôlez les entrées bloquées et toute perte ou duplication involontaire d’autres états.
profile.input-accessibility.label|Commandes et accessibilité
section.input-accessibility|Commandes et accessibilité
profile.input-accessibility.decide|Pour les modes de commande sélectionnés, planifiez les associations des actions (clavier ou tactile selon le choix ; manette uniquement sur demande explicite), résolvez les conflits d’association et distinguez les pressions uniques, les actions maintenues et les actions simultanées pertinentes. Définissez le comportement au relâchement, à l’annulation, à la perte du focus et à la reprise si applicable. Pour les commandes concernées, choisissez la taille et l’espacement des zones tactiles si le tactile est prévu, des libellés lisibles ou des icônes reconnaissables à l’échelle prévue, un focus visible si pertinent et un retour compréhensible qui ne repose pas seulement sur la couleur. Laissez les valeurs indécises ouvertes.
profile.input-accessibility.existing|Confirmez d’abord les associations, la gestion de l’état des entrées, la disposition des commandes et les retours existants ; préservez les commandes et la disposition visuelle non concernées.
profile.input-accessibility.binding_check|Essayez chaque association approuvée, les actions simultanées pertinentes et le changement de mode s’il est pris en charge ; vérifiez la pression, le maintien, le relâchement, l’annulation, la perte du focus et la reprise si pertinent, sans action dupliquée ni entrée bloquée.
profile.input-accessibility.usability_check|Dans la plus petite zone d’affichage prévue et à l’échelle choisie, vérifiez les libellés ou icônes reconnaissables des commandes concernées, les retours lisibles qui ne reposent pas seulement sur la couleur, le focus visible si pertinent, les zones tactiles accessibles et séparées si elles sont prévues, et l’absence d’action tronquée. Ne confirmez les essais sur appareils et technologies d’assistance qu’après les avoir réalisés.
"""),
    "de": _catalog("""
step.new-game.core-loop|Wähle eine wiederkehrende Spieleraktion, ihr Ziel und die unmittelbare Rückmeldung aus.
step.new-game.scene-flow|Definiere, wie der Spieler den spielbaren Abschnitt startet, gewinnt oder verliert und neu beginnt.
step.new-game.pixel-art|Schlage eine Sprite- oder Kachelgröße, eine kleine Farbpalette und eigene oder lokale Ressourcen vor.
step.feature.mechanic|Definiere Eingabe, Änderung des Spielzustands, Rückmeldung an den Spieler und Grenzfälle.
step.feature.compatibility|Benenne die bestehende Szene, Spielschleife und Steuerung, die die Funktion erhalten muss.
step.feature.pixel-art|Behalte die bestehende Sprite-Größe und Farbpalette bei. Liste die benötigten neuen lokalen Ressourcen auf.
step.fix.player-observation|Beschreibe, was der Spieler tut, was passiert und was passieren sollte.
step.fix.smallest-change|Bestimme die einzelne Spielregel, Szene oder Rückmeldung, die korrigiert werden muss.
step.fix.pixel-art|Erhalte bestehende Ressourcen und den visuellen Maßstab, sofern der gemeldete Fehler keine Änderung erfordert.
check.new-game.first|Schließe eine Spielschleife vom Start bis zum Ergebnis ab und prüfe die vorgesehenen Punkte oder die Spielrückmeldung.
check.new-game.second|Starte nach dem Ergebnis neu und prüfe, ob der neue Durchlauf im Anfangszustand beginnt.
check.feature.first|Löse die Funktion aus und beobachte die geplante Zustandsänderung und Rückmeldung.
check.feature.second|Wiederhole die relevante bestehende Spielsequenz und prüfe, ob sie weiterhin funktioniert.
check.fix.first|Wiederhole das ursprüngliche Spielszenario und beobachte den erwarteten Spielzustand.
check.fix.second|Prüfe eine benachbarte normale Aktion, um zu bestätigen, dass sie weiterhin korrekt funktioniert.
control.keyboard.check|Spiele die relevante Sequenz mit der Tastatur und prüfe, ob die Eingabe beim Loslassen der Taste endet.
control.touch.check|Spiele die relevante Sequenz in einem niedrigen Touch-Sichtbereich; die Bedienelemente müssen erreichbar bleiben.
control.both.check|Spiele dieselbe Sequenz mit Tastatur und Touch; beide Steuerungsarten müssen zum Ergebnis führen.
layout.portrait.label|Hochformat
layout.portrait.decide|Halte Spielfeld, HUD und Hauptsteuerung in einem schmalen Hochformat-Sichtbereich sichtbar.
layout.portrait.check|Schließe die relevante Spielsequenz im Hochformat ab, ohne Spiel- oder Bedienelemente abzuschneiden.
layout.landscape.label|Querformat
layout.landscape.decide|Passe Spielfeld und HUD in einen niedrigen Querformat-Sichtbereich ein und lasse Platz für die Steuerung.
layout.landscape.check|Schließe die relevante Spielsequenz im Querformat ab, ohne Spiel- oder Bedienelemente abzuschneiden.
layout.auto.label|Automatisch (Hoch- und Querformat)
layout.auto.decide|Plane beide Ausrichtungen und erhalte den aktuellen Spielzustand beim Drehen des Bildschirms.
layout.auto.check|Wechsle während des Spiels zwischen Hoch- und Querformat; Spielzustand und nutzbare Steuerung müssen erhalten bleiben.
genre.platformer.label|Jump ’n’ Run
genre.platformer.decide|Schlage bei Bedarf Bewegungs- und Landeregeln für den angeforderten Abschnitt vor; füge Sprünge nur hinzu, wenn sie zur Anfrage gehören.
genre.platformer.check|Prüfe Bewegung und Landung, sofern diese Mechaniken zum Umfang gehören; erhalte andere Steuerungen.
genre.top-down.label|Draufsicht
genre.top-down.decide|Schlage bei Bedarf Bewegungsachsen, Kartengrenzen und Rückmeldungen bei Interaktionen für den angeforderten Abschnitt vor.
genre.top-down.check|Wenn Bewegung oder Interaktion zum Umfang gehören, probiere eine erlaubte Route aus und prüfe die festgelegten Grenzen.
genre.puzzle.label|Rätselspiel
genre.puzzle.decide|Schlage bei Bedarf erlaubte Aktionen, Zustandsänderungen und Lösungsrückmeldungen für die angeforderten Regeln vor.
genre.puzzle.check|Wenn Rätselregeln zum Umfang gehören, probiere eine erlaubte Aktion aus und prüfe Zustand und Rückmeldung; teste einen Neustart nur, wenn er vorgesehen ist.
default.kind|Änderung im Umfang einer Funktion; wähle new-game für ein neues Startprojekt oder fix für einen Fehler.
default.controls|Tastatur und Touch; verwende --controls, wenn nur eine Eingabeart benötigt wird.
note|Offline-Entwurf zur Bearbeitung vor der Anfrage an den Agenten. Es wurden weder ein Modell noch Projektdateien verwendet.
tile.new|Verwende ein Kachelraster von {grid} px; wähle die Sprite-Größe unabhängig davon.
tile.existing|Verwende für betroffene Kacheln ein Raster von {grid} px; bestätige vor Änderungen das vorhandene Raster und erhalte die Größen anderer Sprites.
tile.check|Prüfe die betroffenen Kacheln anhand des {grid} px-Rasters: Ihre Kanten müssen im vorgesehenen Anzeigemaßstab lückenlos zusammenpassen.
canvas.decide|Schlage eine Zeichenfläche von {width} x {height} logischen Pixeln vor, nicht die Geräteauflösung. Plane gegebenenfalls scharfe Pixel-Art-Skalierung mit dem Nächster-Nachbar-Verfahren.
canvas.existing|Bestätige die bestehende Zeichenfläche, bevor du sie änderst.
canvas.aspect|Prüfe die abweichenden Seitenverhältnisse bei der gewählten Ausrichtung ({layout}); entscheide vor der Umsetzung, wie die Fläche eingepasst werden soll, statt eine Vorgabe stillschweigend zu ändern.
canvas.tile_remainder|Prüfe den Kachelausschnitt: Beim gewählten {tile_size} px-Raster verbleiben horizontal {horizontal} px und vertikal {vertical} px.
canvas.small_tile|Die Zeichenfläche ist auf mindestens einer Achse kleiner als eine Kachel.
canvas.partial_question|Sind angeschnittene Randkacheln beabsichtigt oder wird ein Ausschnitt mit ganzen Kacheln benötigt?
canvas.check|Prüfe bei den vorgeschlagenen {width} x {height} logischen Pixeln ein lesbares HUD und scharf ausgerichtete Pixel-Art-Skalierung unter Erhalt des vorgesehenen Seitenverhältnisses.
palette.decide|Schlage für die angeforderten Pixel-Art-Ressourcen eine Palette mit bis zu {size} deckenden Farben vor und behandle Transparenz separat.
palette.existing|Bestätige zuerst die vorhandene Palette und erhalte Grafiken außerhalb des Auftrags.
palette.check|Prüfe die relevanten Originalgrafiken auf höchstens {size} unterschiedliche deckende Farben und lesbaren Kontrast; zähle Transparenz und Skalierungsartefakte nicht mit.
md.title|Spieleentwicklungsplan — PixelForge
md.work_type|Art der Arbeit
md.controls|Steuerung
md.genre|Genre
md.layout|Ausrichtung
md.tile_size|Kachelgröße
md.logical_canvas|Logische Zeichenfläche
md.palette_budget|Palettenlimit
md.palette_value|Bis zu {size} deckende Farben
md.request|Auftrag
md.design|Entwurfsentscheidungen
md.acceptance|Abnahmecheckliste
md.defaults|Zu prüfende Standardwerte
label.kind.new-game|Neues Spiel
label.kind.feature|Neue Funktion
label.kind.fix|Korrektur
label.controls.keyboard|Tastatur
label.controls.touch|Touch
label.controls.both|Beide
section.core-loop|Zentrale Spielschleife
section.scene-flow|Szenenablauf
section.pixel-art|Pixel-Art
section.mechanic|Mechanik
section.compatibility|Kompatibilität
section.player-observation|Spielerbeobachtung
section.smallest-change|Minimale Änderung
section.viewport|Sichtbereich
section.tile-grid|Kachelraster
section.genre|Genre
section.logical-canvas|Logische Zeichenfläche
section.palette-budget|Palettenlimit
md.profile|Entwurfsprofil
profile.sprite-animation.label|Sprite-Animation
section.sprite-animation|Sprite-Animation
profile.sprite-animation.decide|Legen Sie für die angeforderten animierten Sprites Breite und Höhe jedes Einzelbilds in logischen Pixeln (unabhängig von Kachel- und Bildschirmgröße), das Layout des Sprite-Sheets oder Atlas und die Reihenfolge der Bildkennungen fest. Bestimmen Sie Animations-FPS oder Dauer pro Einzelbild, Schleifen- oder einmalige Wiedergabe sowie relevante Zustandsübergänge; verwenden Sie die verstrichene Spielzeit statt der Anzahl gerenderter Bilder. Lassen Sie unentschiedene Werte offen.
profile.sprite-animation.existing|Bestätigen Sie zuerst vorhandene Bildgeometrie, Animationsschlüssel und Zeitsteuerung; erhalten Sie nicht betroffene Grafiken und Animationszustände.
profile.sprite-animation.frames_check|Prüfen Sie die betroffenen Einzelbilder in der vorgesehenen Darstellungsgröße: logische Geometrie und Ausrichtung, korrekte Bildreihenfolge und kein unbeabsichtigtes Abschneiden oder visuelles Zittern. Halten Sie den Sprite-Ankerpunkt und die Kollisionsgrenzen über alle Posen hinweg stabil.
profile.sprite-animation.timing_check|Prüfen Sie die Wiedergabe mit den gewählten Animations-FPS oder Einzelbilddauern bei verschiedenen Renderraten; überprüfen Sie relevante Schleifen, einmalige Animationsenden und Übergänge ohne Zurücksetzen anderer Spielzustände. Prüfen Sie, dass eine gehaltene Eingabe die Wiedergabe nicht bei jeder Aktualisierung neu startet und eine unterbrochene einmalige Animation keine Abschlusseffekte auslöst.
profile.tilemap.label|Kachelkarte
section.tilemap|Kachelkarte
profile.tilemap.decide|Legen Sie für die angeforderte Kachelkarte die logische Kachelbreite und -höhe, den Gitterursprung, gegebenenfalls die Kartengrenzen in Kacheln, das relevante Tileset und die Kachelkennungen, die Aufgaben der Ebenen und die Zeichenreihenfolge fest. Bestimmen Sie begehbare und blockierte Zellen oder zulässige Kachelinteraktionen, ohne fremde Spielmechaniken hinzuzufügen. Gehört ein Import zum Auftrag, entscheiden Sie, wie Quellkacheln und -ebenen mit dem Spielgitter ausgerichtet werden. Lassen Sie unentschiedene Werte offen.
profile.tilemap.existing|Bestätigen Sie vor Änderungen das vorhandene Kartenformat, die Kachelkennungen, den Gitterursprung, die Ebenenreihenfolge und die Kollisionsregeln; erhalten Sie nicht betroffene Ebenen und Kartendaten.
profile.tilemap.grid_check|Prüfen Sie in der vorgesehenen Darstellungsgröße benachbarte Kachelkanten, Ebenenausrichtung, korrekte Kachelkennungen und das Fehlen unbeabsichtigter Lücken oder Versätze. Überprüfen Sie beim Import die Ausrichtung mit Quellgitter und Ebenenaufgaben.
profile.tilemap.collision_check|Testen Sie bei betroffener Bewegung oder Kachelinteraktion erlaubte und blockierte Zellen sowie die relevante Kartengrenze; stellen Sie sicher, dass dekorative Ebenen keine unbeabsichtigten Kollisionen verursachen.
profile.scene-flow.label|Szenenablauf und Lebenszyklus
section.scene-lifecycle|Szenenlebenszyklus
profile.scene-flow.decide|Benennen Sie die Rollen und Schlüssel der angeforderten Szenen (Menü, Spiel, Pause oder Ergebnis nur, wenn sie zum Auftrag gehören). Legen Sie Eintritts- und Austrittsauslöser, Übergänge und die Zustandsverantwortung der Szenen oder einer gemeinsamen Sitzung fest; entscheiden Sie, wie Eingabehandler verbunden und entfernt werden. Bestimmen Sie, welcher Rundenzustand bei Übergängen oder Neustart zurückgesetzt wird und welcher Sitzungszustand erhalten bleibt. Planen Sie Pause und Fortsetzung nur, wenn unterstützt, einschließlich Zeitverhalten und gehaltener Eingaben. Lassen Sie unentschiedene Szenen und Zustandswerte offen.
profile.scene-flow.existing|Bestätigen Sie vor Änderungen die vorhandenen Szenenschlüssel, Lebenszykluspunkte, Übergänge und Zustandsverantwortung; erhalten Sie nicht betroffene Szenen, Ressourcen und Steuerungen.
profile.scene-flow.transition_check|Führen Sie jeden genehmigten Eintritts- und Austrittsauslöser und Übergang aus; prüfen Sie, dass die vorgesehene Szene Eingaben empfängt und keine unbeabsichtigt überlappenden Szenen oder doppelten Eingabehandler vorhanden sind.
profile.scene-flow.state_check|Überprüfen Sie bei relevanten Übergängen, Neustart und Fortsetzung, welcher Rundenzustand zurückgesetzt wird und welcher Sitzungszustand erhalten bleibt; prüfen Sie hängende Eingaben und unbeabsichtigten Verlust oder Duplizieren anderer Spielzustände.
profile.input-accessibility.label|Eingabe und Barrierefreiheit
section.input-accessibility|Eingabe und Barrierefreiheit
profile.input-accessibility.decide|Plane für die ausgewählten Eingabemodi die Aktionsbelegungen (Tastatur oder Touch gemäß Auswahl; Gamepad nur auf ausdrücklichen Wunsch), löse Belegungskonflikte und unterscheide einmaliges Drücken, gehaltene und relevante gleichzeitige Aktionen. Lege gegebenenfalls das Verhalten beim Loslassen, Abbrechen, Fokusverlust und Fortsetzen fest. Wähle für betroffene Bedienelemente Größen und Abstände der Touch-Ziele, wenn Touch vorgesehen ist, bei vorgesehener Skalierung lesbare Beschriftungen oder erkennbare Symbole, gegebenenfalls sichtbaren Fokus und aussagekräftige Rückmeldung, die nicht allein auf Farbe beruht. Lass noch nicht entschiedene Werte offen.
profile.input-accessibility.existing|Bestätige zuerst vorhandene Belegungen, die Verarbeitung des Eingabezustands, das Layout der Bedienelemente und die Rückmeldungen; erhalte nicht betroffene Bedienelemente und die visuelle Anordnung.
profile.input-accessibility.binding_check|Erprobe jede freigegebene Belegung, relevante gleichzeitige Aktionen und den Wechsel der Eingabemodi, sofern unterstützt; prüfe gegebenenfalls Drücken, Halten, Loslassen, Abbrechen, Fokusverlust und Fortsetzen ohne doppelte Aktionen oder hängende Eingaben.
profile.input-accessibility.usability_check|Prüfe im kleinsten vorgesehenen Ansichtsbereich und bei gewählter Skalierung erkennbare Beschriftungen oder Symbole der relevanten Bedienelemente, lesbare Rückmeldung nicht allein durch Farbe, gegebenenfalls sichtbaren Fokus, erreichbare und getrennte Touch-Ziele im vorgesehenen Umfang sowie nicht abgeschnittene Aktionen. Bestätige Geräte- und Hilfstechnologieprüfungen erst nach ihrer Durchführung.
"""),
    "pt": _catalog("""
step.new-game.core-loop|Escolha uma ação repetida do jogador, seu objetivo e a resposta imediata do jogo.
step.new-game.scene-flow|Defina como o jogador inicia esse trecho jogável, vence ou perde e recomeça.
step.new-game.pixel-art|Proponha uma escala de sprites ou blocos, uma paleta pequena e recursos originais ou locais.
step.feature.mechanic|Defina a entrada, a mudança de estado do jogo, a resposta ao jogador e os casos de limite.
step.feature.compatibility|Identifique a cena, o ciclo principal do jogo e os controles existentes que a funcionalidade precisa preservar.
step.feature.pixel-art|Mantenha a escala dos sprites e a paleta existentes. Liste os novos recursos locais necessários.
step.fix.player-observation|Descreva o que o jogador faz, o que acontece e o que deveria acontecer.
step.fix.smallest-change|Identifique a regra, a cena ou o canal de resposta do jogo que precisa ser corrigido.
step.fix.pixel-art|Preserve os recursos e a escala visual existentes, a menos que o defeito informado exija uma correção.
check.new-game.first|Complete um ciclo do início ao resultado e observe a pontuação ou a resposta prevista.
check.new-game.second|Reinicie após o resultado e confirme que a nova partida começa em seu estado inicial.
check.feature.first|Acione a funcionalidade e observe a mudança de estado e a resposta planejadas.
check.feature.second|Repita a sequência relevante do jogo existente e confirme que continua funcionando.
check.fix.first|Repita o cenário original do jogo e observe o estado esperado.
check.fix.second|Verifique uma ação normal próxima para confirmar que ela continua funcionando.
control.keyboard.check|Jogue a sequência relevante usando o teclado e verifique se a entrada termina ao soltar a tecla.
control.touch.check|Jogue a sequência relevante em uma tela sensível ao toque de pouca altura; os controles devem permanecer acessíveis.
control.both.check|Jogue a mesma sequência com teclado e toque; os dois modos de controle devem chegar ao resultado.
layout.portrait.label|Retrato
layout.portrait.decide|Mantenha a área do jogo, o HUD e os controles principais visíveis em uma tela estreita no modo retrato.
layout.portrait.check|Complete a sequência relevante no modo retrato sem cortar elementos do jogo ou dos controles.
layout.landscape.label|Paisagem
layout.landscape.decide|Ajuste a área do jogo e o HUD a uma tela paisagem de pouca altura, deixando espaço para os controles.
layout.landscape.check|Complete a sequência relevante no modo paisagem sem cortar elementos do jogo ou dos controles.
layout.auto.label|Automática (retrato e paisagem)
layout.auto.decide|Planeje ambas as orientações e preserve o estado atual do jogo caso a tela gire.
layout.auto.check|Alterne entre retrato e paisagem durante a partida; o estado do jogo e os controles utilizáveis devem ser preservados.
genre.platformer.label|Jogo de plataformas
genre.platformer.decide|Se for relevante, proponha regras de deslocamento e aterrissagem para o trecho solicitado; não adicione pulos se não fizerem parte do pedido.
genre.platformer.check|Verifique o deslocamento e a aterrissagem se essas mecânicas estiverem no escopo; preserve os controles não relacionados.
genre.top-down.label|Visão superior
genre.top-down.decide|Se for relevante, proponha os eixos de movimento, limites do mapa e respostas às interações para o trecho solicitado.
genre.top-down.check|Se o movimento ou a interação estiver no escopo, experimente uma rota permitida e verifique os limites definidos.
genre.puzzle.label|Quebra-cabeça
genre.puzzle.decide|Se for relevante, proponha ações válidas, mudanças de estado e respostas à resolução para as regras solicitadas.
genre.puzzle.check|Se as regras do quebra-cabeça estiverem no escopo, tente uma ação válida e verifique o estado e a resposta; teste a reinicialização apenas se especificada.
default.kind|Alteração do tamanho de uma funcionalidade; escolha new-game para um novo projeto inicial ou fix para um erro.
default.controls|Teclado e toque; use --controls se apenas um modo de entrada estiver no escopo.
note|Rascunho offline para editar antes de consultar o agente. Nenhum modelo ou arquivo do projeto foi usado.
tile.new|Use uma grade de blocos de {grid} px; escolha os tamanhos dos sprites separadamente.
tile.existing|Use uma grade de {grid} px para os blocos afetados; confirme a grade existente antes de alterá-la e preserve as dimensões dos demais sprites.
tile.check|Verifique os blocos afetados na grade de {grid} px: as bordas devem se unir sem espaços na escala de exibição prevista.
canvas.decide|Proponha uma área de renderização de {width} x {height} pixels lógicos, não a resolução do dispositivo. Planeje um dimensionamento nítido da arte em pixels por vizinho mais próximo quando adequado.
canvas.existing|Confirme a área de renderização existente antes de alterá-la.
canvas.aspect|Revise a incompatibilidade de proporções com a orientação escolhida ({layout}); decida como encaixar antes de implementar, sem mudar nenhuma preferência silenciosamente.
canvas.tile_remainder|Revise o enquadramento da grade: sobram {horizontal} px na horizontal e {vertical} px na vertical na grade escolhida de {tile_size} px.
canvas.small_tile|A área de renderização é menor que um bloco em pelo menos um eixo.
canvas.partial_question|Os blocos parciais nas bordas são intencionais ou é necessário um enquadramento com blocos completos?
canvas.check|Nos {width} x {height} pixels lógicos propostos, confira a legibilidade do HUD e o dimensionamento nítido e alinhado da arte em pixels, preservando a proporção desejada.
palette.decide|Proponha um limite de paleta de até {size} cores opacas para os recursos de arte em pixels solicitados, tratando a transparência separadamente.
palette.existing|Primeiro confirme a paleta existente e preserve a arte que não faz parte do pedido.
palette.check|Revise a arte original relevante para verificar no máximo {size} cores opacas distintas e contraste legível; exclua a transparência e os artefatos de dimensionamento da contagem.
md.title|Plano de desenvolvimento de jogo — PixelForge
md.work_type|Tipo de trabalho
md.controls|Controles
md.genre|Gênero
md.layout|Orientação
md.tile_size|Tamanho do bloco
md.logical_canvas|Área lógica de renderização
md.palette_budget|Limite da paleta
md.palette_value|Até {size} cores opacas
md.request|Pedido
md.design|Decisões de design
md.acceptance|Lista de verificação de aceitação
md.defaults|Padrões a revisar
label.kind.new-game|Novo jogo
label.kind.feature|Nova funcionalidade
label.kind.fix|Correção
label.controls.keyboard|Teclado
label.controls.touch|Toque
label.controls.both|Ambos
section.core-loop|Ciclo principal do jogo
section.scene-flow|Fluxo de cenas
section.pixel-art|Arte em pixels
section.mechanic|Mecânica
section.compatibility|Compatibilidade
section.player-observation|Observação do jogador
section.smallest-change|Menor alteração
section.viewport|Área visível
section.tile-grid|Grade de blocos
section.genre|Gênero
section.logical-canvas|Área lógica de renderização
section.palette-budget|Limite da paleta
md.profile|Perfil de projeto
profile.sprite-animation.label|Animação de sprites
section.sprite-animation|Animação de sprites
profile.sprite-animation.decide|Para os sprites animados solicitados, indique a largura e a altura de cada quadro em pixels lógicos (independentes do tamanho dos blocos e da tela), a disposição da folha de sprites ou atlas e a ordem dos identificadores dos quadros. Decida os FPS da animação ou a duração de cada quadro, a reprodução em loop ou uma única vez e as transições de estado relevantes; use o tempo de jogo decorrido, não o número de quadros renderizados. Deixe em aberto os valores ainda não decididos.
profile.sprite-animation.existing|Confirme primeiro a geometria dos quadros, as chaves de animação e os tempos existentes; preserve a arte e os estados de animação não relacionados à alteração.
profile.sprite-animation.frames_check|Verifique os quadros afetados no tamanho de visualização previsto: geometria lógica e alinhamento, ordem correta dos quadros e ausência de recortes ou tremores visuais indesejados. Mantenha estáveis o ponto de ancoragem do sprite e os limites de colisão entre poses.
profile.sprite-animation.timing_check|Verifique a reprodução com os FPS de animação ou as durações por quadro escolhidos a diferentes frequências de renderização; confirme cada loop, término de reprodução única e transição relevantes sem reiniciar outros estados do jogo. Verifique se a entrada mantida não reinicia a animação a cada atualização e se a reprodução única interrompida não dispara efeitos de conclusão.
profile.tilemap.label|Mapa de blocos
section.tilemap|Mapa de blocos
profile.tilemap.decide|Para o mapa de blocos solicitado, defina a largura e a altura lógicas do bloco, a origem da grade, os limites do mapa em blocos quando aplicável, o conjunto de blocos e seus identificadores relevantes, a função das camadas e a ordem de renderização. Identifique as células transitáveis e bloqueadas ou as interações permitidas com blocos sem adicionar mecânicas não relacionadas. Se a importação estiver no escopo, decida como os blocos e camadas de origem se alinham à grade do jogo. Deixe em aberto os valores ainda não decididos.
profile.tilemap.existing|Antes de alterar, confirme o formato do mapa existente, os identificadores de blocos, a origem da grade, a ordem das camadas e as regras de colisão; preserve camadas e dados do mapa não relacionados à alteração.
profile.tilemap.grid_check|No tamanho de visualização previsto, verifique bordas de blocos adjacentes, alinhamento das camadas, identificadores corretos e ausência de lacunas ou deslocamentos indesejados. Na importação, verifique o alinhamento com a grade e as funções das camadas de origem.
profile.tilemap.collision_check|Para o movimento ou interações com blocos no escopo, teste células permitidas e bloqueadas e o limite relevante do mapa; assegure que camadas decorativas não introduzam colisões indesejadas.
profile.scene-flow.label|Fluxo e ciclo de vida das cenas
section.scene-lifecycle|Ciclo de vida das cenas
profile.scene-flow.decide|Nomeie as funções e chaves das cenas solicitadas (menu, jogo, pausa ou resultado somente se estiverem no escopo). Especifique os gatilhos de entrada e saída, as transições e quem possui o estado, a cena ou a sessão compartilhada; decida como os manipuladores de entrada são conectados e liberados. Determine qual estado da rodada é reiniciado e qual estado da sessão é preservado durante transições ou reinício. Planeje pausa e retomada somente se forem suportadas, incluindo o comportamento do tempo e de entradas mantidas. Deixe em aberto as cenas e os valores de estado ainda não decididos.
profile.scene-flow.existing|Antes de alterar, confirme as chaves de cenas existentes, os pontos do ciclo de vida, as transições e a responsabilidade pelo estado; preserve as cenas, recursos e controles não relacionados à alteração.
profile.scene-flow.transition_check|Execute cada gatilho de entrada, saída e transição aprovado; verifique se a cena prevista recebe a entrada e se não há sobreposição indesejada de cenas ou manipuladores de entrada duplicados.
profile.scene-flow.state_check|Nas transições, reinícios e retomadas pertinentes, verifique qual estado da rodada é reiniciado e qual estado da sessão é preservado; confira se não há entradas travadas ou perda ou duplicação indesejada de outros estados.
profile.input-accessibility.label|Controles e acessibilidade
section.input-accessibility|Controles e acessibilidade
profile.input-accessibility.decide|Para os modos de entrada selecionados, planeje o mapeamento de ações (teclado ou toque conforme a seleção; gamepad somente se explicitamente solicitado), resolva conflitos de mapeamento e diferencie toques únicos, ações mantidas e ações simultâneas relevantes. Defina o comportamento ao soltar, cancelar, perder o foco e retomar quando aplicável. Para os controles em questão, escolha tamanhos e espaçamentos das áreas de toque se o toque estiver no escopo, rótulos legíveis ou ícones reconhecíveis na escala prevista, foco visível quando pertinente e retorno significativo que não dependa somente da cor. Deixe em aberto os valores ainda não decididos.
profile.input-accessibility.existing|Confirme primeiro os mapeamentos, o processamento do estado de entrada, a disposição dos controles e o retorno existentes; preserve os controles e a disposição visual não relacionados à alteração.
profile.input-accessibility.binding_check|Experimente cada mapeamento aprovado, ações simultâneas relevantes e a troca de modos quando suportada; verifique pressionar, manter, soltar, cancelar, perder o foco e retomar quando aplicável, sem ações duplicadas ou entradas travadas.
profile.input-accessibility.usability_check|Na menor área de visualização prevista e escala escolhida, verifique os rótulos ou ícones reconhecíveis dos controles relevantes, o retorno legível que não dependa somente da cor, o foco visível quando pertinente, áreas de toque alcançáveis e separadas quando no escopo e nenhuma ação cortada. Não considere confirmados os testes de dispositivos e tecnologias assistivas antes de realizá-los.
"""),
}

# Keep each surface's available locales independent; every brief locale has a full catalog.
_CATALOGS.update({code: _catalog(source) for code, source in ADDITIONAL_CATALOG_SOURCES.items()})

for _code, _source in UNDECIDED_CATALOG_SOURCES.items():
    _extra = _catalog(_source)
    if _CATALOGS[_code].keys() & _extra.keys():
        raise ValueError("Neutral brief catalog must not replace existing messages.")
    _CATALOGS[_code].update(_extra)

# These catalogs include the neutral decisions and all profiles, so they
# extend only the brief surface, independently of other localized commands.
for _code, _source in ASIA_CATALOG_SOURCES.items():
    if _code in _CATALOGS:
        raise ValueError("Brief locale must not replace an existing catalog.")
    _CATALOGS[_code] = _catalog(_source)

# Add only opt-in provenance text; never override existing brief wording.
if ASSET_CATALOG_SOURCES.keys() != _CATALOGS.keys():
    raise ValueError("Asset source catalog must cover every brief locale.")
for _code, _source in ASSET_CATALOG_SOURCES.items():
    _extra = _catalog(_source)
    if _CATALOGS[_code].keys() & _extra.keys():
        raise ValueError("Asset source catalog must not replace existing messages.")
    _CATALOGS[_code].update(_extra)

# The camera profile only adds localized planning questions and checks.
if CAMERA_CATALOG_SOURCES.keys() != _CATALOGS.keys():
    raise ValueError("Camera profile catalog must cover every brief locale.")
for _code, _source in CAMERA_CATALOG_SOURCES.items():
    _extra = _catalog(_source)
    if _CATALOGS[_code].keys() & _extra.keys():
        raise ValueError("Camera profile catalog must not replace existing messages.")
    _CATALOGS[_code].update(_extra)

BRIEF_LANGUAGES = tuple(_CATALOGS)


def brief_text(language: str, key: str, **values: object) -> str:
    return _CATALOGS[language][key].format(**values)
