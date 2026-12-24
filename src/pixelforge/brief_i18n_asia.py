"""Complete offline brief message catalogs: Simplified Chinese, Hindi and Japanese."""

ASIA_CATALOG_SOURCES = {
    "zh": """
step.new-game.core-loop|选择一个重复的玩家操作，明确目标和即时反馈。
step.new-game.scene-flow|明确玩家如何开始、获胜或失败，以及如何重新开始这一可玩片段。
step.new-game.pixel-art|提出精灵或图块的比例、小型调色板，以及原创或本地素材。
step.feature.mechanic|明确输入、游戏状态变化、玩家反馈和边界情况。
step.feature.compatibility|明确该功能必须保留的现有场景、核心循环和操作方式。
step.feature.pixel-art|保留现有精灵比例和调色板，列出所需的新本地素材。
step.fix.player-observation|说明玩家做了什么、实际发生了什么，以及预期发生什么。
step.fix.smallest-change|找出需要修正的单一游戏规则、场景或反馈渠道。
step.fix.pixel-art|除非报告的问题需要修复，否则保留现有素材和视觉比例。
check.new-game.first|完成一次从开始到结果的循环，观察预期的分数或游戏反馈。
check.new-game.second|从结果界面重新开始，验证新一轮恢复到初始状态。
check.feature.first|触发该功能，观察计划的状态变化和反馈。
check.feature.second|重复相关的现有游戏流程，验证其仍正常工作。
check.fix.first|重现原来的游戏情景，观察预期的游戏状态。
check.fix.second|检查相邻的一项正常操作，确认其行为仍然正常。
control.keyboard.check|使用键盘完成相关流程，检查释放按键后输入正常结束。
control.touch.check|在较短的触摸视口中完成相关流程；操作控件必须仍可触及。
control.both.check|分别使用键盘和触摸完成同一流程；每种操作方式都应达到结果。
layout.portrait.label|竖屏
layout.portrait.decide|在狭窄竖屏视口内保持游戏区域、HUD 和主要控件可见。
layout.portrait.check|在竖屏下完成相关游戏流程，确保游戏元素和控件没有被裁切。
layout.landscape.label|横屏
layout.landscape.decide|让游戏区域和 HUD 适配高度较小的横屏视口，并为控件留出空间。
layout.landscape.check|在横屏下完成相关游戏流程，确保游戏元素和控件没有被裁切。
layout.auto.label|自动（竖屏和横屏）
layout.auto.decide|规划两种屏幕方向，视口旋转时保留当前游戏状态。
layout.auto.check|在游戏过程中切换竖屏和横屏；游戏状态和可用控件必须保留。
genre.platformer.label|平台游戏
genre.platformer.decide|如果相关，为请求的可玩片段提出移动和落地规则；除非请求包含跳跃，否则不要加入跳跃。
genre.platformer.check|检查范围内的移动和落地机制；保留无关控件。
genre.top-down.label|俯视游戏
genre.top-down.decide|如果相关，为请求的可玩片段提出移动轴、地图边界和交互反馈。
genre.top-down.check|针对范围内的移动或交互，尝试一条允许的路线并检查已声明的边界。
genre.puzzle.label|解谜游戏
genre.puzzle.decide|如果相关，为请求的规则提出合法操作、状态变化和解谜成功反馈。
genre.puzzle.check|如果解谜规则在范围内，尝试一个合法操作并检查状态和反馈；仅在明确要求时测试重置。
default.kind|按功能级改动处理；完整新项目选择 new-game，缺陷修复选择 fix。
default.controls|键盘和触摸；如果范围内只有一种输入方式，请设置 --controls。
note|这是向智能体提问前可编辑的离线草稿。未使用模型或项目文件。
tile.new|使用 {grid} 像素的图块网格；独立选择精灵尺寸。
tile.existing|受影响的图块素材使用 {grid} 像素网格；更改前确认现有网格，并保留无关精灵的尺寸。
tile.check|按 {grid} 像素网格检查受影响的图块素材：在目标显示比例下，图块边缘对齐且无间隙。
canvas.decide|提出 {width} x {height} 逻辑像素的画布，而不是设备分辨率。在合适情况下规划最近邻采样，以保持像素画清晰。
canvas.existing|更改前确认现有画布。
canvas.aspect|检查与所选{layout}布局的宽高比冲突；在实现前确定如何适配，而不是默默更改任一选项。
canvas.tile_remainder|检查图块网格的取景：选定 {tile_size} 像素网格下，水平方向余 {horizontal} 像素，垂直方向余 {vertical} 像素。
canvas.small_tile|画布至少有一个轴小于一个图块。
canvas.partial_question|边缘的不完整图块是有意设计，还是需要完整图块取景？
canvas.check|在提出的 {width} x {height} 逻辑像素下，检查 HUD 可读性、像素画清晰对齐以及目标宽高比。
palette.decide|为请求的像素画素材提出最多 {size} 种不透明颜色的调色板预算，透明度单独处理。
palette.existing|先确认现有调色板，并保留无关美术素材。
palette.check|检查相关源美术素材，确保不透明颜色不超过 {size} 种，且对比度便于阅读；不计透明度和显示缩放产生的颜色。
md.title|PixelForge 游戏开发简报
md.work_type|工作类型
md.controls|操作方式
md.genre|游戏类型
md.layout|布局
md.tile_size|图块尺寸
md.logical_canvas|逻辑画布
md.palette_budget|调色板预算
md.palette_value|最多 {size} 种不透明颜色
md.request|请求
md.design|设计决策
md.acceptance|验收清单
md.defaults|待确认的默认值
label.kind.new-game|新游戏
label.kind.feature|新增功能
label.kind.fix|修复
label.controls.keyboard|键盘
label.controls.touch|触摸
label.controls.both|两者
section.core-loop|核心循环
section.scene-flow|场景流程
section.pixel-art|像素画
section.mechanic|游戏机制
section.compatibility|兼容性
section.player-observation|玩家观察
section.smallest-change|最小改动
section.viewport|视口
section.tile-grid|图块网格
section.genre|游戏类型
section.logical-canvas|逻辑画布
section.palette-budget|调色板预算
md.profile|设计专题
profile.sprite-animation.label|精灵动画
section.sprite-animation|精灵动画
profile.sprite-animation.decide|针对请求的动画精灵，明确逻辑像素的帧宽高（独立于图块和显示尺寸）、精灵图集布局和有序帧标识。确定动画 FPS 或每帧时长、循环或单次播放，以及相关状态转换；使用经过的游戏时间，而非渲染帧计数。未决定的值保持开放。
profile.sprite-animation.existing|先确认现有帧几何、动画键和时序；保留无关美术素材和动画状态。
profile.sprite-animation.frames_check|在目标视口尺寸下检查受影响的帧：逻辑帧几何与对齐、正确帧顺序，以及无意外裁切或视觉抖动。
profile.sprite-animation.timing_check|在不同渲染速率下按选定的动画 FPS 或每帧时长检查播放；验证每个相关的循环、单次播放结束和转换，不重置无关游戏状态。
profile.tilemap.label|图块地图
section.tilemap|图块地图
profile.tilemap.decide|针对请求的图块地图，明确逻辑图块宽高、网格原点、适用时以图块计量的地图边界、相关图块集和图块 ID，以及各层的作用和绘制顺序。在不添加无关机制的情况下，确定可通行和阻挡的单元格或允许的图块交互。如果导入属于范围，决定源图块和图层如何与运行时网格对齐。未决定的值保持开放。
profile.tilemap.existing|更改前确认现有地图格式、图块集 ID、网格原点、图层顺序和碰撞规则；保留无关图层和地图数据。
profile.tilemap.grid_check|在目标视口下检查相邻图块边缘、图层对齐、正确的图块集 ID，以及无意外间隙或偏移。导入时验证源网格和图层作用的对齐。
profile.tilemap.collision_check|针对范围内的移动或图块交互，测试允许与阻挡的单元格以及适用的地图边界；确保装饰层不会引入意外碰撞。
profile.scene-flow.label|场景流程与生命周期
section.scene-lifecycle|场景生命周期
profile.scene-flow.decide|明确请求的场景作用与键（菜单、游戏、暂停或结果仅在范围内时）。指定进入退出触发条件、转换，以及由场景或共享会话管理的状态；决定输入处理器如何绑定和释放。确定转换或重启时哪些局内状态重置、哪些会话状态保留。仅在受支持时规划暂停和恢复，包括时间与持续输入行为。未确定的场景和状态值保持开放。
profile.scene-flow.existing|改动前确认现有场景键、生命周期钩子、转换和状态归属；保留无关场景、素材和控件。
profile.scene-flow.transition_check|执行每个已批准的进入退出触发条件和转换；检查目标场景接收输入，且无意外重叠场景或重复输入处理器。
profile.scene-flow.state_check|针对相关转换、重启和恢复，验证哪些局内状态重置、哪些会话状态保留；检查残留输入及无关状态的意外丢失或重复。
profile.input-accessibility.label|输入与无障碍
section.input-accessibility|输入与无障碍
profile.input-accessibility.decide|为所选输入方式规划操作绑定（按选择使用键盘或触摸；仅明确请求时考虑手柄），解决绑定冲突，区分单次按下、持续操作及相关同时操作。适用时定义释放、取消、失去焦点及恢复行为。为范围内的控件选择触摸目标尺寸和间距（如包含触摸）、目标比例下可读标签或易识别图标、适用时可见焦点，以及不只依赖颜色的有意义反馈。未确定的值保持开放。
profile.input-accessibility.existing|先确认现有绑定、输入状态处理、控件布局和反馈；保留无关控件与视觉布局。
profile.input-accessibility.binding_check|尝试每个已批准的绑定、相关同时操作以及受支持的模式切换；适用时检查按下、保持、释放、取消、焦点丢失和恢复，无重复操作或卡住的输入。
profile.input-accessibility.usability_check|在最小目标视口和选定显示比例下，检查相关控件具有易识别标签或图标、可读且不只依赖颜色的反馈、适用时可见焦点、范围内可触及且相互分离的触摸目标，以及无被裁切的操作。在实际测试前，不确认设备和辅助技术检查。
step.undecided.work-scope|这是新游戏、现有游戏的新增功能，还是缺陷修复？确定工作计划前请确认。
step.undecided.player-goal|玩家在请求的游戏部分应该做什么、观察什么或达到什么目标？其他机制保持开放。
step.undecided.constraints|哪些视觉比例、规则、素材或现有行为必须保持不变？确认实际要求，并保留未知值。
check.undecided.first|实现前与请求者确认工作类型及其边界。
check.undecided.second|就具体的玩家操作和可观察的预期结果达成一致；之后按已批准的范围测试。
control.undecided.decide|哪种输入方式在范围内：键盘、触摸、两者，还是其他明确请求的方式？确认前不要确定绑定和设备支持。
control.undecided.check|确认预期输入方式并约定验收测试；实际测试前不要宣称支持输入方式或设备。
label.kind.undecided|尚未决定
label.controls.undecided|尚未决定
section.work-scope|工作范围
section.player-goal|玩家目标
section.constraints|约束条件
section.input-choice|输入方式选择
scope.existing_only|如果这是现有游戏：
tile.confirm_existing|更改前确认现有图块网格，并保留无关精灵的尺寸。
""",
    "hi": """
step.new-game.core-loop|खिलाड़ी की एक दोहराई जाने वाली क्रिया, उसका लक्ष्य और तुरंत मिलने वाली प्रतिक्रिया चुनें।
step.new-game.scene-flow|तय करें कि खिलाड़ी इस खेलने योग्य हिस्से को कैसे शुरू करता है, जीतता या हारता है और फिर शुरू करता है।
step.new-game.pixel-art|स्प्राइट या टाइल का पैमाना, छोटी रंग-पैलेट और मौलिक या स्थानीय एसेट प्रस्तावित करें।
step.feature.mechanic|इनपुट, गेम की स्थिति में बदलाव, खिलाड़ी को मिलने वाली प्रतिक्रिया और सीमांत स्थितियाँ तय करें।
step.feature.compatibility|मौजूदा सीन, मुख्य गेमप्ले चक्र और नियंत्रण बताएँ जिन्हें फ़ीचर को बनाए रखना है।
step.feature.pixel-art|मौजूदा स्प्राइट का पैमाना और रंग-पैलेट बनाए रखें। आवश्यक नए स्थानीय एसेट सूचीबद्ध करें।
step.fix.player-observation|बताएँ कि खिलाड़ी क्या करता है, वास्तव में क्या होता है और क्या होना चाहिए।
step.fix.smallest-change|ठीक करने योग्य एक गेम नियम, सीन या प्रतिक्रिया माध्यम पहचानें।
step.fix.pixel-art|मौजूदा एसेट और दृश्य पैमाना बनाए रखें, जब तक रिपोर्ट की गई त्रुटि को ठीक करने के लिए बदलाव आवश्यक न हो।
check.new-game.first|शुरुआत से परिणाम तक एक चक्र पूरा करें और अपेक्षित स्कोर या गेम प्रतिक्रिया देखें।
check.new-game.second|परिणाम से दोबारा शुरू करें और जाँचें कि नया दौर अपनी शुरुआती स्थिति से आरंभ होता है।
check.feature.first|फ़ीचर सक्रिय करें और नियोजित स्थिति परिवर्तन व प्रतिक्रिया देखें।
check.feature.second|संबंधित मौजूदा खेल क्रम दोहराएँ और जाँचें कि वह अभी भी काम करता है।
check.fix.first|मूल गेम परिस्थिति दोहराएँ और अपेक्षित गेम स्थिति देखें।
check.fix.second|पास की एक सामान्य क्रिया जाँचें ताकि पुष्टि हो कि उसका व्यवहार अभी भी सही है।
control.keyboard.check|कीबोर्ड से संबंधित खेल क्रम पूरा करें और जाँचें कि कुंजी छोड़ने पर इनपुट सही ढंग से समाप्त हो।
control.touch.check|कम ऊँचाई वाले टच व्यूपोर्ट पर संबंधित खेल क्रम पूरा करें; नियंत्रण पहुँच के भीतर रहने चाहिए।
control.both.check|कीबोर्ड और टच से वही क्रम अलग-अलग पूरा करें; हर नियंत्रण विधि परिणाम तक पहुँचे।
layout.portrait.label|पोर्ट्रेट
layout.portrait.decide|संकरे पोर्ट्रेट व्यूपोर्ट में खेल क्षेत्र, HUD और मुख्य नियंत्रण दिखाई देते रहें।
layout.portrait.check|पोर्ट्रेट में संबंधित खेल क्रम पूरा करें और देखें कि खेल के भाग या नियंत्रण कटे न हों।
layout.landscape.label|लैंडस्केप
layout.landscape.decide|कम ऊँचाई वाले लैंडस्केप व्यूपोर्ट में खेल क्षेत्र और HUD समायोजित करें, नियंत्रण के लिए जगह छोड़ें।
layout.landscape.check|लैंडस्केप में संबंधित खेल क्रम पूरा करें और देखें कि खेल के भाग या नियंत्रण कटे न हों।
layout.auto.label|स्वचालित (पोर्ट्रेट और लैंडस्केप)
layout.auto.decide|दोनों अभिविन्यासों की योजना बनाएँ और व्यूपोर्ट घूमने पर वर्तमान गेम स्थिति बनाए रखें।
layout.auto.check|खेलते-खेलते पोर्ट्रेट और लैंडस्केप के बीच बदलें; गेम स्थिति और उपयोगी नियंत्रण बने रहने चाहिए।
genre.platformer.label|प्लैटफ़ॉर्मर
genre.platformer.decide|यदि प्रासंगिक हो, अनुरोधित हिस्से के लिए आगे बढ़ने और उतरने के नियम प्रस्तावित करें; छलाँग तभी जोड़ें जब वह अनुरोध का हिस्सा हो।
genre.platformer.check|जहाँ आगे बढ़ने और उतरने की यांत्रिकी कार्यक्षेत्र में हो, उन्हें जाँचें; असंबंधित नियंत्रण बनाए रखें।
genre.top-down.label|ऊपर से दिखने वाला गेम
genre.top-down.decide|यदि प्रासंगिक हो, अनुरोधित हिस्से के लिए गति की दिशाएँ, नक्शे की सीमाएँ और अंतःक्रिया की प्रतिक्रिया प्रस्तावित करें।
genre.top-down.check|कार्यक्षेत्र में आने वाली गति या अंतःक्रिया के लिए अनुमत मार्ग आज़माएँ और तय सीमाएँ जाँचें।
genre.puzzle.label|पहेली
genre.puzzle.decide|यदि प्रासंगिक हो, अनुरोधित नियमों के अंतर्गत मान्य क्रियाएँ, स्थिति परिवर्तन और पहेली हल होने की प्रतिक्रिया प्रस्तावित करें।
genre.puzzle.check|यदि पहेली के नियम कार्यक्षेत्र में हों, एक मान्य क्रिया आज़माएँ और स्थिति व प्रतिक्रिया जाँचें; रीसेट केवल तभी जाँचें जब स्पष्ट रूप से माँगा गया हो।
default.kind|फ़ीचर के स्तर का बदलाव; पूरा नया शुरुआती गेम चाहिए तो new-game चुनें, त्रुटि के लिए fix चुनें।
default.controls|कीबोर्ड और टच; केवल एक इनपुट विधि चाहिए तो --controls सेट करें।
note|एजेंट से पूछने से पहले संपादित करने के लिए ऑफ़लाइन मसौदा। किसी मॉडल या प्रोजेक्ट फ़ाइल का उपयोग नहीं हुआ।
tile.new|{grid} px की टाइल ग्रिड इस्तेमाल करें; स्प्राइट का आकार अलग से तय करें।
tile.existing|प्रभावित टाइल एसेट के लिए {grid} px ग्रिड रखें; बदलाव से पहले मौजूदा ग्रिड की पुष्टि करें और असंबंधित स्प्राइट के आयाम बनाए रखें।
tile.check|प्रभावित टाइल एसेट को {grid} px ग्रिड के अनुसार जाँचें: इच्छित प्रदर्शन पैमाने पर टाइल के किनारे बिना अंतर के संरेखित हों।
canvas.decide|डिवाइस के रिज़ॉल्यूशन के बजाय {width} x {height} लॉजिकल पिक्सेल का कैनवास प्रस्तावित करें। जहाँ उचित हो, नियरेस्ट-नेबर सैम्पलिंग से साफ़ पिक्सेल आर्ट स्केलिंग की योजना बनाएँ।
canvas.existing|बदलने से पहले मौजूदा कैनवास की पुष्टि करें।
canvas.aspect|चुने हुए {layout} लेआउट के साथ आस्पेक्ट रेशियो का अंतर देखें; किसी विकल्प को चुपचाप बदलने के बजाय कार्यान्वयन से पहले समायोजन तय करें।
canvas.tile_remainder|टाइल ग्रिड की फ़्रेमिंग जाँचें: चुनी हुई {tile_size} px ग्रिड पर क्षैतिज शेष {horizontal} px और ऊर्ध्वाधर शेष {vertical} px है।
canvas.small_tile|कम-से-कम एक दिशा में कैनवास एक टाइल से भी छोटा है।
canvas.partial_question|क्या किनारे की अधूरी टाइलें जानबूझकर हैं, या केवल पूरी टाइलों वाली फ़्रेमिंग चाहिए?
canvas.check|प्रस्तावित {width} x {height} लॉजिकल पिक्सेल पर HUD की पठनीयता और साफ़, संरेखित पिक्सेल आर्ट स्केलिंग जाँचें, इच्छित आस्पेक्ट रेशियो बनाए रखते हुए।
palette.decide|अनुरोधित पिक्सेल आर्ट एसेट के लिए अधिकतम {size} अपारदर्शी रंगों की पैलेट सीमा प्रस्तावित करें; पारदर्शिता अलग रखें।
palette.existing|पहले मौजूदा पैलेट की पुष्टि करें और असंबंधित चित्रकला बनाए रखें।
palette.check|संबंधित मूल चित्रकला में अधिकतम {size} अलग अपारदर्शी रंग और पढ़ने योग्य कंट्रास्ट जाँचें; पारदर्शिता और डिस्प्ले स्केलिंग से बने रंगों को न गिनें।
md.title|PixelForge गेम विकास संक्षेप
md.work_type|कार्य का प्रकार
md.controls|नियंत्रण
md.genre|गेम की शैली
md.layout|लेआउट
md.tile_size|टाइल का आकार
md.logical_canvas|लॉजिकल कैनवास
md.palette_budget|पैलेट सीमा
md.palette_value|अधिकतम {size} अपारदर्शी रंग
md.request|अनुरोध
md.design|डिज़ाइन के निर्णय
md.acceptance|स्वीकृति जाँचसूची
md.defaults|समीक्षा के लिए डिफ़ॉल्ट विकल्प
label.kind.new-game|नया गेम
label.kind.feature|फ़ीचर
label.kind.fix|त्रुटि सुधार
label.controls.keyboard|कीबोर्ड
label.controls.touch|टच
label.controls.both|दोनों
section.core-loop|मुख्य गेमप्ले चक्र
section.scene-flow|सीन का प्रवाह
section.pixel-art|पिक्सेल आर्ट
section.mechanic|गेम यांत्रिकी
section.compatibility|अनुकूलता
section.player-observation|खिलाड़ी का अवलोकन
section.smallest-change|न्यूनतम बदलाव
section.viewport|व्यूपोर्ट
section.tile-grid|टाइल ग्रिड
section.genre|गेम की शैली
section.logical-canvas|लॉजिकल कैनवास
section.palette-budget|पैलेट सीमा
md.profile|डिज़ाइन प्रोफ़ाइल
profile.sprite-animation.label|स्प्राइट ऐनिमेशन
section.sprite-animation|स्प्राइट ऐनिमेशन
profile.sprite-animation.decide|अनुरोधित ऐनिमेटेड स्प्राइट के लिए लॉजिकल पिक्सेल में फ़्रेम की चौड़ाई और ऊँचाई (टाइल और डिस्प्ले आकार से अलग), स्प्राइट शीट या ऐटलस का लेआउट और क्रमबद्ध फ़्रेम पहचान तय करें। ऐनिमेशन FPS या प्रति फ़्रेम अवधि, लूप या एक बार प्लेबैक और संबंधित स्थिति बदलाव तय करें; रेंडर किए गए फ़्रेम की गिनती नहीं, बीता गेम समय इस्तेमाल करें। अनिर्णीत मान खुले रखें।
profile.sprite-animation.existing|पहले मौजूदा फ़्रेम ज्यामिति, ऐनिमेशन कुंजियों और समय की पुष्टि करें; असंबंधित चित्रकला और ऐनिमेशन स्थितियाँ बनाए रखें।
profile.sprite-animation.frames_check|इच्छित व्यूपोर्ट के आकार पर प्रभावित फ़्रेम जाँचें: लॉजिकल फ़्रेम ज्यामिति और संरेखण, सही फ़्रेम क्रम और अनचाही कटाई या दृश्य कंपन न हो।
profile.sprite-animation.timing_check|अलग रेंडर दरों पर चुने हुए ऐनिमेशन FPS या प्रति फ़्रेम अवधियों के साथ प्लेबैक जाँचें; असंबंधित गेम स्थिति रीसेट किए बिना प्रत्येक संबंधित लूप, एक बार के प्लेबैक की समाप्ति और बदलाव सत्यापित करें।
profile.tilemap.label|टाइल मानचित्र
section.tilemap|टाइल मानचित्र
profile.tilemap.decide|अनुरोधित टाइल मानचित्र के लिए लॉजिकल टाइल चौड़ाई व ऊँचाई, ग्रिड का मूल बिंदु, जहाँ लागू हो टाइलों में नक्शे की सीमाएँ, संबंधित टाइलसेट और टाइल ID, लेयर की भूमिका और ड्रॉ क्रम तय करें। असंबंधित यांत्रिकी जोड़े बिना चलने योग्य व अवरुद्ध सेल या मान्य टाइल अंतःक्रियाएँ पहचानें। यदि आयात कार्यक्षेत्र में है, तय करें कि स्रोत टाइलें और लेयर रनटाइम ग्रिड से कैसे संरेखित होंगी। अनिर्णीत मान खुले रखें।
profile.tilemap.existing|बदलाव से पहले मौजूदा नक्शे का फ़ॉर्मेट, टाइलसेट ID, ग्रिड का मूल बिंदु, लेयर क्रम और टकराव नियम की पुष्टि करें; असंबंधित लेयर और नक्शे का डेटा बनाए रखें।
profile.tilemap.grid_check|इच्छित व्यूपोर्ट पर पास-पास की टाइलों के किनारे और लेयर का संरेखण, सही टाइलसेट ID, तथा अनचाहे अंतर या खिसकाव का न होना जाँचें। आयात के समय स्रोत ग्रिड और लेयर भूमिकाओं से संरेखण सत्यापित करें।
profile.tilemap.collision_check|कार्यक्षेत्र में आने वाली गति या टाइल अंतःक्रियाओं के लिए अनुमत और अवरुद्ध सेल तथा लागू नक्शा सीमा जाँचें; सुनिश्चित करें कि सजावटी लेयर अनचाहे टकराव न बनाएँ।
profile.scene-flow.label|सीन का प्रवाह और जीवनचक्र
section.scene-lifecycle|सीन का जीवनचक्र
profile.scene-flow.decide|अनुरोधित सीन की भूमिकाएँ और कुंजियाँ बताएँ (मेनू, खेल, पॉज़ या परिणाम केवल यदि कार्यक्षेत्र में हों)। प्रवेश और निकास ट्रिगर, बदलाव और सीन या साझा सत्र द्वारा स्थिति का स्वामित्व तय करें; इनपुट हैंडलर जोड़ने और हटाने का तरीका तय करें। तय करें कि बदलाव या पुनः आरंभ पर दौर की कौन-सी स्थिति रीसेट होगी और सत्र की कौन-सी स्थिति बनी रहेगी। पॉज़ और फिर से शुरू करने की योजना केवल समर्थन होने पर बनाएँ, समय और दबाकर रखे गए इनपुट सहित। अनिर्णीत सीन और स्थिति मान खुले रखें।
profile.scene-flow.existing|बदलाव से पहले मौजूदा सीन कुंजियों, जीवनचक्र हुक, बदलावों और स्थिति के स्वामित्व की पुष्टि करें; असंबंधित सीन, एसेट और नियंत्रण बनाए रखें।
profile.scene-flow.transition_check|हर स्वीकृत प्रवेश और निकास ट्रिगर व बदलाव आज़माएँ; जाँचें कि इच्छित सीन इनपुट पाता है और कोई अनचाहा ओवरलैप या दोहरा इनपुट हैंडलर नहीं है।
profile.scene-flow.state_check|संबंधित बदलावों, पुनः आरंभ और फिर से शुरू करने पर जाँचें कि दौर की कौन-सी स्थिति रीसेट और सत्र की कौन-सी स्थिति बनी रहती है; बासी इनपुट या असंबंधित स्थिति के अनचाहे नुकसान या दोहराव की जाँच करें।
profile.input-accessibility.label|इनपुट और सुलभता
section.input-accessibility|इनपुट और सुलभता
profile.input-accessibility.decide|चुनी हुई इनपुट विधियों के लिए क्रिया बाइंडिंग की योजना बनाएँ (चयन के अनुसार कीबोर्ड या टच; गेमपैड केवल स्पष्ट अनुरोध पर), बाइंडिंग टकराव सुलझाएँ और एक बार दबाने, दबाकर रखने व संबंधित साथ-साथ क्रियाओं में अंतर करें। जहाँ लागू हो, छोड़ने, रद्द करने, फ़ोकस खोने और फिर शुरू करने का व्यवहार तय करें। कार्यक्षेत्र के नियंत्रणों के लिए टच लक्ष्य का आकार और दूरी चुनें यदि टच शामिल है, इच्छित पैमाने पर पठनीय लेबल या पहचाने जाने योग्य आइकन, जहाँ प्रासंगिक हो स्पष्ट फ़ोकस और केवल रंग पर निर्भर न रहने वाली सार्थक प्रतिक्रिया रखें। अनिर्णीत मान खुले रखें।
profile.input-accessibility.existing|पहले मौजूदा बाइंडिंग, इनपुट स्थिति प्रबंधन, नियंत्रण लेआउट और प्रतिक्रिया की पुष्टि करें; असंबंधित नियंत्रण और दृश्य लेआउट बनाए रखें।
profile.input-accessibility.binding_check|हर स्वीकृत बाइंडिंग, संबंधित साथ-साथ क्रियाएँ और समर्थित होने पर विधि बदलना आज़माएँ; जहाँ लागू हो दबाना, दबाकर रखना, छोड़ना, रद्द करना, फ़ोकस खोना और फिर शुरू करना जाँचें, दोहरी क्रिया या अटके इनपुट के बिना।
profile.input-accessibility.usability_check|सबसे छोटे इच्छित व्यूपोर्ट और चुने गए प्रदर्शन पैमाने पर जाँचें कि संबंधित नियंत्रणों के पहचाने जाने योग्य लेबल या आइकन हों, पठनीय प्रतिक्रिया केवल रंग पर निर्भर न हो, जहाँ लागू हो स्पष्ट फ़ोकस और कार्यक्षेत्र में पहुँच योग्य अलग-अलग टच लक्ष्य हों, और कोई क्रिया कटी न हो। वास्तविक परीक्षण तक डिवाइस और सहायक तकनीक की जाँच अपुष्ट रखें।
step.undecided.work-scope|यह नया गेम है, मौजूदा गेम का फ़ीचर है या त्रुटि सुधार? कार्य योजना चुनने से पहले पुष्टि करें।
step.undecided.player-goal|खिलाड़ी को गेम के अनुरोधित हिस्से में क्या करना, देखना या प्राप्त करना चाहिए? दूसरी यांत्रिकियाँ खुली रखें।
step.undecided.constraints|कौन-सा दृश्य पैमाना, नियम, एसेट या मौजूदा व्यवहार बिना बदलाव के रहना चाहिए? वास्तविक आवश्यकताओं की पुष्टि करें और अज्ञात मान खुले रखें।
check.undecided.first|कार्यान्वयन से पहले अनुरोधकर्ता के साथ कार्य के प्रकार और उसकी सीमाओं की पुष्टि करें।
check.undecided.second|खिलाड़ी की एक विशिष्ट क्रिया और देखे जा सकने वाले अपेक्षित परिणाम पर सहमत हों; बाद में स्वीकृत कार्यक्षेत्र के अनुसार जाँचें।
control.undecided.decide|कौन-सी इनपुट विधि कार्यक्षेत्र में है: कीबोर्ड, टच, दोनों, या स्पष्ट रूप से माँगी गई कोई दूसरी विधि? पुष्टि तक बाइंडिंग और डिवाइस समर्थन खुले रखें।
control.undecided.check|इच्छित इनपुट विधि की पुष्टि करें और उसके स्वीकृति परीक्षण पर सहमत हों; परीक्षण से पहले इनपुट या डिवाइस समर्थन का दावा न करें।
label.kind.undecided|अभी तय नहीं
label.controls.undecided|अभी तय नहीं
section.work-scope|कार्य का दायरा
section.player-goal|खिलाड़ी का लक्ष्य
section.constraints|सीमाएँ
section.input-choice|इनपुट का चुनाव
scope.existing_only|यदि यह मौजूदा गेम है:
tile.confirm_existing|बदलाव से पहले मौजूदा टाइल ग्रिड की पुष्टि करें और असंबंधित स्प्राइट के आयाम बनाए रखें।
""",
    "ja": """
step.new-game.core-loop|プレイヤーが繰り返す操作を一つ選び、その目標と即時フィードバックを決める。
step.new-game.scene-flow|このプレイ可能な範囲で、開始、勝利・敗北、再スタートの流れを決める。
step.new-game.pixel-art|スプライトまたはタイルのスケール、少数色のパレット、オリジナルまたはローカルの素材を提案する。
step.feature.mechanic|入力、ゲーム状態の変化、プレイヤーへのフィードバック、境界条件を決める。
step.feature.compatibility|機能追加で維持すべき既存シーン、コアループ、操作方法を明確にする。
step.feature.pixel-art|既存のスプライトのスケールとパレットを維持する。必要な新規ローカル素材を列挙する。
step.fix.player-observation|プレイヤーの操作、実際に起こること、期待する動作を説明する。
step.fix.smallest-change|修正対象となるゲームルール、シーン、フィードバック経路のいずれか一つを特定する。
step.fix.pixel-art|報告された不具合の修正に必要な場合を除き、既存素材と表示スケールを維持する。
check.new-game.first|開始から結果までのループを一回完了し、意図したスコアまたはゲームのフィードバックを確認する。
check.new-game.second|結果から再スタートし、新しいラウンドが初期状態で始まることを確認する。
check.feature.first|機能を実行し、予定した状態変化とフィードバックを確認する。
check.feature.second|関連する既存のプレイ手順を繰り返し、引き続き正常に動作することを確認する。
check.fix.first|元のゲーム内の状況を再現し、期待するゲーム状態を確認する。
check.fix.second|近接する通常操作を一つ確認し、引き続き正常に動作することを確かめる。
control.keyboard.check|キーボードで関連するプレイ手順を実行し、キーを離したときに入力が正しく解除されることを確認する。
control.touch.check|高さの低いタッチ端末向けビューポートで関連するプレイ手順を実行する。操作部には引き続き手が届く必要がある。
control.both.check|キーボードとタッチで同じ手順をそれぞれ実行し、各操作方法で結果に到達できることを確認する。
layout.portrait.label|縦向き
layout.portrait.decide|幅の狭い縦向きビューポートで、プレイ領域、HUD、主要な操作部が見えるようにする。
layout.portrait.check|縦向きで関連するプレイ手順を完了し、ゲーム要素や操作部が切り取られていないことを確認する。
layout.landscape.label|横向き
layout.landscape.decide|高さの低い横向きビューポートにプレイ領域と HUD を収め、操作部のための余白を残す。
layout.landscape.check|横向きで関連するプレイ手順を完了し、ゲーム要素や操作部が切り取られていないことを確認する。
layout.auto.label|自動（縦向きと横向き）
layout.auto.decide|両方の画面方向を計画し、ビューポートの回転時に現在のゲーム状態を維持する。
layout.auto.check|プレイ中に縦向きと横向きを切り替え、ゲーム状態と利用可能な操作部が維持されることを確認する。
genre.platformer.label|プラットフォームアクション
genre.platformer.decide|関係する場合は、要求された範囲の移動と着地ルールを提案する。要求に含まれないジャンプを追加しない。
genre.platformer.check|範囲内の移動と着地の仕組みを確認し、無関係な操作を維持する。
genre.top-down.label|見下ろし型ゲーム
genre.top-down.decide|関係する場合は、要求された範囲の移動軸、マップ境界、インタラクションのフィードバックを提案する。
genre.top-down.check|範囲内の移動やインタラクションについて、許可された経路を試し、定めた境界を確認する。
genre.puzzle.label|パズル
genre.puzzle.decide|関係する場合は、要求されたルールに沿った有効な操作、状態変化、クリア時のフィードバックを提案する。
genre.puzzle.check|パズルルールが範囲に含まれる場合は、有効な操作を試して状態とフィードバックを確認する。リセットは指定された場合のみ確認する。
default.kind|機能単位の変更を想定。新規スターター全体なら new-game、不具合なら fix を選ぶ。
default.controls|キーボードとタッチを想定。対象が一つだけなら --controls を設定する。
note|エージェントに依頼する前に編集するためのオフライン草案。モデルやプロジェクトファイルは使用していない。
tile.new|{grid} px のタイルグリッドを使用し、スプライトの寸法は別に決める。
tile.existing|対象のタイル素材に {grid} px のグリッドを使用する。変更前に既存グリッドを確認し、無関係なスプライトの寸法を維持する。
tile.check|対象のタイル素材を {grid} px グリッドに照らして確認する。意図した表示スケールでタイルの境界が隙間なく揃うこと。
canvas.decide|端末解像度ではなく {width} x {height} 論理ピクセルのキャンバスを提案する。適切な場合は最近傍補間で鮮明なピクセルアートの拡大縮小を計画する。
canvas.existing|変更前に既存のキャンバスを確認する。
canvas.aspect|選択された{layout}レイアウトとのアスペクト比の不一致を確認する。どちらかの選択を無断変更せず、実装前に収め方を決める。
canvas.tile_remainder|タイルグリッドの収まりを確認する。選んだ {tile_size} px グリッドでは横に {horizontal} px、縦に {vertical} px の余りがある。
canvas.small_tile|キャンバスは少なくとも一方の軸でタイル一枚より小さい。
canvas.partial_question|端のタイルが一部分だけになるのは意図的か、それとも完全なタイルで収める必要があるか？
canvas.check|提案した {width} x {height} 論理ピクセルで、意図したアスペクト比を維持しながら HUD の可読性と鮮明で整列したピクセルアートの拡大縮小を確認する。
palette.decide|要求されたピクセルアート素材に、不透明色を最大 {size} 色とするパレット予算を提案する。透明度は別扱いにする。
palette.existing|先に既存パレットを確認し、無関係なアートワークを維持する。
palette.check|関連する元のアートワークについて、異なる不透明色が最大 {size} 色で読みやすいコントラストがあることを確認する。透明度と表示拡大縮小で生じる色は数えない。
md.title|PixelForge ゲーム開発ブリーフ
md.work_type|作業の種類
md.controls|操作方法
md.genre|ジャンル
md.layout|レイアウト
md.tile_size|タイルサイズ
md.logical_canvas|論理キャンバス
md.palette_budget|パレット予算
md.palette_value|最大 {size} 不透明色
md.request|要求内容
md.design|設計上の決定事項
md.acceptance|受け入れチェックリスト
md.defaults|確認すべき既定値
label.kind.new-game|新規ゲーム
label.kind.feature|機能追加
label.kind.fix|不具合修正
label.controls.keyboard|キーボード
label.controls.touch|タッチ
label.controls.both|両方
section.core-loop|コアループ
section.scene-flow|シーンの流れ
section.pixel-art|ピクセルアート
section.mechanic|ゲームの仕組み
section.compatibility|互換性
section.player-observation|プレイヤーの観察内容
section.smallest-change|最小限の変更
section.viewport|ビューポート
section.tile-grid|タイルグリッド
section.genre|ジャンル
section.logical-canvas|論理キャンバス
section.palette-budget|パレット予算
md.profile|設計プロファイル
profile.sprite-animation.label|スプライトアニメーション
section.sprite-animation|スプライトアニメーション
profile.sprite-animation.decide|要求されたアニメーション付きスプライトについて、論理ピクセルでのフレームの幅と高さ（タイルや表示サイズから独立）、スプライトシートまたはアトラスの配置、順序付きフレーム識別子を指定する。アニメーション FPS またはフレームごとの時間、ループか一度だけ再生するか、関連する状態遷移を決める。描画フレーム数ではなく経過したゲーム時間を使用する。未決定の値は保留する。
profile.sprite-animation.existing|先に既存のフレーム形状、アニメーションキー、タイミングを確認し、無関係なアートワークとアニメーション状態を維持する。
profile.sprite-animation.frames_check|意図したビューポートのサイズで対象フレームを確認する。論理フレームの形状と整列、正しいフレーム順序、意図しない切り取りや表示の揺れがないこと。
profile.sprite-animation.timing_check|異なる描画レートで選んだアニメーション FPS またはフレームごとの時間に沿った再生を確認する。無関係なゲーム状態をリセットせず、関連する各ループ、一度の再生の完了、遷移を検証する。
profile.tilemap.label|タイルマップ
section.tilemap|タイルマップ
profile.tilemap.decide|要求されたタイルマップについて、論理タイルの幅と高さ、グリッド原点、該当する場合のタイル単位のマップ境界、関連するタイルセットとタイル ID、レイヤーの役割と描画順序を指定する。無関係な仕組みを追加せず、通行可能・不可のセルまたは許可されたタイル操作を定める。インポートが範囲に含まれる場合は元のタイルとレイヤーを実行時グリッドに合わせる方法を決める。未決定の値は保留する。
profile.tilemap.existing|変更前に既存のマップ形式、タイルセット ID、グリッド原点、レイヤー順序、衝突ルールを確認する。無関係なレイヤーとマップデータを維持する。
profile.tilemap.grid_check|意図したビューポートで隣り合うタイルの境界とレイヤーの整列、正しいタイルセット ID、意図しない隙間やずれがないことを確認する。インポート時は元のグリッドとレイヤーの役割に合っていることを検証する。
profile.tilemap.collision_check|範囲内の移動やタイル操作について、許可・禁止セルと該当するマップ境界を試す。装飾レイヤーが意図しない衝突を起こさないことを確認する。
profile.scene-flow.label|シーンの流れとライフサイクル
section.scene-lifecycle|シーンのライフサイクル
profile.scene-flow.decide|要求されたシーンの役割とキーを明確にする（メニュー、プレイ、ポーズ、結果は範囲に含まれる場合のみ）。開始・終了のトリガー、遷移、シーンまたは共有セッションによる状態の所有を指定し、入力ハンドラーの登録と解除方法を決める。遷移や再スタート時にどのラウンド状態をリセットし、どのセッション状態を維持するか決める。ポーズと再開は対応する場合のみ計画し、時間や押し続けた入力の挙動を含める。未決定のシーンや状態値は保留する。
profile.scene-flow.existing|変更前に既存のシーンキー、ライフサイクルフック、遷移、状態の所有を確認する。無関係なシーン、素材、操作方法を維持する。
profile.scene-flow.transition_check|承認された各開始・終了トリガーと遷移を試す。意図したシーンが入力を受け、意図しないシーンの重なりや重複した入力ハンドラーがないことを確認する。
profile.scene-flow.state_check|関連する遷移、再スタート、再開について、リセットされるラウンド状態と維持されるセッション状態を検証する。残留入力や無関係な状態の意図しない消失・重複がないことを確認する。
profile.input-accessibility.label|入力とアクセシビリティ
section.input-accessibility|入力とアクセシビリティ
profile.input-accessibility.decide|選択された入力方法に操作割り当てを計画する（選択に応じたキーボードやタッチ、ゲームパッドは明示的な要求がある場合のみ）。割り当ての競合を解消し、一度の押下、長押し、関連する同時操作を区別する。該当する場合は解除、キャンセル、フォーカス喪失、再開時の挙動を定める。対象操作部にはタッチが範囲に含まれる場合のタッチ領域の大きさと間隔、意図した表示スケールで読めるラベルや識別できるアイコン、該当する場合の視認できるフォーカス、色だけに依存しない意味のあるフィードバックを選ぶ。未決定の値は保留する。
profile.input-accessibility.existing|先に既存の割り当て、入力状態処理、操作部の配置、フィードバックを確認し、無関係な操作方法と表示レイアウトを維持する。
profile.input-accessibility.binding_check|承認された各割り当て、関連する同時操作、対応する場合の入力方式の切り替えを試す。該当する場合は押下、長押し、解除、キャンセル、フォーカス喪失、再開を確認し、操作の重複や入力の残留がないことを確かめる。
profile.input-accessibility.usability_check|意図した最小のビューポートと選択された表示スケールで、対象操作部の識別できるラベルやアイコン、色だけに依存しない読みやすいフィードバック、該当する場合の視認できるフォーカス、範囲内の届きやすく分離されたタッチ領域、操作部の切り取りがないことを確認する。端末や支援技術については実際に検証するまで未確認とする。
step.undecided.work-scope|新規ゲーム、既存ゲームへの機能追加、不具合修正のどれか？ 作業計画を選ぶ前に確認する。
step.undecided.player-goal|要求されたゲームの部分で、プレイヤーは何をし、何を観察し、何を達成すべきか？ 他の仕組みは保留する。
step.undecided.constraints|どの表示スケール、ルール、素材、既存動作を変更せず維持すべきか？ 実際の要件を確認し、不明な値は保留する。
check.undecided.first|実装前に依頼者と作業の種類と範囲を確認する。
check.undecided.second|具体的なプレイヤーの操作と観察可能な期待結果に合意し、後で承認済みの範囲に沿って検証する。
control.undecided.decide|対象の入力方法は、キーボード、タッチ、両方、または別の明示的に要求された方法のどれか？ 確認されるまで割り当てと端末対応は保留する。
control.undecided.check|意図した入力方法を確認し、その受け入れテストに合意する。検証前に入力方法や端末への対応を宣言しない。
label.kind.undecided|未決定
label.controls.undecided|未決定
section.work-scope|作業範囲
section.player-goal|プレイヤーの目標
section.constraints|制約
section.input-choice|入力方法の選択
scope.existing_only|既存ゲームの場合：
tile.confirm_existing|変更前に既存のタイルグリッドを確認し、無関係なスプライトの寸法を維持する。
""",
}
