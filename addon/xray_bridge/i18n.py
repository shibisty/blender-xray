"""Перевод интерфейса аддона на языки Blender (Edit > Preferences > Interface > Translation).

Исходные строки (msgid) — английские, прямо в коде. Здесь — переводы; язык выбирает Blender, без перевода
остаётся английский. Добавить язык: код локали Blender в LANGS и столбец в каждой строке T (порядок — как в LANGS).
Строки с подстановками (%s, %d, %.0f) переводятся до подстановки: tr("loading level %s…", name).
"""
import bpy

LANGS = ("ru_RU", "uk_UA", "de_DE", "fr_FR", "es", "ja_JP", "zh_HANS")

# msgid: (ru_RU, uk_UA, de_DE, fr_FR, es, ja_JP, zh_HANS)
T = {
    # движок рендера
    "X-Ray (museum)": (
        "X-Ray (музей)", "X-Ray (музей)", "X-Ray (Museum)", "X-Ray (musée)", "X-Ray (museo)",
        "X-Ray（博物館）", "X-Ray（博物馆）"),

    # настройки сцены
    "Engine": ("Движок", "Рушій", "Engine", "Moteur", "Motor", "エンジン", "引擎"),
    "X-Ray 1.0 (SoC)": (
        "X-Ray 1.0 (ТЧ)", "X-Ray 1.0 (ТЧ)", "X-Ray 1.0 (SoC)", "X-Ray 1.0 (SoC)", "X-Ray 1.0 (SoC)",
        "X-Ray 1.0（SoC）", "X-Ray 1.0（SoC）"),
    "S.T.A.L.K.E.R.: Shadow of Chernobyl, DX9": (
        "S.T.A.L.K.E.R.: Тень Чернобыля, DX9", "S.T.A.L.K.E.R.: Тінь Чорнобиля, DX9",
        "S.T.A.L.K.E.R.: Shadow of Chernobyl, DX9", "S.T.A.L.K.E.R. : Shadow of Chernobyl, DX9",
        "S.T.A.L.K.E.R.: Shadow of Chernobyl, DX9", "S.T.A.L.K.E.R.: Shadow of Chernobyl、DX9",
        "S.T.A.L.K.E.R.：切尔诺贝利的阴影，DX9"),
    "Renderer": ("Рендер", "Рендер", "Renderer", "Rendu", "Renderizador", "レンダラー", "渲染器"),
    "Static lighting (lightmaps), DX9": (
        "Статическое освещение (лайтмапы), DX9", "Статичне освітлення (лайтмапи), DX9",
        "Statische Beleuchtung (Lightmaps), DX9", "Éclairage statique (lightmaps), DX9",
        "Iluminación estática (lightmaps), DX9", "静的ライティング（ライトマップ）、DX9", "静态光照（光照贴图），DX9"),
    "R2: per-object dynamic lighting": (
        "R2: объектное динамическое освещение", "R2: об'єктне динамічне освітлення",
        "R2: dynamische Beleuchtung nur für Objekte", "R2 : éclairage dynamique des objets",
        "R2: iluminación dinámica de objetos", "R2：オブジェクトのみ動的ライティング", "R2：仅对象动态光照"),
    "R2: full dynamic lighting": (
        "R2: полное динамическое освещение", "R2: повне динамічне освітлення",
        "R2: volle dynamische Beleuchtung", "R2 : éclairage entièrement dynamique",
        "R2: iluminación dinámica completa", "R2：完全な動的ライティング", "R2：完全动态光照"),
    "Scene": ("Сцена", "Сцена", "Szene", "Scène", "Escena", "シーン", "场景"),
    "Blender scene": ("Сцена Blender", "Сцена Blender", "Blender-Szene", "Scène Blender", "Escena de Blender",
                      "Blenderシーン", "Blender 场景"),
    "Empty stand-in level; the frame shows the objects and lights of the Blender scene": (
        "Пустой уровень-подставка, в кадре — объекты и лампы сцены Blender",
        "Порожній рівень-підставка, у кадрі — об'єкти та лампи сцени Blender",
        "Leerer Platzhalter-Level; im Bild sind die Objekte und Lichter der Blender-Szene",
        "Niveau vide de substitution ; l'image montre les objets et lumières de la scène Blender",
        "Nivel vacío de sustitución; la imagen muestra los objetos y luces de la escena de Blender",
        "空の代替レベル。画面には Blender シーンのオブジェクトとライトが表示されます",
        "空的替代关卡；画面中为 Blender 场景的物体和灯光"),
    "Game level": ("Уровень игры", "Рівень гри", "Spiel-Level", "Niveau du jeu", "Nivel del juego",
                   "ゲームのレベル", "游戏关卡"),
    "A level from gamedata (e.g. l01_escape) plus the scene objects": (
        "Уровень из gamedata (например l01_escape) + объекты сцены",
        "Рівень з gamedata (наприклад l01_escape) + об'єкти сцени",
        "Ein Level aus gamedata (z. B. l01_escape) plus die Szenenobjekte",
        "Un niveau de gamedata (p. ex. l01_escape) plus les objets de la scène",
        "Un nivel de gamedata (p. ej. l01_escape) más los objetos de la escena",
        "gamedata のレベル（例：l01_escape）＋シーンのオブジェクト",
        "gamedata 中的关卡（例如 l01_escape）加上场景物体"),
    "Level": ("Уровень", "Рівень", "Level", "Niveau", "Nivel", "レベル", "关卡"),
    "Level folder in $game_levels$, e.g. l01_escape": (
        "Папка уровня в $game_levels$, например l01_escape", "Тека рівня в $game_levels$, наприклад l01_escape",
        "Level-Ordner in $game_levels$, z. B. l01_escape", "Dossier du niveau dans $game_levels$, p. ex. l01_escape",
        "Carpeta del nivel en $game_levels$, p. ej. l01_escape", "$game_levels$ 内のレベルフォルダー（例：l01_escape）",
        "$game_levels$ 中的关卡文件夹，例如 l01_escape"),
    "Weather": ("Погода", "Погода", "Wetter", "Météo", "Clima", "天候", "天气"),
    "A section from the game's [weathers]": (
        "Секция из [weathers] игры", "Секція з [weathers] гри", "Ein Abschnitt aus [weathers] des Spiels",
        "Une section de [weathers] du jeu", "Una sección de [weathers] del juego", "ゲームの [weathers] のセクション",
        "游戏 [weathers] 中的一节"),
    "Time": ("Время", "Час", "Zeit", "Heure", "Hora", "時刻", "时间"),
    "Time of day, hours": ("Время суток, часы", "Час доби, години", "Tageszeit in Stunden", "Heure du jour",
                           "Hora del día", "時刻（時間）", "一天中的时间（小时）"),
    "Game gamma": ("Гамма игры", "Гама гри", "Spiel-Gamma", "Gamma du jeu", "Gamma del juego", "ゲームのガンマ",
                   "游戏伽马"),
    "Apply the engine's gamma ramp (a D3D9 window has none)": (
        "Применить гамма-рампу движка (в окне D3D9 её нет)", "Застосувати гама-рампу рушія (у вікні D3D9 її немає)",
        "Gamma-Rampe der Engine anwenden (ein D3D9-Fenster hat keine)",
        "Appliquer la rampe gamma du moteur (absente en fenêtre D3D9)",
        "Aplicar la rampa gamma del motor (una ventana D3D9 no la tiene)",
        "エンジンのガンマランプを適用（D3D9 のウィンドウには無い）", "应用引擎的伽马渐变（D3D9 窗口模式下没有）"),
    "Viewport scale": ("Масштаб вьюпорта", "Масштаб в'юпорту", "Viewport-Skalierung", "Échelle de la vue 3D",
                       "Escala del viewport", "ビューポートの倍率", "视口缩放"),
    "Engine frame resolution relative to the viewport": (
        "Разрешение кадра движка относительно окна", "Роздільність кадру рушія відносно вікна",
        "Auflösung des Engine-Bilds relativ zum Viewport", "Résolution de l'image du moteur par rapport à la vue",
        "Resolución de la imagen del motor respecto al viewport", "ビューポートに対するエンジン画像の解像度",
        "引擎画面相对视口的分辨率"),
    "Frames (viewport)": ("Кадров (вьюпорт)", "Кадрів (в'юпорт)", "Frames (Viewport)", "Images (vue 3D)",
                          "Fotogramas (viewport)", "フレーム数（ビューポート）", "帧数（视口）"),
    "Frames (F12)": ("Кадров (F12)", "Кадрів (F12)", "Frames (F12)", "Images (F12)", "Fotogramas (F12)",
                     "フレーム数（F12）", "帧数（F12）"),
    "How many frames to render before the capture: R2 eye adaptation": (
        "Сколько кадров отрисовать до снимка: адаптация яркости R2",
        "Скільки кадрів відрендерити до знімка: адаптація яскравості R2",
        "Wie viele Frames vor der Aufnahme gerendert werden: Helligkeitsanpassung von R2",
        "Nombre d'images rendues avant la capture : adaptation de luminosité de R2",
        "Cuántos fotogramas renderizar antes de capturar: adaptación de brillo de R2",
        "キャプチャ前に描画するフレーム数：R2 の明るさ順応", "截图前渲染的帧数：R2 亮度适应"),

    "X-Ray 1.5 (CS)": (
        "X-Ray 1.5 (ЧН)", "X-Ray 1.5 (ЧН)", "X-Ray 1.5 (CS)", "X-Ray 1.5 (CS)", "X-Ray 1.5 (CS)",
        "X-Ray 1.5（CS）", "X-Ray 1.5（CS）"),
    "S.T.A.L.K.E.R.: Clear Sky, DX9/DX10": (
        "S.T.A.L.K.E.R.: Чистое небо, DX9/DX10", "S.T.A.L.K.E.R.: Чисте небо, DX9/DX10",
        "S.T.A.L.K.E.R.: Clear Sky, DX9/DX10", "S.T.A.L.K.E.R. : Clear Sky, DX9/DX10",
        "S.T.A.L.K.E.R.: Clear Sky, DX9/DX10", "S.T.A.L.K.E.R.: Clear Sky、DX9/DX10",
        "S.T.A.L.K.E.R.：晴空，DX9/DX10"),
    "R2 with sun shafts, soft particles and better water (DX9); Clear Sky and later": (
        "R2 с лучами солнца, мягкими частицами и улучшенной водой (DX9); Чистое небо и новее",
        "R2 з променями сонця, м'якими частинками та покращеною водою (DX9); Чисте небо й новіші",
        "R2 mit Sonnenstrahlen, weichen Partikeln und besserem Wasser (DX9); ab Clear Sky",
        "R2 avec rayons de soleil, particules douces et eau améliorée (DX9) ; Clear Sky et suivants",
        "R2 con rayos de sol, partículas suaves y mejor agua (DX9); Clear Sky y posteriores",
        "サンシャフト、ソフトパーティクル、改良された水を備えた R2（DX9）。Clear Sky 以降",
        "带有阳光光束、软粒子和更好水面的 R2（DX9）；晴空及以后"),
    "R2.5 on Direct3D 10; Clear Sky and later": (
        "R2.5 на Direct3D 10; Чистое небо и новее", "R2.5 на Direct3D 10; Чисте небо й новіші",
        "R2.5 mit Direct3D 10; ab Clear Sky", "R2.5 sous Direct3D 10 ; Clear Sky et suivants",
        "R2.5 con Direct3D 10; Clear Sky y posteriores", "Direct3D 10 版の R2.5。Clear Sky 以降",
        "基于 Direct3D 10 的 R2.5；晴空及以后"),
    "This renderer is not available in the selected engine": (
        "Этого рендера нет в выбранном движке", "Цього рендера немає у вибраному рушії",
        "Dieser Renderer ist in der gewählten Engine nicht verfügbar",
        "Ce rendu n'existe pas dans le moteur choisi", "Este renderizador no está en el motor elegido",
        "このレンダラーは選択したエンジンにありません", "所选引擎中没有此渲染器"),
    "renderer %s is not available in %s": (
        "рендера %s нет в %s", "рендера %s немає в %s", "Renderer %s ist in %s nicht verfügbar",
        "le rendu %s n'existe pas dans %s", "el renderizador %s no está en %s", "レンダラー %s は %s にありません",
        "%s 中没有渲染器 %s"),

    "X-Ray 1.6 (CoP)": (
        "X-Ray 1.6 (ЗП)", "X-Ray 1.6 (ПП)", "X-Ray 1.6 (CoP)", "X-Ray 1.6 (CoP)", "X-Ray 1.6 (CoP)",
        "X-Ray 1.6（CoP）", "X-Ray 1.6（CoP）"),
    "S.T.A.L.K.E.R.: Call of Pripyat, DX9/DX10/DX11": (
        "S.T.A.L.K.E.R.: Зов Припяти, DX9/DX10/DX11", "S.T.A.L.K.E.R.: Поклик Прип'яті, DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Call of Pripyat, DX9/DX10/DX11", "S.T.A.L.K.E.R. : Call of Pripyat, DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Call of Pripyat, DX9/DX10/DX11", "S.T.A.L.K.E.R.: Call of Pripyat、DX9/DX10/DX11",
        "S.T.A.L.K.E.R.：普里皮亚季的召唤，DX9/DX10/DX11"),
    "R2.5 on Direct3D 11 (tessellation, compute shaders); Call of Pripyat and later": (
        "R2.5 на Direct3D 11 (тесселяция, вычислительные шейдеры); Зов Припяти и новее",
        "R2.5 на Direct3D 11 (тесселяція, обчислювальні шейдери); Поклик Прип'яті й новіші",
        "R2.5 mit Direct3D 11 (Tessellation, Compute-Shader); ab Call of Pripyat",
        "R2.5 sous Direct3D 11 (tessellation, compute shaders) ; Call of Pripyat et suivants",
        "R2.5 con Direct3D 11 (teselación, compute shaders); Call of Pripyat y posteriores",
        "Direct3D 11 版の R2.5（テッセレーション、コンピュートシェーダー）。Call of Pripyat 以降",
        "基于 Direct3D 11 的 R2.5（曲面细分、计算着色器）；普里皮亚季的召唤及以后"),

    # настройки аддона
    "SoC 1.0 host": ("Хост ТЧ 1.0", "Хост ТЧ 1.0", "SoC-1.0-Host", "Hôte SoC 1.0", "Host de SoC 1.0",
                     "SoC 1.0 ホスト", "SoC 1.0 宿主"),
    "xrEngine.exe in runtime/soc-1.0/bin made by build.bat (next to it: the bridge xrGame.dll and the R1/R2 renderers)": (
        "xrEngine.exe в runtime/soc-1.0/bin из build.bat (рядом — xrGame.dll моста и рендеры R1/R2)",
        "xrEngine.exe у runtime/soc-1.0/bin з build.bat (поруч — xrGame.dll мосту та рендери R1/R2)",
        "xrEngine.exe in runtime/soc-1.0/bin aus build.bat (daneben: die Brücken-xrGame.dll und die Renderer R1/R2)",
        "xrEngine.exe dans runtime/soc-1.0/bin produit par build.bat (à côté : la xrGame.dll du pont et les rendus R1/R2)",
        "xrEngine.exe en runtime/soc-1.0/bin creado por build.bat (junto a él: la xrGame.dll del puente y los renderizadores R1/R2)",
        "build.bat が作る runtime/soc-1.0/bin の xrEngine.exe（隣にブリッジの xrGame.dll と R1/R2 レンダラー）",
        "build.bat 生成的 runtime/soc-1.0/bin 中的 xrEngine.exe（旁边是桥接 xrGame.dll 和 R1/R2 渲染器）"),
    "CS 1.5 host": ("Хост ЧН 1.5", "Хост ЧН 1.5", "CS-1.5-Host", "Hôte CS 1.5", "Host de CS 1.5", "CS 1.5 ホスト",
                    "CS 1.5 宿主"),
    "xrEngine.exe in runtime/cs-1.5/bin made by build.bat (resources come from the archives of the installed game). Empty: next to the SoC host": (
        "xrEngine.exe в runtime/cs-1.5/bin из build.bat (ресурсы — из архивов установленной игры). Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/cs-1.5/bin з build.bat (ресурси — з архівів встановленої гри). Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/cs-1.5/bin aus build.bat (Ressourcen aus den Archiven des installierten Spiels). Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/cs-1.5/bin produit par build.bat (ressources tirées des archives du jeu installé). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/cs-1.5/bin creado por build.bat (recursos de los archivos del juego instalado). Vacío: junto al host de SoC",
        "build.bat が作る runtime/cs-1.5/bin の xrEngine.exe（リソースはインストール済みゲームのアーカイブから）。空なら SoC ホストの隣",
        "build.bat 生成的 runtime/cs-1.5/bin 中的 xrEngine.exe（资源来自已安装游戏的存档）。留空：SoC 宿主旁边"),
    "X-Ray 1.5: Clear Sky (R1, R2, R2.5, R3)": (
        "X-Ray 1.5 — Чистое небо (R1, R2, R2.5, R3)", "X-Ray 1.5 — Чисте небо (R1, R2, R2.5, R3)",
        "X-Ray 1.5: Clear Sky (R1, R2, R2.5, R3)", "X-Ray 1.5 : Clear Sky (R1, R2, R2.5, R3)",
        "X-Ray 1.5: Clear Sky (R1, R2, R2.5, R3)", "X-Ray 1.5：Clear Sky（R1、R2、R2.5、R3）",
        "X-Ray 1.5：晴空（R1、R2、R2.5、R3）"),
    "CoP 1.6 host": ("Хост ЗП 1.6", "Хост ПП 1.6", "CoP-1.6-Host", "Hôte CoP 1.6", "Host de CoP 1.6", "CoP 1.6 ホスト",
                     "CoP 1.6 宿主"),
    "xrEngine.exe in runtime/cop-1.6/bin made by build.bat (game resources plus the original 1.6.02 shaders). Empty: next to the SoC host": (
        "xrEngine.exe в runtime/cop-1.6/bin из build.bat (ресурсы игры + оригинальные шейдеры 1.6.02). Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/cop-1.6/bin з build.bat (ресурси гри + оригінальні шейдери 1.6.02). Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/cop-1.6/bin aus build.bat (Spielressourcen plus Original-Shader 1.6.02). Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/cop-1.6/bin produit par build.bat (ressources du jeu et shaders originaux 1.6.02). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/cop-1.6/bin creado por build.bat (recursos del juego y shaders originales 1.6.02). Vacío: junto al host de SoC",
        "build.bat が作る runtime/cop-1.6/bin の xrEngine.exe（ゲームのリソース＋オリジナル 1.6.02 シェーダー）。空なら SoC ホストの隣",
        "build.bat 生成的 runtime/cop-1.6/bin 中的 xrEngine.exe（游戏资源加原版 1.6.02 着色器）。留空：SoC 宿主旁边"),
    "X-Ray 1.6: Call of Pripyat (R1, R2, R2.5, R3, R4)": (
        "X-Ray 1.6 — Зов Припяти (R1, R2, R2.5, R3, R4)", "X-Ray 1.6 — Поклик Прип'яті (R1, R2, R2.5, R3, R4)",
        "X-Ray 1.6: Call of Pripyat (R1, R2, R2.5, R3, R4)", "X-Ray 1.6 : Call of Pripyat (R1, R2, R2.5, R3, R4)",
        "X-Ray 1.6: Call of Pripyat (R1, R2, R2.5, R3, R4)", "X-Ray 1.6：Call of Pripyat（R1、R2、R2.5、R3、R4）",
        "X-Ray 1.6：普里皮亚季的召唤（R1、R2、R2.5、R3、R4）"),
    "OpenXRay": ("OpenXRay",) * 7,
    "Lost Alpha": ("Lost Alpha",) * 7,
    "Lost Alpha DC": ("Lost Alpha DC",) * 7,
    "IX-Ray": ("IX-Ray",) * 7,
    "OGSR (SoC)": ("OGSR (ТЧ)", "OGSR (ТЧ)", "OGSR (SoC)", "OGSR (SoC)", "OGSR (SoC)", "OGSR (SoC)", "OGSR (SoC)"),
    "OGSR (CoP)": ("OGSR (ЗП)", "OGSR (ПП)", "OGSR (CoP)", "OGSR (CoP)", "OGSR (CoP)", "OGSR (CoP)", "OGSR (CoP)"),
    "OGSR (SoC) host": ("Хост OGSR (ТЧ)", "Хост OGSR (ТЧ)", "OGSR-Host (SoC)", "Hôte OGSR (SoC)", "Host de OGSR (SoC)",
                        "OGSR（SoC）ホスト", "OGSR（SoC）宿主"),
    "OGSR (CoP) host": ("Хост OGSR (ЗП)", "Хост OGSR (ПП)", "OGSR-Host (CoP)", "Hôte OGSR (CoP)", "Host de OGSR (CoP)",
                        "OGSR（CoP）ホスト", "OGSR（CoP）宿主"),
    "xrEngine.exe in runtime/ogsr-soc/bin made by build.bat -Exhibit ogsr-soc (x64; Shadow of Chernobyl resources). "
    "Empty: next to the SoC host": (
        "xrEngine.exe в runtime/ogsr-soc/bin из build.bat -Exhibit ogsr-soc (x64; ресурсы Тени Чернобыля). "
        "Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/ogsr-soc/bin з build.bat -Exhibit ogsr-soc (x64; ресурси Тіні Чорнобиля). "
        "Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/ogsr-soc/bin aus build.bat -Exhibit ogsr-soc (x64; Shadow-of-Chernobyl-Ressourcen). "
        "Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/ogsr-soc/bin produit par build.bat -Exhibit ogsr-soc (x64 ; ressources de Shadow "
        "of Chernobyl). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/ogsr-soc/bin creado por build.bat -Exhibit ogsr-soc (x64; recursos de Shadow of "
        "Chernobyl). Vacío: junto al host de SoC",
        "build.bat -Exhibit ogsr-soc が作る runtime/ogsr-soc/bin の xrEngine.exe（x64、Shadow of Chernobyl のリソース）。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit ogsr-soc 生成的 runtime/ogsr-soc/bin 中的 xrEngine.exe（x64，切尔诺贝利的阴影资源）。"
        "留空：SoC 宿主旁边"),
    "xrEngine.exe in runtime/ogsr-cop/bin made by build.bat -Exhibit ogsr-cop (x64; Call of Pripyat resources). "
    "Empty: next to the SoC host": (
        "xrEngine.exe в runtime/ogsr-cop/bin из build.bat -Exhibit ogsr-cop (x64; ресурсы Зова Припяти). "
        "Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/ogsr-cop/bin з build.bat -Exhibit ogsr-cop (x64; ресурси Поклику Прип'яті). "
        "Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/ogsr-cop/bin aus build.bat -Exhibit ogsr-cop (x64; Call-of-Pripyat-Ressourcen). "
        "Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/ogsr-cop/bin produit par build.bat -Exhibit ogsr-cop (x64 ; ressources de Call "
        "of Pripyat). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/ogsr-cop/bin creado por build.bat -Exhibit ogsr-cop (x64; recursos de Call of "
        "Pripyat). Vacío: junto al host de SoC",
        "build.bat -Exhibit ogsr-cop が作る runtime/ogsr-cop/bin の xrEngine.exe（x64、Call of Pripyat のリソース）。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit ogsr-cop 生成的 runtime/ogsr-cop/bin 中的 xrEngine.exe（x64，普里皮亚季的召唤资源）。"
        "留空：SoC 宿主旁边"),
    "OGSR Engine: x64 engine on Shadow of Chernobyl and Call of Pripyat (R4)": (
        "OGSR Engine: движок x64 на Тени Чернобыля и Зове Припяти (R4)",
        "OGSR Engine: рушій x64 на Тіні Чорнобиля і Поклику Прип'яті (R4)",
        "OGSR Engine: x64-Engine auf Shadow of Chernobyl und Call of Pripyat (R4)",
        "OGSR Engine : moteur x64 sur Shadow of Chernobyl et Call of Pripyat (R4)",
        "OGSR Engine: motor x64 sobre Shadow of Chernobyl y Call of Pripyat (R4)",
        "OGSR Engine：Shadow of Chernobyl と Call of Pripyat ベースの x64 エンジン（R4）",
        "OGSR Engine：基于切尔诺贝利的阴影和普里皮亚季的召唤的 x64 引擎（R4）"),
    "OGSR Engine (x64) on Shadow of Chernobyl data, DX11": (
        "OGSR Engine (x64) на данных Тени Чернобыля, DX11", "OGSR Engine (x64) на даних Тіні Чорнобиля, DX11",
        "OGSR Engine (x64) mit Shadow-of-Chernobyl-Daten, DX11", "OGSR Engine (x64) avec les données de Shadow of Chernobyl, DX11",
        "OGSR Engine (x64) con los datos de Shadow of Chernobyl, DX11", "OGSR Engine（x64）、Shadow of Chernobyl のデータ、DX11",
        "OGSR Engine（x64），使用切尔诺贝利的阴影数据，DX11"),
    "OGSR Engine (x64) on Call of Pripyat data, DX11": (
        "OGSR Engine (x64) на данных Зова Припяти, DX11", "OGSR Engine (x64) на даних Поклику Прип'яті, DX11",
        "OGSR Engine (x64) mit Call-of-Pripyat-Daten, DX11", "OGSR Engine (x64) avec les données de Call of Pripyat, DX11",
        "OGSR Engine (x64) con los datos de Call of Pripyat, DX11", "OGSR Engine（x64）、Call of Pripyat のデータ、DX11",
        "OGSR Engine（x64），使用普里皮亚季的召唤数据，DX11"),
    "X-Ray Monolith (Anomaly)": ("X-Ray Monolith (Anomaly)",) * 7,
    "X-Ray Monolith (x64), the S.T.A.L.K.E.R. Anomaly 1.5.3 engine, DX11": (
        "X-Ray Monolith (x64), движок S.T.A.L.K.E.R. Anomaly 1.5.3, DX11",
        "X-Ray Monolith (x64), рушій S.T.A.L.K.E.R. Anomaly 1.5.3, DX11",
        "X-Ray Monolith (x64), die Engine von S.T.A.L.K.E.R. Anomaly 1.5.3, DX11",
        "X-Ray Monolith (x64), le moteur de S.T.A.L.K.E.R. Anomaly 1.5.3, DX11",
        "X-Ray Monolith (x64), el motor de S.T.A.L.K.E.R. Anomaly 1.5.3, DX11",
        "X-Ray Monolith（x64）、S.T.A.L.K.E.R. Anomaly 1.5.3 のエンジン、DX11",
        "X-Ray Monolith（x64），S.T.A.L.K.E.R. Anomaly 1.5.3 的引擎，DX11"),
    "X-Ray Monolith host": ("Хост X-Ray Monolith", "Хост X-Ray Monolith", "X-Ray-Monolith-Host", "Hôte X-Ray Monolith",
                            "Host de X-Ray Monolith", "X-Ray Monolith ホスト", "X-Ray Monolith 宿主"),
    "AnomalyDX11.exe in runtime/monolith/bin made by build.bat -Exhibit monolith (x64; resources come from the "
    "installed Anomaly 1.5.3). Empty: next to the SoC host": (
        "AnomalyDX11.exe в runtime/monolith/bin из build.bat -Exhibit monolith (x64; ресурсы — из установленной "
        "Anomaly 1.5.3). Пусто — рядом с хостом ТЧ",
        "AnomalyDX11.exe у runtime/monolith/bin з build.bat -Exhibit monolith (x64; ресурси — зі встановленої "
        "Anomaly 1.5.3). Порожньо — поруч з хостом ТЧ",
        "AnomalyDX11.exe in runtime/monolith/bin aus build.bat -Exhibit monolith (x64; Ressourcen aus dem "
        "installierten Anomaly 1.5.3). Leer: neben dem SoC-Host",
        "AnomalyDX11.exe dans runtime/monolith/bin produit par build.bat -Exhibit monolith (x64 ; ressources de "
        "l'Anomaly 1.5.3 installé). Vide : à côté de l'hôte SoC",
        "AnomalyDX11.exe en runtime/monolith/bin creado por build.bat -Exhibit monolith (x64; recursos del Anomaly "
        "1.5.3 instalado). Vacío: junto al host de SoC",
        "build.bat -Exhibit monolith が作る runtime/monolith/bin の AnomalyDX11.exe（x64、リソースはインストール済みの "
        "Anomaly 1.5.3）。空なら SoC ホストの隣",
        "build.bat -Exhibit monolith 生成的 runtime/monolith/bin 中的 AnomalyDX11.exe（x64，资源来自已安装的 "
        "Anomaly 1.5.3）。留空：SoC 宿主旁边"),
    "X-Ray Monolith: the S.T.A.L.K.E.R. Anomaly 1.5.3 engine, x64 (R4)": (
        "X-Ray Monolith: движок S.T.A.L.K.E.R. Anomaly 1.5.3, x64 (R4)",
        "X-Ray Monolith: рушій S.T.A.L.K.E.R. Anomaly 1.5.3, x64 (R4)",
        "X-Ray Monolith: die Engine von S.T.A.L.K.E.R. Anomaly 1.5.3, x64 (R4)",
        "X-Ray Monolith : le moteur de S.T.A.L.K.E.R. Anomaly 1.5.3, x64 (R4)",
        "X-Ray Monolith: el motor de S.T.A.L.K.E.R. Anomaly 1.5.3, x64 (R4)",
        "X-Ray Monolith：S.T.A.L.K.E.R. Anomaly 1.5.3 のエンジン、x64（R4）",
        "X-Ray Monolith：S.T.A.L.K.E.R. Anomaly 1.5.3 的引擎，x64（R4）"),
    "funnystalker (path tracing)": (
        "funnystalker (трассировка пути)", "funnystalker (трасування шляху)", "funnystalker (Path Tracing)",
        "funnystalker (tracé de chemins)", "funnystalker (trazado de caminos)", "funnystalker（パストレーシング）",
        "funnystalker（路径追踪）"),
    "xray-1.7 with RendererNG (x64) on Call of Pripyat data, path tracing, DX12": (
        "xray-1.7 с RendererNG (x64) на данных «Зова Припяти», трассировка пути, DX12",
        "xray-1.7 з RendererNG (x64) на даних «Поклику Прип'яті», трасування шляху, DX12",
        "xray-1.7 mit RendererNG (x64) auf den Daten von Call of Pripyat, Path Tracing, DX12",
        "xray-1.7 avec RendererNG (x64) sur les données de Call of Pripyat, tracé de chemins, DX12",
        "xray-1.7 con RendererNG (x64) con los datos de Call of Pripyat, trazado de caminos, DX12",
        "RendererNG 搭載の xray-1.7（x64）、Call of Pripyat のデータ、パストレーシング、DX12",
        "带 RendererNG 的 xray-1.7（x64），使用普里皮亚季的召唤数据，路径追踪，DX12"),
    "RendererNG: path tracing, DX12": (
        "RendererNG: трассировка пути, DX12", "RendererNG: трасування шляху, DX12", "RendererNG: Path Tracing, DX12",
        "RendererNG : tracé de chemins, DX12", "RendererNG: trazado de caminos, DX12",
        "RendererNG：パストレーシング、DX12", "RendererNG：路径追踪，DX12"),
    "NG": ("NG",) * 7,
    "funnystalker host": ("Хост funnystalker", "Хост funnystalker", "funnystalker-Host", "Hôte funnystalker",
                          "Host de funnystalker", "funnystalker ホスト", "funnystalker 宿主"),
    "xrBridge.exe in runtime/funnystalker/bin made by build.bat -Exhibit funnystalker (x64; Call of Pripyat "
    "resources, a video card with DXR). Empty: next to the SoC host": (
        "xrBridge.exe в runtime/funnystalker/bin из build.bat -Exhibit funnystalker (x64; ресурсы ЗП, видеокарта с "
        "DXR). Пусто — рядом с хостом ТЧ",
        "xrBridge.exe у runtime/funnystalker/bin з build.bat -Exhibit funnystalker (x64; ресурси ЗП, відеокарта з "
        "DXR). Порожньо — поруч з хостом ТЧ",
        "xrBridge.exe in runtime/funnystalker/bin aus build.bat -Exhibit funnystalker (x64; Ressourcen von Call of "
        "Pripyat, Grafikkarte mit DXR). Leer: neben dem SoC-Host",
        "xrBridge.exe dans runtime/funnystalker/bin produit par build.bat -Exhibit funnystalker (x64 ; ressources de "
        "Call of Pripyat, carte graphique avec DXR). Vide : à côté de l'hôte SoC",
        "xrBridge.exe en runtime/funnystalker/bin creado por build.bat -Exhibit funnystalker (x64; recursos de Call of "
        "Pripyat, tarjeta gráfica con DXR). Vacío: junto al host de SoC",
        "build.bat -Exhibit funnystalker が作る runtime/funnystalker/bin の xrBridge.exe（x64、Call of Pripyat の"
        "リソース、DXR 対応 GPU）。空なら SoC ホストの隣",
        "build.bat -Exhibit funnystalker 生成的 runtime/funnystalker/bin 中的 xrBridge.exe（x64，普里皮亚季的召唤资源，"
        "支持 DXR 的显卡）。留空：SoC 宿主旁边"),
    "funnystalker: xray-1.7 with RendererNG, path tracing, x64 (DX12)": (
        "funnystalker: xray-1.7 с RendererNG, трассировка пути, x64 (DX12)",
        "funnystalker: xray-1.7 з RendererNG, трасування шляху, x64 (DX12)",
        "funnystalker: xray-1.7 mit RendererNG, Path Tracing, x64 (DX12)",
        "funnystalker : xray-1.7 avec RendererNG, tracé de chemins, x64 (DX12)",
        "funnystalker: xray-1.7 con RendererNG, trazado de caminos, x64 (DX12)",
        "funnystalker：RendererNG 搭載の xray-1.7、パストレーシング、x64（DX12）",
        "funnystalker：带 RendererNG 的 xray-1.7，路径追踪，x64（DX12）"),
    "Paths per pixel (F12)": (
        "Путей на пиксель (F12)", "Шляхів на піксель (F12)", "Pfade pro Pixel (F12)", "Chemins par pixel (F12)",
        "Caminos por píxel (F12)", "ピクセルあたりのパス数（F12）", "每像素路径数（F12）"),
    "Path tracing: how many light paths to gather per pixel before the capture; more paths, less noise": (
        "Трассировка пути: сколько путей света собрать на пиксель до снимка; больше путей — меньше шума",
        "Трасування шляху: скільки шляхів світла зібрати на піксель до знімка; більше шляхів — менше шуму",
        "Path Tracing: wie viele Lichtpfade pro Pixel vor der Aufnahme gesammelt werden; mehr Pfade, weniger Rauschen",
        "Tracé de chemins : nombre de chemins de lumière par pixel avant la capture ; plus de chemins, moins de bruit",
        "Trazado de caminos: cuántos caminos de luz reunir por píxel antes de la captura; más caminos, menos ruido",
        "パストレーシング：キャプチャ前にピクセルごとに集める光路の数。多いほどノイズが減ります",
        "路径追踪：截图前每像素收集多少条光路；越多噪点越少"),
    "Not needed: this renderer traces the sky light itself": (
        "Не нужно: этот рендер сам трассирует свет неба", "Не потрібно: цей рендер сам трасує світло неба",
        "Nicht nötig: dieser Renderer verfolgt das Himmelslicht selbst",
        "Inutile : ce rendu trace lui-même la lumière du ciel", "No hace falta: este renderizador traza la luz del cielo",
        "不要：このレンダラーは空の光を自分でトレースします", "不需要：该渲染器自行追踪天空光"),
    "X-Ray: path tracing %dx%d, %d paths per pixel…": (
        "X-Ray: трассировка пути %dx%d, путей на пиксель: %d…", "X-Ray: трасування шляху %dx%d, шляхів на піксель: %d…",
        "X-Ray: Path Tracing %dx%d, %d Pfade pro Pixel…", "X-Ray : tracé de chemins %dx%d, %d chemins par pixel…",
        "X-Ray: trazado de caminos %dx%d, %d caminos por píxel…", "X-Ray：パストレーシング %dx%d、1 ピクセル %d パス…",
        "X-Ray：路径追踪 %dx%d，每像素 %d 条路径…"),
    "OpenGL": ("OpenGL",) * 7,
    "OLR": ("OLR",) * 7,
    "OLR host": ("Хост OLR", "Хост OLR", "OLR-Host", "Hôte OLR", "Host de OLR", "OLR ホスト", "OLR 宿主"),
    "XR_3DA.exe in runtime/olr-3.0/bin made by build.bat -Exhibit olr-3.0 (resources come from the installed "
    "Oblivion Lost Remake). Empty: next to the SoC host": (
        "XR_3DA.exe в runtime/olr-3.0/bin из build.bat -Exhibit olr-3.0 (ресурсы — из установленной Oblivion Lost "
        "Remake). Пусто — рядом с хостом ТЧ",
        "XR_3DA.exe у runtime/olr-3.0/bin з build.bat -Exhibit olr-3.0 (ресурси — зі встановленої Oblivion Lost "
        "Remake). Порожньо — поруч з хостом ТЧ",
        "XR_3DA.exe in runtime/olr-3.0/bin aus build.bat -Exhibit olr-3.0 (Ressourcen aus dem installierten "
        "Oblivion Lost Remake). Leer: neben dem SoC-Host",
        "XR_3DA.exe dans runtime/olr-3.0/bin produit par build.bat -Exhibit olr-3.0 (ressources tirées d'Oblivion "
        "Lost Remake installé). Vide : à côté de l'hôte SoC",
        "XR_3DA.exe en runtime/olr-3.0/bin creado por build.bat -Exhibit olr-3.0 (recursos de Oblivion Lost Remake "
        "instalado). Vacío: junto al host de SoC",
        "build.bat -Exhibit olr-3.0 が作る runtime/olr-3.0/bin の XR_3DA.exe（リソースはインストール済みの Oblivion Lost "
        "Remake から）。空なら SoC ホストの隣",
        "build.bat -Exhibit olr-3.0 生成的 runtime/olr-3.0/bin 中的 XR_3DA.exe（资源来自已安装的 Oblivion Lost Remake）。"
        "留空：SoC 宿主旁边"),
    "Oblivion Lost Remake engine (X-Ray 1.0 mod), DX9": (
        "Движок Oblivion Lost Remake (мод X-Ray 1.0), DX9", "Рушій Oblivion Lost Remake (мод X-Ray 1.0), DX9",
        "Oblivion-Lost-Remake-Engine (X-Ray-1.0-Mod), DX9", "Moteur d'Oblivion Lost Remake (mod de X-Ray 1.0), DX9",
        "Motor de Oblivion Lost Remake (mod de X-Ray 1.0), DX9", "Oblivion Lost Remake エンジン（X-Ray 1.0 の MOD）、DX9",
        "Oblivion Lost Remake 引擎（X-Ray 1.0 模组），DX9"),
    "Oblivion Lost Remake: OLR engine on X-Ray 1.0 (R1, R2)": (
        "Oblivion Lost Remake: движок OLR на X-Ray 1.0 (R1, R2)", "Oblivion Lost Remake: рушій OLR на X-Ray 1.0 (R1, R2)",
        "Oblivion Lost Remake: OLR-Engine auf X-Ray 1.0 (R1, R2)", "Oblivion Lost Remake : moteur OLR sur X-Ray 1.0 (R1, R2)",
        "Oblivion Lost Remake: motor OLR sobre X-Ray 1.0 (R1, R2)", "Oblivion Lost Remake：X-Ray 1.0 ベースの OLR エンジン（R1、R2）",
        "Oblivion Lost Remake：基于 X-Ray 1.0 的 OLR 引擎（R1、R2）"),
    "X-Ray 2.0": ("X-Ray 2.0",) * 7,
    "DX11": ("DX11",) * 7,
    "S.T.A.L.K.E.R. 2 prototype engine (2011), DX11": (
        "Движок прототипа S.T.A.L.K.E.R. 2 (2011), DX11", "Рушій прототипу S.T.A.L.K.E.R. 2 (2011), DX11",
        "Engine des S.T.A.L.K.E.R.-2-Prototyps (2011), DX11", "Moteur du prototype de S.T.A.L.K.E.R. 2 (2011), DX11",
        "Motor del prototipo de S.T.A.L.K.E.R. 2 (2011), DX11", "S.T.A.L.K.E.R. 2 プロトタイプのエンジン（2011年）、DX11",
        "S.T.A.L.K.E.R. 2 原型引擎（2011），DX11"),
    "X-Ray 2.0 renderer: Direct3D 11, deferred (2011)": (
        "Рендер X-Ray 2.0: Direct3D 11, отложенное освещение (2011)", "Рендер X-Ray 2.0: Direct3D 11, відкладене освітлення (2011)",
        "Renderer von X-Ray 2.0: Direct3D 11, Deferred Shading (2011)", "Moteur de rendu de X-Ray 2.0 : Direct3D 11, rendu différé (2011)",
        "Renderizador de X-Ray 2.0: Direct3D 11, sombreado diferido (2011)", "X-Ray 2.0 のレンダラー：Direct3D 11、ディファード（2011年）",
        "X-Ray 2.0 渲染器：Direct3D 11，延迟着色（2011）"),
    "Development builds": (
        "Билды разработки", "Білди розробки", "Entwicklungsbuilds", "Builds de développement", "Builds de desarrollo",
        "開発ビルド", "开发版"),
    "Folder with the hosts of the 2002-2006 builds (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) made by build.bat -Exhibit <build>. "
    "Empty: next to the SoC host": (
        "Папка с хостами билдов 2002–2006 годов (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) из build.bat -Exhibit <билд>. "
        "Пусто — рядом с хостом ТЧ",
        "Папка з хостами білдів 2002–2006 років (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) з build.bat -Exhibit <білд>. "
        "Порожньо — поруч з хостом ТЧ",
        "Ordner mit den Hosts der Builds von 2002–2006 (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) aus build.bat -Exhibit <Build>. "
        "Leer: neben dem SoC-Host",
        "Dossier des hôtes des builds de 2002-2006 (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) produits par build.bat -Exhibit <build>. "
        "Vide : à côté de l'hôte SoC",
        "Carpeta con los hosts de los builds de 2002-2006 (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) creados por "
        "build.bat -Exhibit <build>. Vacío: junto al host de SoC",
        "build.bat -Exhibit <ビルド> が作る2002～2006年のビルド（build-1097、build-1098、no-1102、no-1105、no-1125、build-1114、build-1096、no-1109、no-1121、no-1139、build-1154、no-1189、no-1212、build-1230、build-1233、build-1254、build-1265、no-1277、no-1476、no-1485、build-1465、no-1488、no-1468-apr、no-1479、no-1490-apr、build-1469、build-1472、no-1490-may、no-1468-jul、build-1475、no-1482、build-1510、build-1512、build-1537、build-1558、build-1569、build-1580、no-1595、build-1610、build-1616、build-1623、build-1629、build-1632、no-1640、no-1834、no-1844、build-1851、build-1828、build-1829、build-1834、build-1835、build-1844、build-1849、no-1849、no-1828、no-1840、no-1853、build-1833、build-1834-may、no-1835、build-1842、build-1850、no-1841、build-1865、build-1893、build-1902、build-1911、build-1917、build-1925、build-1935、build-1936、build-1964、build-1971、build-1994、build-2008、build-2212、build-2218、no-2194、no-2205-feb、no-2205-mar、build-2205、build-2215、build-2217、build-2232、no-2246、no-2265、build-2307、no-2365、no-2566、no-2562、build-2571、build-2559、build-2588、build-2590）のホストのフォルダー。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit <版本> 生成的 2002–2006 年各版本（build-1097、build-1098、no-1102、no-1105、no-1125、build-1114、build-1096、no-1109、no-1121、no-1139、build-1154、no-1189、no-1212、build-1230、build-1233、build-1254、build-1265、no-1277、no-1476、no-1485、build-1465、no-1488、no-1468-apr、no-1479、no-1490-apr、build-1469、build-1472、no-1490-may、no-1468-jul、build-1475、no-1482、build-1510、build-1512、build-1537、build-1558、build-1569、build-1580、no-1595、build-1610、build-1616、build-1623、build-1629、build-1632、no-1640、no-1834、no-1844、build-1851、build-1828、build-1829、build-1834、build-1835、build-1844、build-1849、no-1849、no-1828、no-1840、no-1853、build-1833、build-1834-may、no-1835、build-1842、build-1850、no-1841、build-1865、build-1893、build-1902、build-1911、build-1917、build-1925、build-1935、build-1936、build-1964、build-1971、build-1994、build-2008、build-2212、build-2218、no-2194、no-2205-feb、no-2205-mar、build-2205、build-2215、build-2217、build-2232、no-2246、no-2265、build-2307、no-2365、no-2566、no-2562、build-2571、build-2559、build-2588、build-2590）宿主所在的文件夹。"
        "留空：SoC 宿主旁边"),
    "Post-process: blur": (
        "Постобработка: размытие", "Постобробка: розмиття", "Nachbearbeitung: Unschärfe", "Post-traitement : flou",
        "Posprocesado: desenfoque", "ポストプロセス：ぼかし", "后期处理：模糊"),
    "Post-process: black and white": (
        "Постобработка: чёрно-белый кадр", "Постобробка: чорно-білий кадр", "Nachbearbeitung: Schwarzweiß",
        "Post-traitement : noir et blanc", "Posprocesado: blanco y negro", "ポストプロセス：白黒", "后期处理：黑白"),
    "S.T.A.L.K.E.R. development builds, 2002 (DX8)": (
        "Билды разработки S.T.A.L.K.E.R., 2002 (DX8)", "Білди розробки S.T.A.L.K.E.R., 2002 (DX8)",
        "Entwicklungsbuilds von S.T.A.L.K.E.R., 2002 (DX8)", "Builds de développement de S.T.A.L.K.E.R., 2002 (DX8)",
        "Builds de desarrollo de S.T.A.L.K.E.R., 2002 (DX8)", "S.T.A.L.K.E.R. 開発ビルド、2002年（DX8）",
        "S.T.A.L.K.E.R. 开发版，2002（DX8）"),
    "X-Ray 2.0 host": ("Хост X-Ray 2.0", "Хост X-Ray 2.0", "X-Ray-2.0-Host", "Hôte X-Ray 2.0", "Host de X-Ray 2.0",
                       "X-Ray 2.0 ホスト", "X-Ray 2.0 宿主"),
    "xrb-xray2.exe in runtime/xray-2.0/xr2-dsgn/build/x64 made by build.bat -Exhibit xray-2.0 (resources come from "
    "the archive of the 2011 prototype). Empty: next to the SoC host": (
        "xrb-xray2.exe в runtime/xray-2.0/xr2-dsgn/build/x64 из build.bat -Exhibit xray-2.0 (ресурсы — из архива "
        "прототипа 2011 года). Пусто — рядом с хостом ТЧ",
        "xrb-xray2.exe у runtime/xray-2.0/xr2-dsgn/build/x64 з build.bat -Exhibit xray-2.0 (ресурси — з архіву "
        "прототипу 2011 року). Порожньо — поруч з хостом ТЧ",
        "xrb-xray2.exe in runtime/xray-2.0/xr2-dsgn/build/x64 aus build.bat -Exhibit xray-2.0 (Ressourcen aus dem "
        "Archiv des Prototyps von 2011). Leer: neben dem SoC-Host",
        "xrb-xray2.exe dans runtime/xray-2.0/xr2-dsgn/build/x64 produit par build.bat -Exhibit xray-2.0 (ressources "
        "tirées de l'archive du prototype de 2011). Vide : à côté de l'hôte SoC",
        "xrb-xray2.exe en runtime/xray-2.0/xr2-dsgn/build/x64 creado por build.bat -Exhibit xray-2.0 (recursos del "
        "archivo del prototipo de 2011). Vacío: junto al host de SoC",
        "build.bat -Exhibit xray-2.0 が作る runtime/xray-2.0/xr2-dsgn/build/x64 の xrb-xray2.exe（リソースは 2011年の"
        "プロトタイプのアーカイブから）。空なら SoC ホストの隣",
        "build.bat -Exhibit xray-2.0 生成的 runtime/xray-2.0/xr2-dsgn/build/x64 中的 xrb-xray2.exe（资源来自 2011 年原型的"
        "存档）。留空：SoC 宿主旁边"),
    "X-Ray 2.0: S.T.A.L.K.E.R. 2 prototype, 2011 (DX11)": (
        "X-Ray 2.0: прототип S.T.A.L.K.E.R. 2, 2011 (DX11)", "X-Ray 2.0: прототип S.T.A.L.K.E.R. 2, 2011 (DX11)",
        "X-Ray 2.0: Prototyp von S.T.A.L.K.E.R. 2, 2011 (DX11)", "X-Ray 2.0 : prototype de S.T.A.L.K.E.R. 2, 2011 (DX11)",
        "X-Ray 2.0: prototipo de S.T.A.L.K.E.R. 2, 2011 (DX11)", "X-Ray 2.0：S.T.A.L.K.E.R. 2 プロトタイプ、2011年（DX11）",
        "X-Ray 2.0：S.T.A.L.K.E.R. 2 原型，2011（DX11）"),
    "%s not found: host not built by build.ps1?": (
        "нет %s — хост не из build.ps1?", "немає %s — хост не з build.ps1?", "%s nicht gefunden: Host nicht von build.ps1 erstellt?",
        "%s introuvable : hôte non construit par build.ps1 ?", "no se encontró %s: ¿host no creado por build.ps1?",
        "%s がありません：build.ps1 で作ったホストではない？", "未找到 %s：宿主不是由 build.ps1 生成？"),
    "Lost Alpha host": ("Хост Lost Alpha", "Хост Lost Alpha", "Lost-Alpha-Host", "Hôte Lost Alpha", "Host de Lost Alpha",
                        "Lost Alpha ホスト", "Lost Alpha 宿主"),
    "XR_3DA.exe in runtime/lost-alpha/bin made by build.bat -Exhibit lost-alpha (resources come from the archives of "
    "the installed game). Empty: next to the SoC host": (
        "XR_3DA.exe в runtime/lost-alpha/bin из build.bat -Exhibit lost-alpha (ресурсы — из архивов установленной игры). "
        "Пусто — рядом с хостом ТЧ",
        "XR_3DA.exe у runtime/lost-alpha/bin з build.bat -Exhibit lost-alpha (ресурси — з архівів встановленої гри). "
        "Порожньо — поруч з хостом ТЧ",
        "XR_3DA.exe in runtime/lost-alpha/bin aus build.bat -Exhibit lost-alpha (Ressourcen aus den Archiven des "
        "installierten Spiels). Leer: neben dem SoC-Host",
        "XR_3DA.exe dans runtime/lost-alpha/bin produit par build.bat -Exhibit lost-alpha (ressources tirées des archives "
        "du jeu installé). Vide : à côté de l'hôte SoC",
        "XR_3DA.exe en runtime/lost-alpha/bin creado por build.bat -Exhibit lost-alpha (recursos de los archivos del "
        "juego instalado). Vacío: junto al host de SoC",
        "build.bat -Exhibit lost-alpha が作る runtime/lost-alpha/bin の XR_3DA.exe（リソースはインストール済みゲームのアーカイブから）。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit lost-alpha 生成的 runtime/lost-alpha/bin 中的 XR_3DA.exe（资源来自已安装游戏的存档）。留空：SoC 宿主旁边"),
    "S.T.A.L.K.E.R.: Lost Alpha (engine of 2014), DX9/DX10": (
        "S.T.A.L.K.E.R.: Lost Alpha (движок 2014 г.), DX9/DX10", "S.T.A.L.K.E.R.: Lost Alpha (рушій 2014 р.), DX9/DX10",
        "S.T.A.L.K.E.R.: Lost Alpha (Engine von 2014), DX9/DX10", "S.T.A.L.K.E.R. : Lost Alpha (moteur de 2014), DX9/DX10",
        "S.T.A.L.K.E.R.: Lost Alpha (motor de 2014), DX9/DX10", "S.T.A.L.K.E.R.: Lost Alpha（2014 年のエンジン）、DX9/DX10",
        "S.T.A.L.K.E.R.: Lost Alpha（2014 年引擎），DX9/DX10"),
    "Lost Alpha: engine of 2014 on X-Ray 1.0 (R1, R2, R3)": (
        "Lost Alpha: движок 2014 г. на X-Ray 1.0 (R1, R2, R3)", "Lost Alpha: рушій 2014 р. на X-Ray 1.0 (R1, R2, R3)",
        "Lost Alpha: Engine von 2014 auf X-Ray 1.0 (R1, R2, R3)", "Lost Alpha : moteur de 2014 sur X-Ray 1.0 (R1, R2, R3)",
        "Lost Alpha: motor de 2014 sobre X-Ray 1.0 (R1, R2, R3)", "Lost Alpha：X-Ray 1.0 ベースの 2014 年エンジン（R1、R2、R3）",
        "Lost Alpha：基于 X-Ray 1.0 的 2014 年引擎（R1、R2、R3）"),
    "Lost Alpha DC host": ("Хост Lost Alpha DC", "Хост Lost Alpha DC", "Lost-Alpha-DC-Host", "Hôte Lost Alpha DC",
                           "Host de Lost Alpha DC", "Lost Alpha DC ホスト", "Lost Alpha DC 宿主"),
    "XR_3DA.exe in runtime/lost-alpha-dc/bin made by build.bat -Exhibit lost-alpha-dc (resources come from the "
    "installed Developer's Cut). Empty: next to the SoC host": (
        "XR_3DA.exe в runtime/lost-alpha-dc/bin из build.bat -Exhibit lost-alpha-dc (ресурсы — из установленной "
        "Developer's Cut). Пусто — рядом с хостом ТЧ",
        "XR_3DA.exe у runtime/lost-alpha-dc/bin з build.bat -Exhibit lost-alpha-dc (ресурси — з встановленої "
        "Developer's Cut). Порожньо — поруч з хостом ТЧ",
        "XR_3DA.exe in runtime/lost-alpha-dc/bin aus build.bat -Exhibit lost-alpha-dc (Ressourcen aus dem "
        "installierten Developer's Cut). Leer: neben dem SoC-Host",
        "XR_3DA.exe dans runtime/lost-alpha-dc/bin produit par build.bat -Exhibit lost-alpha-dc (ressources du "
        "Developer's Cut installé). Vide : à côté de l'hôte SoC",
        "XR_3DA.exe en runtime/lost-alpha-dc/bin creado por build.bat -Exhibit lost-alpha-dc (recursos del "
        "Developer's Cut instalado). Vacío: junto al host de SoC",
        "build.bat -Exhibit lost-alpha-dc が作る runtime/lost-alpha-dc/bin の XR_3DA.exe（リソースはインストール済みの "
        "Developer's Cut から）。空なら SoC ホストの隣",
        "build.bat -Exhibit lost-alpha-dc 生成的 runtime/lost-alpha-dc/bin 中的 XR_3DA.exe（资源来自已安装的 "
        "Developer's Cut）。留空：SoC 宿主旁边"),
    "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (engine 1.4007, 2018), DX9/DX10/DX11": (
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (движок 1.4007, 2018), DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (рушій 1.4007, 2018), DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (Engine 1.4007, 2018), DX9/DX10/DX11",
        "S.T.A.L.K.E.R. : Lost Alpha Developer's Cut (moteur 1.4007, 2018), DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (motor 1.4007, 2018), DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut（エンジン 1.4007、2018 年）、DX9/DX10/DX11",
        "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut（引擎 1.4007，2018），DX9/DX10/DX11"),
    "Lost Alpha DC: Developer's Cut engine 1.4007 (R1, R2, R3, R4)": (
        "Lost Alpha DC: движок Developer's Cut 1.4007 (R1, R2, R3, R4)",
        "Lost Alpha DC: рушій Developer's Cut 1.4007 (R1, R2, R3, R4)",
        "Lost Alpha DC: Engine des Developer's Cut 1.4007 (R1, R2, R3, R4)",
        "Lost Alpha DC : moteur du Developer's Cut 1.4007 (R1, R2, R3, R4)",
        "Lost Alpha DC: motor del Developer's Cut 1.4007 (R1, R2, R3, R4)",
        "Lost Alpha DC：Developer's Cut エンジン 1.4007（R1、R2、R3、R4）",
        "Lost Alpha DC：Developer's Cut 引擎 1.4007（R1、R2、R3、R4）"),
    "IX-Ray host": ("Хост IX-Ray", "Хост IX-Ray", "IX-Ray-Host", "Hôte IX-Ray", "Host de IX-Ray",
                    "IX-Ray ホスト", "IX-Ray 宿主"),
    "xrEngine.exe in runtime/ixray-1.6/bin made by build.bat -Exhibit ixray-1.6 (x64; Call of Pripyat resources). "
    "Empty: next to the SoC host": (
        "xrEngine.exe в runtime/ixray-1.6/bin из build.bat -Exhibit ixray-1.6 (x64; ресурсы Зова Припяти). "
        "Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/ixray-1.6/bin з build.bat -Exhibit ixray-1.6 (x64; ресурси Поклику Прип'яті). "
        "Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/ixray-1.6/bin aus build.bat -Exhibit ixray-1.6 (x64; Call-of-Pripyat-Ressourcen). "
        "Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/ixray-1.6/bin produit par build.bat -Exhibit ixray-1.6 (x64 ; ressources de Call "
        "of Pripyat). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/ixray-1.6/bin creado por build.bat -Exhibit ixray-1.6 (x64; recursos de Call of "
        "Pripyat). Vacío: junto al host de SoC",
        "build.bat -Exhibit ixray-1.6 が作る runtime/ixray-1.6/bin の xrEngine.exe（x64、Call of Pripyat のリソース）。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit ixray-1.6 生成的 runtime/ixray-1.6/bin 中的 xrEngine.exe（x64，普里皮亚季的召唤资源）。"
        "留空：SoC 宿主旁边"),
    "IX-Ray 1.6: x64 engine on Call of Pripyat (R1, R2, R4)": (
        "IX-Ray 1.6: движок x64 на Зове Припяти (R1, R2, R4)", "IX-Ray 1.6: рушій x64 на Поклику Прип'яті (R1, R2, R4)",
        "IX-Ray 1.6: x64-Engine auf Call of Pripyat (R1, R2, R4)", "IX-Ray 1.6 : moteur x64 sur Call of Pripyat (R1, R2, R4)",
        "IX-Ray 1.6: motor x64 sobre Call of Pripyat (R1, R2, R4)", "IX-Ray 1.6：Call of Pripyat ベースの x64 エンジン（R1、R2、R4）",
        "IX-Ray 1.6：基于普里皮亚季的召唤的 x64 引擎（R1、R2、R4）"),
    "IX-Ray 1.6 (x64) on Call of Pripyat data: DX9 and DX11": (
        "IX-Ray 1.6 (x64) на данных Зова Припяти: DX9 и DX11", "IX-Ray 1.6 (x64) на даних Поклику Прип'яті: DX9 і DX11",
        "IX-Ray 1.6 (x64) mit Call-of-Pripyat-Daten: DX9 und DX11",
        "IX-Ray 1.6 (x64) avec les données de Call of Pripyat : DX9 et DX11",
        "IX-Ray 1.6 (x64) con los datos de Call of Pripyat: DX9 y DX11",
        "IX-Ray 1.6（x64）、Call of Pripyat のデータ：DX9 と DX11", "IX-Ray 1.6（x64），使用普里皮亚季的召唤数据：DX9 和 DX11"),
    "OpenXRay host": ("Хост OpenXRay", "Хост OpenXRay", "OpenXRay-Host", "Hôte OpenXRay", "Host de OpenXRay",
                      "OpenXRay ホスト", "OpenXRay 宿主"),
    "xrEngine.exe in runtime/openxray/bin made by build.bat -Exhibit openxray (x64; uses the CoP exhibit's game data). "
    "Empty: next to the SoC host": (
        "xrEngine.exe в runtime/openxray/bin из build.bat -Exhibit openxray (x64; данные игры — экспоната ЗП). "
        "Пусто — рядом с хостом ТЧ",
        "xrEngine.exe у runtime/openxray/bin з build.bat -Exhibit openxray (x64; дані гри — експоната ПП). "
        "Порожньо — поруч з хостом ТЧ",
        "xrEngine.exe in runtime/openxray/bin aus build.bat -Exhibit openxray (x64; Spieldaten des CoP-Exponats). "
        "Leer: neben dem SoC-Host",
        "xrEngine.exe dans runtime/openxray/bin produit par build.bat -Exhibit openxray (x64 ; données de jeu de "
        "l'exposition CoP). Vide : à côté de l'hôte SoC",
        "xrEngine.exe en runtime/openxray/bin creado por build.bat -Exhibit openxray (x64; datos del juego de la "
        "exposición CoP). Vacío: junto al host de SoC",
        "build.bat -Exhibit openxray が作る runtime/openxray/bin の xrEngine.exe（x64、ゲームデータは CoP の展示物）。"
        "空なら SoC ホストの隣",
        "build.bat -Exhibit openxray 生成的 runtime/openxray/bin 中的 xrEngine.exe（x64；游戏数据来自 CoP 展品）。"
        "留空：SoC 宿主旁边"),
    "OpenXRay: xray-16 dev, x64 (R2a-R4 on DX11, OpenGL)": (
        "OpenXRay: xray-16 dev, x64 (R2a–R4 на DX11, OpenGL)", "OpenXRay: xray-16 dev, x64 (R2a–R4 на DX11, OpenGL)",
        "OpenXRay: xray-16 dev, x64 (R2a–R4 mit DX11, OpenGL)", "OpenXRay : xray-16 dev, x64 (R2a–R4 sous DX11, OpenGL)",
        "OpenXRay: xray-16 dev, x64 (R2a–R4 en DX11, OpenGL)", "OpenXRay：xray-16 dev、x64（DX11 の R2a〜R4、OpenGL）",
        "OpenXRay：xray-16 dev，x64（DX11 上的 R2a–R4，OpenGL）"),
    "OpenXRay (xray-16 dev, x64) on Call of Pripyat data: DX11 and OpenGL": (
        "OpenXRay (xray-16 dev, x64) на данных Зова Припяти: DX11 и OpenGL",
        "OpenXRay (xray-16 dev, x64) на даних Поклику Прип'яті: DX11 і OpenGL",
        "OpenXRay (xray-16 dev, x64) mit Call-of-Pripyat-Daten: DX11 und OpenGL",
        "OpenXRay (xray-16 dev, x64) avec les données de Call of Pripyat : DX11 et OpenGL",
        "OpenXRay (xray-16 dev, x64) con los datos de Call of Pripyat: DX11 y OpenGL",
        "OpenXRay（xray-16 dev、x64）、Call of Pripyat のデータ：DX11 と OpenGL",
        "OpenXRay（xray-16 dev，x64），使用普里皮亚季的召唤数据：DX11 和 OpenGL"),
    "OpenXRay's OpenGL renderer (R2.5-R4 features)": (
        "Рендер OpenGL из OpenXRay (возможности R2.5–R4)", "Рендер OpenGL з OpenXRay (можливості R2.5–R4)",
        "OpenGL-Renderer von OpenXRay (Funktionen von R2.5–R4)", "Moteur OpenGL d'OpenXRay (fonctions R2.5–R4)",
        "Renderizador OpenGL de OpenXRay (funciones de R2.5–R4)", "OpenXRay の OpenGL レンダラー（R2.5〜R4 の機能）",
        "OpenXRay 的 OpenGL 渲染器（R2.5–R4 功能）"),
    "SoC game (optional)": ("Игра ТЧ (необязательно)", "Гра ТЧ (необов'язково)", "SoC-Spiel (optional)",
                            "Jeu SoC (facultatif)", "Juego SoC (opcional)", "SoC ゲーム（任意）", "SoC 游戏（可选）"),
    "SoC game folder with fsgame.ltx, to use its textures and levels. Empty: only the resources from the sources": (
        "Каталог игры ТЧ с fsgame.ltx — взять её текстуры и уровни. Пусто — только ресурсы из исходников",
        "Тека гри ТЧ з fsgame.ltx — взяти її текстури й рівні. Порожньо — лише ресурси з вихідних кодів",
        "SoC-Spielordner mit fsgame.ltx, um dessen Texturen und Level zu nutzen. Leer: nur Ressourcen aus den Quellen",
        "Dossier du jeu SoC avec fsgame.ltx, pour utiliser ses textures et niveaux. Vide : seulement les ressources des sources",
        "Carpeta del juego SoC con fsgame.ltx, para usar sus texturas y niveles. Vacío: solo los recursos de las fuentes",
        "fsgame.ltx のある SoC ゲームフォルダー（テクスチャとレベルを使用）。空ならソースのリソースのみ",
        "包含 fsgame.ltx 的 SoC 游戏文件夹，用于其纹理和关卡。留空：仅使用源码中的资源"),
    "Host data": ("Данные хоста", "Дані хоста", "Host-Daten", "Données de l'hôte", "Datos del host",
                  "ホストのデータ", "宿主数据"),
    "Only with a game: the host's own $app_data_root$ (user.ltx, logs), a path without spaces. Empty: xrb_appdata next to xrEngine.exe": (
        "Только с игрой: свой $app_data_root$ хоста (user.ltx, логи), путь без пробелов. Пусто — xrb_appdata рядом с xrEngine.exe",
        "Лише з грою: власний $app_data_root$ хоста (user.ltx, журнали), шлях без пробілів. Порожньо — xrb_appdata поруч з xrEngine.exe",
        "Nur mit Spiel: eigenes $app_data_root$ des Hosts (user.ltx, Logs), Pfad ohne Leerzeichen. Leer: xrb_appdata neben xrEngine.exe",
        "Uniquement avec un jeu : $app_data_root$ propre à l'hôte (user.ltx, journaux), chemin sans espaces. Vide : xrb_appdata à côté de xrEngine.exe",
        "Solo con un juego: $app_data_root$ propio del host (user.ltx, registros), ruta sin espacios. Vacío: xrb_appdata junto a xrEngine.exe",
        "ゲーム使用時のみ：ホスト専用の $app_data_root$（user.ltx、ログ）、空白なしのパス。空なら xrEngine.exe の隣の xrb_appdata",
        "仅用于游戏：宿主自己的 $app_data_root$（user.ltx、日志），路径不能含空格。留空：xrEngine.exe 旁的 xrb_appdata"),
    "Host": ("Хост", "Хост", "Host", "Hôte", "Host", "ホスト", "宿主"),
    "Launch": ("Запускать", "Запускати", "Starten", "Lancer", "Iniciar", "起動する", "启动"),
    "The add-on starts and closes the host itself": (
        "Аддон сам запускает и закрывает хост", "Додаток сам запускає й закриває хост",
        "Das Add-on startet und beendet den Host selbst", "L'extension lance et ferme l'hôte elle-même",
        "El complemento inicia y cierra el host por sí mismo", "アドオンがホストを自動で起動・終了します",
        "插件自行启动和关闭宿主"),
    "Attach": ("Подключаться", "Підключатися", "Verbinden", "Se connecter", "Conectar", "接続する", "连接"),
    "The host is already running (debugging, tools/fake_host.py)": (
        "Хост уже запущен (отладка, tools/fake_host.py)", "Хост уже запущено (налагодження, tools/fake_host.py)",
        "Der Host läuft bereits (Debugging, tools/fake_host.py)", "L'hôte tourne déjà (débogage, tools/fake_host.py)",
        "El host ya está en marcha (depuración, tools/fake_host.py)", "ホストは起動済み（デバッグ、tools/fake_host.py）",
        "宿主已在运行（调试，tools/fake_host.py）"),
    "Port": ("Порт", "Порт", "Port", "Port", "Puerto", "ポート", "端口"),
    "Show engine window": ("Показывать окно движка", "Показувати вікно рушія", "Engine-Fenster anzeigen",
                           "Afficher la fenêtre du moteur", "Mostrar la ventana del motor", "エンジンのウィンドウを表示",
                           "显示引擎窗口"),
    "The -xrb_show switch, for debugging": (
        "Ключ -xrb_show: для отладки", "Ключ -xrb_show: для налагодження", "Schalter -xrb_show, zum Debuggen",
        "Option -xrb_show, pour le débogage", "Opción -xrb_show, para depurar", "-xrb_show スイッチ（デバッグ用）",
        "-xrb_show 开关，用于调试"),
    "Extra arguments": ("Доп. ключи", "Дод. ключі", "Zusätzliche Argumente", "Arguments supplémentaires",
                        "Argumentos adicionales", "追加の引数", "附加参数"),
    "Additional engine command-line switches": (
        "Дополнительные ключи командной строки движка", "Додаткові ключі командного рядка рушія",
        "Zusätzliche Kommandozeilenschalter der Engine", "Options supplémentaires de la ligne de commande du moteur",
        "Opciones adicionales de línea de comandos del motor", "エンジンの追加コマンドラインスイッチ", "引擎的附加命令行开关"),
    "X-Ray 1.0: Shadow of Chernobyl (R1, R2)": (
        "X-Ray 1.0 — Тень Чернобыля (R1, R2)", "X-Ray 1.0 — Тінь Чорнобиля (R1, R2)",
        "X-Ray 1.0: Shadow of Chernobyl (R1, R2)", "X-Ray 1.0 : Shadow of Chernobyl (R1, R2)",
        "X-Ray 1.0: Shadow of Chernobyl (R1, R2)", "X-Ray 1.0：Shadow of Chernobyl（R1、R2）",
        "X-Ray 1.0：切尔诺贝利的阴影（R1、R2）"),
    "Current: %s": ("Сейчас: %s", "Зараз: %s", "Aktuell: %s", "Actuel : %s", "Actual: %s", "現在：%s", "当前：%s"),

    # панель и операторы
    "Start host": ("Запустить хост", "Запустити хост", "Host starten", "Lancer l'hôte", "Iniciar host",
                   "ホストを起動", "启动宿主"),
    "Start the engine of the selected version and load the level": (
        "Запустить движок выбранной версии и загрузить уровень", "Запустити рушій вибраної версії та завантажити рівень",
        "Die Engine der gewählten Version starten und den Level laden",
        "Lancer le moteur de la version choisie et charger le niveau",
        "Iniciar el motor de la versión elegida y cargar el nivel", "選択したバージョンのエンジンを起動してレベルを読み込む",
        "启动所选版本的引擎并加载关卡"),
    "Stop": ("Остановить", "Зупинити", "Stoppen", "Arrêter", "Detener", "停止", "停止"),
    "Close the engine host": ("Закрыть хост движка", "Закрити хост рушія", "Den Engine-Host beenden",
                              "Fermer l'hôte du moteur", "Cerrar el host del motor", "エンジンのホストを閉じる",
                              "关闭引擎宿主"),
    "Restart": ("Перезапустить", "Перезапустити", "Neu starten", "Redémarrer", "Reiniciar", "再起動", "重启"),
    "Restart the engine host": ("Перезапустить хост движка", "Перезапустити хост рушія", "Den Engine-Host neu starten",
                                "Redémarrer l'hôte du moteur", "Reiniciar el host del motor", "エンジンのホストを再起動",
                                "重启引擎宿主"),
    "Game graphics": ("Графика игры", "Графіка гри", "Spielgrafik", "Graphismes du jeu", "Gráficos del juego",
                      "ゲームのグラフィック", "游戏画面"),
    "Read from game": ("Прочитать из игры", "Прочитати з гри", "Aus dem Spiel lesen", "Lire depuis le jeu",
                       "Leer del juego", "ゲームから読み込む", "从游戏读取"),
    "Ask the running engine for its graphics menu (items, ranges, current values)": (
        "Запросить у запущенного движка его меню графики (пункты, пределы, текущие значения)",
        "Запитати у запущеного рушія його меню графіки (пункти, межі, поточні значення)",
        "Die laufende Engine nach ihrem Grafikmenü fragen (Einträge, Bereiche, aktuelle Werte)",
        "Demander au moteur lancé son menu graphique (options, plages, valeurs actuelles)",
        "Pedir al motor en marcha su menú de gráficos (opciones, rangos, valores actuales)",
        "起動中のエンジンにグラフィックメニュー（項目・範囲・現在値）を問い合わせる",
        "向运行中的引擎读取其画面菜单（选项、范围、当前值）"),
    "The list comes from the game menu: start the host": (
        "Список берётся из меню игры: запустите хост", "Список береться з меню гри: запустіть хост",
        "Die Liste stammt aus dem Spielmenü: Host starten", "La liste vient du menu du jeu : lancez l'hôte",
        "La lista viene del menú del juego: inicie el host", "一覧はゲームのメニューから取得します：ホストを起動してください",
        "列表来自游戏菜单：请启动主机"),
    "Advanced": ("Дополнительно", "Додатково", "Erweitert", "Avancé", "Avanzado", "詳細", "高级"),
    "Value": ("Значение", "Значення", "Wert", "Valeur", "Valor", "値", "值"),
    "Restart icon: applied by restarting the engine; screen icon: by resetting the device": (
        "Значок перезапуска: применяется перезапуском движка; значок экрана: пересозданием устройства",
        "Значок перезапуску: застосовується перезапуском рушія; значок екрана: перестворенням пристрою",
        "Neustart-Symbol: wird per Engine-Neustart übernommen; Bildschirm-Symbol: per Geräte-Reset",
        "Icône de redémarrage : appliqué en redémarrant le moteur ; icône d'écran : en réinitialisant le périphérique",
        "Icono de reinicio: se aplica reiniciando el motor; icono de pantalla: reiniciando el dispositivo",
        "再起動アイコン：エンジンの再起動で適用、画面アイコン：デバイスのリセットで適用",
        "重启图标：重启引擎后生效；屏幕图标：重置设备后生效"),
    # запечённый hemi (как xrLC)
    "Baked HEMI (like xrLC)": ("Запечённый HEMI (как xrLC)", "Запечений HEMI (як xrLC)", "Gebackenes HEMI (wie xrLC)",
                               "HEMI précalculé (comme xrLC)", "HEMI horneado (como xrLC)", "ベイク済みHEMI（xrLC同様）",
                               "烘焙 HEMI（同 xrLC）"),
    "Baked light and shadows": (
        "Запечённый свет и тени", "Запечене світло й тіні", "Gebackenes Licht und Schatten",
        "Lumière et ombres précalculées", "Luz y sombras horneadas", "ベイク済みの光と影", "烘焙光照与阴影"),
    "Bake sun, lamps and shadows into lightmaps and vertex colors before F12, like the level compiler of 2002: the "
    "renderer itself casts no shadows from static geometry. Off: meshes are dynamic models without shadows": (
        "Запекать солнце, лампы и тени в карты освещения и цвет вершин перед F12, как компилятор уровней 2002 года: сам "
        "рендер теней от статики не отбрасывает. Выключено: меши — динамические модели без теней",
        "Запікати сонце, лампи й тіні в карти освітлення та колір вершин перед F12, як компілятор рівнів 2002 року: сам "
        "рендер тіней від статики не відкидає. Вимкнено: меші — динамічні моделі без тіней",
        "Sonne, Lampen und Schatten vor F12 in Lightmaps und Vertexfarben backen, wie der Level-Compiler von 2002: Der "
        "Renderer selbst wirft keine Schatten statischer Geometrie. Aus: Meshes sind dynamische Modelle ohne Schatten",
        "Précalculer soleil, lampes et ombres dans des lightmaps et couleurs de sommets avant F12, comme le compilateur de "
        "niveaux de 2002 : le moteur ne projette pas d'ombres statiques. Désactivé : modèles dynamiques sans ombres",
        "Hornear sol, lámparas y sombras en mapas de luz y colores de vértice antes de F12, como el compilador de niveles de "
        "2002: el motor no proyecta sombras de lo estático. Desactivado: modelos dinámicos sin sombras",
        "F12の前に太陽・ランプ・影をライトマップと頂点カラーにベイクします（2002年のレベルコンパイラー同様）。レンダラー自体は静的な影を"
        "落としません。オフ：影のない動的モデル",
        "在 F12 之前将太阳、灯光和阴影烘焙到光照贴图与顶点色，如同 2002 年的关卡编译器：渲染器本身不产生静态阴影。关闭：无阴影的动态模型"),
    "Lightmap density": ("Плотность карты освещения", "Щільність карти освітлення", "Lightmap-Dichte",
                         "Densité des lightmaps", "Densidad del mapa de luz", "ライトマップ密度", "光照贴图密度"),
    "Lightmap pixels per meter: higher means sharper shadows, a longer bake and more video memory": (
        "Точек карты освещения на метр: больше — чётче тени, дольше запекание и больше видеопамяти",
        "Точок карти освітлення на метр: більше — чіткіші тіні, довше запікання й більше відеопам'яті",
        "Lightmap-Pixel pro Meter: mehr heißt schärfere Schatten, längeres Backen und mehr Videospeicher",
        "Pixels de lightmap par mètre : plus = ombres plus nettes, calcul plus long et plus de mémoire vidéo",
        "Píxeles del mapa de luz por metro: más da sombras más nítidas, más tiempo de horneado y más memoria de vídeo",
        "1メートルあたりのライトマップ画素数。大きいほど影が鮮明になり、ベイク時間とビデオメモリが増えます",
        "每米光照贴图像素数：越高阴影越清晰，烘焙更久，占用显存更多"),
    "Edge samples": ("Отсчётов на краю тени", "Відліків на краю тіні", "Kantenproben", "Échantillons de bord",
                     "Muestras de borde", "影の縁のサンプル数", "阴影边缘采样"),
    "Rays per lightmap pixel at shadow edges": (
        "Лучей на точку карты освещения на краю тени", "Променів на точку карти освітлення на краю тіні",
        "Strahlen pro Lightmap-Pixel an Schattenkanten", "Rayons par pixel de lightmap au bord des ombres",
        "Rayos por píxel del mapa de luz en los bordes de sombra", "影の縁でライトマップ1画素あたりに飛ばすレイ数",
        "阴影边缘每个光照贴图像素的光线数"),
    "Ambient light": ("Рассеянный свет", "Розсіяне світло", "Umgebungslicht", "Lumière ambiante", "Luz ambiental",
                      "環境光", "环境光"),
    "Light in the shadows (m_lm_amb_color of the level compiler)": (
        "Свет в тени (m_lm_amb_color компилятора уровней)", "Світло в тіні (m_lm_amb_color компілятора рівнів)",
        "Licht im Schatten (m_lm_amb_color des Level-Compilers)", "Lumière dans l'ombre (m_lm_amb_color du compilateur)",
        "Luz en la sombra (m_lm_amb_color del compilador de niveles)", "影の中の光（レベルコンパイラーの m_lm_amb_color）",
        "阴影中的光（关卡编译器的 m_lm_amb_color）"),
    "Sky rays": ("Лучей к небу", "Променів до неба", "Himmelsstrahlen", "Rayons vers le ciel", "Rayos al cielo",
                 "空へのレイ数", "天空光线数"),
    "Rays to the sky per point: darkens corners and covered places. The compiler of April 2002 had no such light: 0 "
    "gives its even shadow": (
        "Лучей к небу от каждой точки: затемняет углы и закрытые места. У компилятора апреля 2002 такого света не было: "
        "0 — его ровная тень",
        "Променів до неба від кожної точки: затемнює кути й закриті місця. У компілятора квітня 2002 такого світла не було: "
        "0 — його рівна тінь",
        "Strahlen zum Himmel pro Punkt: verdunkelt Ecken und Überdecktes. Der Compiler vom April 2002 kannte das nicht: 0 "
        "ergibt seinen gleichmäßigen Schatten",
        "Rayons vers le ciel par point : assombrit coins et endroits couverts. Le compilateur d'avril 2002 ne l'avait pas : "
        "0 donne son ombre uniforme",
        "Rayos al cielo por punto: oscurece esquinas y zonas cubiertas. El compilador de abril de 2002 no lo tenía: 0 da su "
        "sombra uniforme",
        "点ごとの空へのレイ数。隅や覆われた場所を暗くします。2002年4月のコンパイラーにはなく、0で当時の均一な影になります",
        "每点射向天空的光线数：使角落和遮蔽处变暗。2002 年 4 月的编译器没有这种光照：0 即其均匀阴影"),
    "X-Ray: baking light, %d%%…": (
        "X-Ray: запекание света, %d%%…", "X-Ray: запікання світла, %d%%…", "X-Ray: Licht wird gebacken, %d%%…",
        "X-Ray : calcul de la lumière, %d%%…", "X-Ray: horneando luz, %d%%…", "X-Ray：光をベイク中、%d%%…",
        "X-Ray：正在烘焙光照，%d%%…"),
    "Baked HEMI": ("Запечённый HEMI", "Запечений HEMI", "Gebackenes HEMI", "HEMI précalculé", "HEMI horneado",
                   "ベイク済みHEMI", "烘焙 HEMI"),
    "Blender scene only: send the meshes as static level geometry and bake sky occlusion (hemi) and sun visibility into "
    "its vertices on F12, like the game's level compiler. Off: meshes are dynamic models lit by a ground plane": (
        "Только сцена Blender: меши уходят статикой уровня, затенение неба (hemi) и видимость солнца запекаются в вершины "
        "при F12, как у компилятора уровней игры. Выключено: меши — динамические модели, hemi от плоскости земли",
        "Лише сцена Blender: меші йдуть статикою рівня, затінення неба (hemi) і видимість сонця запікаються у вершини "
        "при F12, як у компілятора рівнів гри. Вимкнено: меші — динамічні моделі, hemi від площини землі",
        "Nur Blender-Szene: Meshes als statische Levelgeometrie senden und Himmelsverdeckung (hemi) und Sonnensichtbarkeit "
        "bei F12 in die Vertices backen, wie der Level-Compiler des Spiels. Aus: Meshes sind dynamische Modelle",
        "Scène Blender uniquement : envoyer les maillages comme géométrie statique du niveau et précalculer l'occlusion du "
        "ciel (hemi) et la visibilité du soleil dans les sommets à F12, comme le compilateur de niveaux. Désactivé : modèles dynamiques",
        "Solo escena de Blender: enviar las mallas como geometría estática del nivel y hornear la oclusión del cielo (hemi) "
        "y la visibilidad del sol en los vértices con F12, como el compilador de niveles. Desactivado: modelos dinámicos",
        "Blenderシーンのみ：メッシュをレベルの静的ジオメトリとして送り、F12で空の遮蔽（hemi）と太陽の可視性を頂点にベイク"
        "（ゲームのレベルコンパイラと同様）。オフ：メッシュは動的モデル",
        "仅限 Blender 场景：网格作为关卡静态几何体发送，按 F12 时将天空遮蔽（hemi）和太阳可见性烘焙到顶点，"
        "如同游戏的关卡编译器。关闭：网格为动态模型"),
    "Hemisphere": ("Полусфера", "Півсфера", "Hemisphäre", "Hémisphère", "Hemisferio", "半球", "半球"),
    "Sky directions traced per vertex (xrLC quality)": (
        "Сколько направлений неба трассируется из вершины (качество xrLC)",
        "Скільки напрямків неба трасується з вершини (якість xrLC)",
        "Himmelsrichtungen pro Vertex (xrLC-Qualität)", "Directions du ciel tracées par sommet (qualité xrLC)",
        "Direcciones del cielo trazadas por vértice (calidad de xrLC)", "頂点ごとに追跡する空の方向（xrLC品質）",
        "每个顶点追踪的天空方向数（xrLC 质量）"),
    "Normal (26 directions)": ("Обычное (26 направлений)", "Звичайне (26 напрямків)", "Normal (26 Richtungen)",
                               "Normal (26 directions)", "Normal (26 direcciones)", "標準（26方向）", "普通（26 个方向）"),
    "High (91 directions)": ("Высокое (91 направление)", "Високе (91 напрямок)", "Hoch (91 Richtungen)",
                             "Élevé (91 directions)", "Alta (91 direcciones)", "高（91方向）", "高（91 个方向）"),
    "xrLC -hemi quality 1": ("xrLC: качество hemi 1", "xrLC: якість hemi 1", "xrLC: hemi-Qualität 1",
                             "xrLC : qualité hemi 1", "xrLC: calidad hemi 1", "xrLC：hemi品質1", "xrLC：hemi 质量 1"),
    "xrLC -hemi quality 2": ("xrLC: качество hemi 2", "xrLC: якість hemi 2", "xrLC: hemi-Qualität 2",
                             "xrLC : qualité hemi 2", "xrLC: calidad hemi 2", "xrLC：hemi品質2", "xrLC：hemi 质量 2"),
    "Jittered normals per vertex (xrLC MU models use 6)": (
        "Сколько раз со сдвинутой нормалью считать вершину (у xrLC для MU-моделей — 6)",
        "Скільки разів зі зсунутою нормаллю рахувати вершину (у xrLC для MU-моделей — 6)",
        "Verwackelte Normalen pro Vertex (xrLC nutzt 6 für MU-Modelle)",
        "Normales perturbées par sommet (xrLC en utilise 6 pour les modèles MU)",
        "Normales perturbadas por vértice (xrLC usa 6 en los modelos MU)",
        "頂点ごとの揺らしたノーマル数（xrLCのMUモデルは6）", "每个顶点的抖动法线数（xrLC 对 MU 模型用 6）"),
    "Samples": ("Выборки", "Вибірки", "Samples", "Échantillons", "Muestras", "サンプル", "采样"),
    "Max edge": ("Макс. ребро", "Макс. ребро", "Max. Kante", "Arête max.", "Arista máx.", "最大エッジ", "最大边长"),
    "Split triangles with longer edges before baking: hemi is stored per vertex, so big faces need extra vertices for "
    "shading detail (0 = as is)": (
        "Делить треугольники с более длинными рёбрами перед запеканием: hemi хранится в вершинах, большим граням для "
        "деталей затенения нужны лишние вершины (0 — как есть)",
        "Ділити трикутники з довшими ребрами перед запіканням: hemi зберігається у вершинах, великим граням для "
        "деталей затінення потрібні додаткові вершини (0 — як є)",
        "Dreiecke mit längeren Kanten vor dem Backen teilen: hemi liegt in den Vertices, große Flächen brauchen "
        "zusätzliche Vertices für Schattierungsdetails (0 = unverändert)",
        "Subdiviser les triangles aux arêtes plus longues avant le précalcul : hemi est stocké par sommet, les grandes "
        "faces ont besoin de sommets supplémentaires (0 = tel quel)",
        "Dividir los triángulos con aristas más largas antes de hornear: hemi se guarda por vértice, las caras grandes "
        "necesitan vértices extra (0 = sin cambios)",
        "ベイク前にこれより長い辺の三角形を分割：hemiは頂点ごとに保存されるため、大きな面には追加の頂点が必要（0＝そのまま）",
        "烘焙前细分边长超过此值的三角形：hemi 按顶点存储，大面需要额外顶点以呈现阴影细节（0 = 不变）"),
    "Refine passes": ("Проходы уточнения", "Проходи уточнення", "Verfeinerungsdurchgänge", "Passes d'affinage",
                      "Pasadas de refinado", "細分パス", "细化遍数"),
    "After baking, split triangles where hemi or sun visibility changes sharply along them (shadow edges) and bake the "
    "new vertices; per-vertex light otherwise draws shadows as triangles": (
        "После запекания делить треугольники, вдоль которых hemi или видимость солнца резко меняются (края теней), и "
        "допекать новые вершины; иначе свет в вершинах рисует тени треугольниками",
        "Після запікання ділити трикутники, вздовж яких hemi або видимість сонця різко змінюються (краї тіней), і "
        "допікати нові вершини; інакше світло у вершинах малює тіні трикутниками",
        "Nach dem Backen Dreiecke teilen, entlang derer sich hemi oder Sonnensichtbarkeit stark ändern (Schattenkanten), "
        "und die neuen Vertices backen; sonst zeichnet Vertex-Licht Schatten als Dreiecke",
        "Après le précalcul, subdiviser les triangles où hemi ou la visibilité du soleil change fortement (bords "
        "d'ombre) et précalculer les nouveaux sommets ; sinon l'éclairage par sommet dessine des ombres en triangles",
        "Tras hornear, dividir los triángulos donde hemi o la visibilidad del sol cambian bruscamente (bordes de "
        "sombra) y hornear los vértices nuevos; si no, la luz por vértice dibuja sombras triangulares",
        "ベイク後、hemiや太陽の可視性が急に変わる三角形（影の境界）を分割し新しい頂点をベイク；"
        "しないと頂点ライティングで影が三角形になる",
        "烘焙后细分 hemi 或太阳可见性沿其急剧变化的三角形（阴影边缘）并烘焙新顶点；否则顶点光照会把阴影画成三角形"),
    "X-Ray: refining shadow edges, pass %d (%d triangles)…": (
        "X-Ray: уточнение краёв теней, проход %d (%d треугольников)…",
        "X-Ray: уточнення країв тіней, прохід %d (%d трикутників)…",
        "X-Ray: Schattenkanten verfeinern, Durchgang %d (%d Dreiecke)…",
        "X-Ray : affinage des bords d'ombre, passe %d (%d triangles)…",
        "X-Ray: refinando bordes de sombra, pasada %d (%d triángulos)…",
        "X-Ray：影の境界を細分中、パス%d（%d三角形）…", "X-Ray：细化阴影边缘，第 %d 遍（%d 个三角形）…"),
    "Bake now": ("Запечь сейчас", "Запекти зараз", "Jetzt backen", "Précalculer maintenant", "Hornear ahora",
                 "今すぐベイク", "立即烘焙"),
    "Send the meshes as static geometry and bake hemi/sun into the vertices now (F12 does it too)": (
        "Отправить меши статикой и запечь hemi/солнце в вершины сейчас (F12 тоже это делает)",
        "Надіслати меші статикою і запекти hemi/сонце у вершини зараз (F12 теж це робить)",
        "Meshes als Statik senden und hemi/Sonne jetzt in die Vertices backen (F12 tut das auch)",
        "Envoyer les maillages en statique et précalculer hemi/soleil dans les sommets maintenant (F12 le fait aussi)",
        "Enviar las mallas como estática y hornear hemi/sol en los vértices ahora (F12 también lo hace)",
        "メッシュを静的ジオメトリとして送り、hemi/太陽を今すぐ頂点にベイク（F12でも実行）",
        "将网格作为静态几何体发送，并立即把 hemi/太阳烘焙到顶点（F12 也会执行）"),
    "Only for the Blender scene stage": ("Только для сцены Blender", "Лише для сцени Blender", "Nur für die Blender-Szene",
                                         "Uniquement pour la scène Blender", "Solo para la escena de Blender",
                                         "Blenderシーンのみ", "仅适用于 Blender 场景"),
    "Baked: geometry edits show after F12 or Bake now": (
        "Запечено: правки геометрии видны после F12 или «Запечь сейчас»",
        "Запечено: зміни геометрії видно після F12 або «Запекти зараз»",
        "Gebacken: Geometrieänderungen erscheinen nach F12 oder „Jetzt backen“",
        "Précalculé : les modifications de géométrie apparaissent après F12 ou « Précalculer maintenant »",
        "Horneado: los cambios de geometría se ven tras F12 o «Hornear ahora»",
        "ベイク済み：ジオメトリの変更はF12または「今すぐベイク」の後に反映",
        "已烘焙：几何修改在 F12 或“立即烘焙”后显示"),
    "Not baked yet: the viewport shows dynamic models": (
        "Ещё не запечено: во вьюпорте — динамические модели", "Ще не запечено: у в'юпорті — динамічні моделі",
        "Noch nicht gebacken: der Viewport zeigt dynamische Modelle",
        "Pas encore précalculé : la vue affiche des modèles dynamiques",
        "Aún sin hornear: la vista muestra modelos dinámicos", "未ベイク：ビューポートは動的モデルを表示",
        "尚未烘焙：视口显示动态模型"),
    "X-Ray: static geometry…": ("X-Ray: статика…", "X-Ray: статика…", "X-Ray: statische Geometrie…",
                                "X-Ray : géométrie statique…", "X-Ray: geometría estática…", "X-Ray：静的ジオメトリ…",
                                "X-Ray：静态几何体…"),
    "X-Ray: loading static geometry…": ("X-Ray: загрузка статики…", "X-Ray: завантаження статики…",
                                        "X-Ray: statische Geometrie wird geladen…",
                                        "X-Ray : chargement de la géométrie statique…",
                                        "X-Ray: cargando la geometría estática…", "X-Ray：静的ジオメトリを読み込み中…",
                                        "X-Ray：正在加载静态几何体…"),
    "X-Ray: baking hemi (%d vertices)…": ("X-Ray: запекание hemi (%d вершин)…", "X-Ray: запікання hemi (%d вершин)…",
                                          "X-Ray: hemi wird gebacken (%d Vertices)…",
                                          "X-Ray : précalcul de hemi (%d sommets)…",
                                          "X-Ray: horneando hemi (%d vértices)…", "X-Ray：hemiをベイク中（%d頂点）…",
                                          "X-Ray：正在烘焙 hemi（%d 个顶点）…"),
    "xrb_lc.exe not found: rebuild the host with build.ps1": (
        "не найден xrb_lc.exe: пересоберите хост через build.ps1", "не знайдено xrb_lc.exe: перезберіть хост через build.ps1",
        "xrb_lc.exe nicht gefunden: Host mit build.ps1 neu bauen", "xrb_lc.exe introuvable : recompilez l'hôte avec build.ps1",
        "no se encontró xrb_lc.exe: recompile el host con build.ps1", "xrb_lc.exe が見つかりません：build.ps1 でホストを再ビルドしてください",
        "找不到 xrb_lc.exe：请用 build.ps1 重新构建宿主"),
    "the host is older than the add-on (no bake.hemi): rebuild the hosts with build.ps1": (
        "хост старше аддона (нет bake.hemi): пересоберите хосты build.ps1",
        "хост старіший за аддон (немає bake.hemi): перезберіть хости build.ps1",
        "der Host ist älter als das Add-on (kein bake.hemi): Hosts mit build.ps1 neu bauen",
        "l'hôte est plus ancien que l'extension (pas de bake.hemi) : recompilez les hôtes avec build.ps1",
        "el host es más antiguo que el complemento (sin bake.hemi): recompile los hosts con build.ps1",
        "ホストがアドオンより古い（bake.hemiなし）：build.ps1でホストを再ビルドしてください",
        "主机比插件旧（没有 bake.hemi）：请用 build.ps1 重新构建主机"),
    "cancelled": ("отменено", "скасовано", "abgebrochen", "annulé", "cancelado", "キャンセルされました", "已取消"),
    "Light units": ("Единицы света", "Одиниці світла", "Lichteinheiten", "Unités de lumière", "Unidades de luz",
                    "ライトの単位", "灯光单位"),
    "Sun strength = 1.0": ("Сила солнца = 1.0", "Сила сонця = 1.0", "Sonnenstärke = 1.0", "Force du soleil = 1.0",
                           "Fuerza del sol = 1.0", "太陽の強さ = 1.0", "太阳强度 = 1.0"),
    "Lamp power = 1.0": ("Мощность лампы = 1.0", "Потужність лампи = 1.0", "Lampenleistung = 1.0",
                         "Puissance de la lampe = 1.0", "Potencia de la lámpara = 1.0", "ランプの出力 = 1.0", "灯光功率 = 1.0"),
    "Sun Strength (W/m²) that gives the engine sun color 1.0 (the game's daytime weather is about 1)": (
        "Сила солнца (Вт/м²), которая даёт в движке цвет солнца 1.0 (днём в погоде игры около 1)",
        "Сила сонця (Вт/м²), що дає в рушії колір сонця 1.0 (вдень у погоді гри близько 1)",
        "Sonnenstärke (W/m²), die in der Engine Sonnenfarbe 1.0 ergibt (das Tageswetter des Spiels liegt bei etwa 1)",
        "Force du soleil (W/m²) donnant la couleur 1.0 dans le moteur (la météo de jour du jeu est d'environ 1)",
        "Fuerza del sol (W/m²) que da el color 1.0 en el motor (el clima diurno del juego ronda 1)",
        "エンジンで太陽の色 1.0 になる太陽の強さ（W/m²）（ゲームの昼の天候は約 1）",
        "在引擎中得到太阳颜色 1.0 的太阳强度（W/m²）（游戏白天天气约为 1）"),
    "Point/spot lamp power (W) that gives the engine light color 1.0": (
        "Мощность точечной/прожекторной лампы (Вт), которая даёт в движке цвет 1.0",
        "Потужність точкової/прожекторної лампи (Вт), що дає в рушії колір 1.0",
        "Leistung einer Punkt-/Spotlampe (W), die in der Engine Lichtfarbe 1.0 ergibt",
        "Puissance d'une lampe ponctuelle/spot (W) donnant la couleur 1.0 dans le moteur",
        "Potencia de la lámpara puntual/foco (W) que da el color 1.0 en el motor",
        "エンジンでライト色 1.0 になるポイント/スポットライトの出力（W）",
        "在引擎中得到灯光颜色 1.0 的点光/聚光灯功率（W）"),
    "Engine color: %.3f × color = (%.2f, %.2f, %.2f)": (
        "В движке: %.3f × цвет = (%.2f, %.2f, %.2f)", "У рушії: %.3f × колір = (%.2f, %.2f, %.2f)",
        "In der Engine: %.3f × Farbe = (%.2f, %.2f, %.2f)", "Dans le moteur : %.3f × couleur = (%.2f, %.2f, %.2f)",
        "En el motor: %.3f × color = (%.2f, %.2f, %.2f)", "エンジン内：%.3f × 色 = (%.2f, %.2f, %.2f)",
        "引擎中：%.3f × 颜色 = (%.2f, %.2f, %.2f)"),
    "Game daytime sun is about 1.0; unit: %.3g W/m²": (
        "Солнце игры днём около 1.0; единица: %.3g Вт/м²", "Сонце гри вдень близько 1.0; одиниця: %.3g Вт/м²",
        "Die Tagessonne des Spiels liegt bei etwa 1.0; Einheit: %.3g W/m²",
        "Le soleil de jour du jeu est d'environ 1.0 ; unité : %.3g W/m²",
        "El sol diurno del juego ronda 1.0; unidad: %.3g W/m²", "ゲームの昼の太陽は約 1.0、単位：%.3g W/m²",
        "游戏白天太阳约为 1.0；单位：%.3g W/m²"),
    "Unit: %.3g W = color 1.0": ("Единица: %.3g Вт = цвет 1.0", "Одиниця: %.3g Вт = колір 1.0",
                                 "Einheit: %.3g W = Farbe 1.0", "Unité : %.3g W = couleur 1.0",
                                 "Unidad: %.3g W = color 1.0", "単位：%.3g W = 色 1.0", "单位：%.3g W = 颜色 1.0"),
    "Game colors": ("Цвет как в игре", "Колір як у грі", "Farben wie im Spiel", "Couleurs du jeu",
                    "Colores del juego", "ゲームと同じ色", "游戏配色"),
    "View Transform Standard, Look None, exposure 0, gamma 1: the screen shows exactly the engine's pixels": (
        "View Transform = Standard, Look = None, экспозиция 0, гамма 1: на экране ровно пиксели движка",
        "View Transform = Standard, Look = None, експозиція 0, гама 1: на екрані точно пікселі рушія",
        "View Transform Standard, Look None, Belichtung 0, Gamma 1: der Bildschirm zeigt genau die Pixel der Engine",
        "View Transform Standard, Look None, exposition 0, gamma 1 : l'écran montre exactement les pixels du moteur",
        "View Transform Standard, Look None, exposición 0, gamma 1: la pantalla muestra exactamente los píxeles del motor",
        "View Transform を Standard、Look を None、露出 0、ガンマ 1：画面にエンジンのピクセルそのままを表示",
        "View Transform 为 Standard、Look 为 None、曝光 0、伽马 1：屏幕上即为引擎的原始像素"),
    "Camera above level": ("Камера над уровнем", "Камера над рівнем", "Kamera über dem Level",
                           "Caméra au-dessus du niveau", "Cámara sobre el nivel", "レベルの上にカメラ", "关卡上方相机"),
    "Place the scene camera above the middle of the loaded level, looking down at 35°. Blender coordinates are X-Ray level coordinates (Z up)": (
        "Поставить камеру сцены над серединой загруженного уровня, взгляд вниз под 35°. Координаты Blender = координаты уровня X-Ray (Z вверх)",
        "Поставити камеру сцени над серединою завантаженого рівня, погляд униз під 35°. Координати Blender = координати рівня X-Ray (Z угору)",
        "Die Szenenkamera über die Mitte des geladenen Levels setzen, 35° nach unten blickend. Blender-Koordinaten sind X-Ray-Level-Koordinaten (Z oben)",
        "Placer la caméra au-dessus du centre du niveau chargé, regard vers le bas à 35°. Les coordonnées Blender sont celles du niveau X-Ray (Z vers le haut)",
        "Colocar la cámara de la escena sobre el centro del nivel cargado, mirando hacia abajo a 35°. Las coordenadas de Blender son las del nivel X-Ray (Z arriba)",
        "読み込んだレベルの中央上空にシーンカメラを置き、35° 見下ろす。Blender の座標＝X-Ray レベルの座標（Z が上）",
        "将场景相机放在已加载关卡中心上方，向下俯视 35°。Blender 坐标即 X-Ray 关卡坐标（Z 向上）"),
    "Host not ready: press Start host and wait for the level to load": (
        "Хост не готов: сначала «Запустить хост» и дождаться загрузки уровня",
        "Хост не готовий: спочатку «Запустити хост» і дочекатися завантаження рівня",
        "Host nicht bereit: „Host starten“ drücken und warten, bis der Level geladen ist",
        "Hôte pas prêt : cliquez sur « Lancer l'hôte » et attendez le chargement du niveau",
        "Host no listo: pulse «Iniciar host» y espere a que cargue el nivel",
        "ホストの準備ができていません：「ホストを起動」を押してレベルの読み込みを待ってください",
        "宿主未就绪：请先点击“启动宿主”并等待关卡加载"),
    "The host did not send the level bounds": (
        "Хост не прислал габариты уровня", "Хост не надіслав габарити рівня",
        "Der Host hat die Level-Grenzen nicht gesendet", "L'hôte n'a pas envoyé les limites du niveau",
        "El host no envió los límites del nivel", "ホストがレベルの範囲を送ってきませんでした", "宿主未发送关卡范围"),
    "Level: X %.0f…%.0f, Y %.0f…%.0f, height %.0f…%.0f": (
        "Уровень: X %.0f…%.0f, Y %.0f…%.0f, высота %.0f…%.0f", "Рівень: X %.0f…%.0f, Y %.0f…%.0f, висота %.0f…%.0f",
        "Level: X %.0f…%.0f, Y %.0f…%.0f, Höhe %.0f…%.0f", "Niveau : X %.0f…%.0f, Y %.0f…%.0f, hauteur %.0f…%.0f",
        "Nivel: X %.0f…%.0f, Y %.0f…%.0f, altura %.0f…%.0f", "レベル：X %.0f…%.0f、Y %.0f…%.0f、高さ %.0f…%.0f",
        "关卡：X %.0f…%.0f，Y %.0f…%.0f，高度 %.0f…%.0f"),
    "Pick": ("Выбрать", "Вибрати", "Auswählen", "Choisir", "Elegir", "選択", "选择"),
    "Pick a level or weather from the list sent by the host": (
        "Выбрать уровень или погоду из списка, который прислал хост",
        "Вибрати рівень або погоду зі списку, який надіслав хост",
        "Einen Level oder ein Wetter aus der Liste des Hosts wählen",
        "Choisir un niveau ou une météo dans la liste envoyée par l'hôte",
        "Elegir un nivel o clima de la lista enviada por el host",
        "ホストが送ったリストからレベルまたは天候を選択", "从宿主发送的列表中选择关卡或天气"),
    "(host not running, gamedata not found)": (
        "(хост не запущен, gamedata не найдена)", "(хост не запущено, gamedata не знайдено)",
        "(Host läuft nicht, gamedata nicht gefunden)", "(hôte arrêté, gamedata introuvable)",
        "(host detenido, gamedata no encontrada)", "（ホスト未起動、gamedata が見つかりません）",
        "（宿主未运行，未找到 gamedata）"),
    "Frame": ("Кадр", "Кадр", "Bild", "Image", "Imagen", "フレーム", "画面"),
    "Colors differ from the game: the view transform is not Standard": (
        "Цвет отличается от игры: вид сцены не Standard", "Колір відрізняється від гри: вигляд сцени не Standard",
        "Farben weichen vom Spiel ab: View Transform ist nicht Standard",
        "Les couleurs diffèrent du jeu : la transformation de vue n'est pas Standard",
        "Los colores difieren del juego: la transformación de vista no es Standard",
        "色がゲームと異なります：ビュー変換が Standard ではありません", "颜色与游戏不同：视图变换不是 Standard"),
    "add-on %s": ("аддон %s", "додаток %s", "Add-on %s", "extension %s", "complemento %s", "アドオン %s", "插件 %s"),
    "Host not running": ("Хост не запущен", "Хост не запущено", "Host läuft nicht", "Hôte arrêté",
                         "Host detenido", "ホスト未起動", "宿主未运行"),
    "engine %s, renderer %s, level %s": (
        "движок %s, рендер %s, уровень %s", "рушій %s, рендер %s, рівень %s", "Engine %s, Renderer %s, Level %s",
        "moteur %s, rendu %s, niveau %s", "motor %s, renderizador %s, nivel %s", "エンジン %s、レンダラー %s、レベル %s",
        "引擎 %s，渲染器 %s，关卡 %s"),

    # состояния хоста
    "stopped": ("остановлен", "зупинено", "gestoppt", "arrêté", "detenido", "停止中", "已停止"),
    "starting": ("запуск", "запуск", "startet", "démarrage", "iniciando", "起動中", "启动中"),
    "loading": ("загрузка", "завантаження", "lädt", "chargement", "cargando", "読み込み中", "加载中"),
    "ready": ("готов", "готовий", "bereit", "prêt", "listo", "準備完了", "就绪"),
    "error": ("ошибка", "помилка", "Fehler", "erreur", "error", "エラー", "错误"),

    # рендер
    "The scene has no camera": ("В сцене нет камеры", "У сцені немає камери", "Die Szene hat keine Kamera",
                                "La scène n'a pas de caméra", "La escena no tiene cámara", "シーンにカメラがありません",
                                "场景中没有相机"),
    "X-Ray: no level selected (Render > X-Ray > Level)": (
        "X-Ray: не выбран уровень (Render > X-Ray > Уровень)", "X-Ray: не вибрано рівень (Render > X-Ray > Рівень)",
        "X-Ray: kein Level gewählt (Render > X-Ray > Level)", "X-Ray : aucun niveau choisi (Render > X-Ray > Niveau)",
        "X-Ray: no se eligió nivel (Render > X-Ray > Nivel)", "X-Ray：レベルが選択されていません（Render > X-Ray > レベル）",
        "X-Ray：未选择关卡（Render > X-Ray > 关卡）"),
    "X-Ray: add-on preferences not found": (
        "X-Ray: нет настроек аддона", "X-Ray: немає налаштувань додатка", "X-Ray: Add-on-Einstellungen nicht gefunden",
        "X-Ray : préférences de l'extension introuvables", "X-Ray: no se encontraron las preferencias del complemento",
        "X-Ray：アドオンの設定が見つかりません", "X-Ray：未找到插件设置"),
    "X-Ray: %s": ("X-Ray: %s", "X-Ray: %s", "X-Ray: %s", "X-Ray : %s", "X-Ray: %s", "X-Ray：%s", "X-Ray：%s"),
    "the host failed to start": ("хост не запустился", "хост не запустився", "der Host konnte nicht starten",
                                 "l'hôte n'a pas démarré", "el host no arrancó", "ホストが起動しませんでした",
                                 "宿主启动失败"),
    "Orthographic camera: X-Ray has perspective only": (
        "Ортографическая камера: у X-Ray только перспектива", "Ортографічна камера: у X-Ray лише перспектива",
        "Orthografische Kamera: X-Ray kennt nur Perspektive", "Caméra orthographique : X-Ray n'a que la perspective",
        "Cámara ortográfica: X-Ray solo tiene perspectiva", "平行投影カメラ：X-Ray は透視投影のみです",
        "正交相机：X-Ray 只支持透视"),
    "X-Ray: scene…": ("X-Ray: сцена…", "X-Ray: сцена…", "X-Ray: Szene…", "X-Ray : scène…", "X-Ray: escena…",
                      "X-Ray：シーン…", "X-Ray：场景…"),
    "X-Ray: sending the scene: %s": (
        "X-Ray: отправка сцены: %s", "X-Ray: надсилання сцени: %s", "X-Ray: Senden der Szene: %s",
        "X-Ray : envoi de la scène : %s", "X-Ray: envío de la escena: %s", "X-Ray：シーン送信：%s", "X-Ray：发送场景：%s"),
    "X-Ray: rendering %dx%d, %d frames…": (
        "X-Ray: рендер %dx%d, %d кадров…", "X-Ray: рендер %dx%d, %d кадрів…", "X-Ray: rendert %dx%d, %d Frames…",
        "X-Ray : rendu %dx%d, %d images…", "X-Ray: renderizando %dx%d, %d fotogramas…",
        "X-Ray：レンダリング %dx%d、%d フレーム…", "X-Ray：渲染 %dx%d，%d 帧…"),
    "X-Ray: the engine returned a %dx%d frame instead of %dx%d": (
        "X-Ray: движок отдал кадр %dx%d вместо %dx%d", "X-Ray: рушій віддав кадр %dx%d замість %dx%d",
        "X-Ray: die Engine lieferte ein Bild %dx%d statt %dx%d",
        "X-Ray : le moteur a rendu une image %dx%d au lieu de %dx%d",
        "X-Ray: el motor devolvió una imagen de %dx%d en lugar de %dx%d",
        "X-Ray：エンジンが返したフレームは %dx%d（期待値 %dx%d）", "X-Ray：引擎返回的画面为 %dx%d，而非 %dx%d"),
    "X-Ray: orthographic view is not supported": (
        "X-Ray: ортографический вид не поддерживается", "X-Ray: ортографічний вигляд не підтримується",
        "X-Ray: orthografische Ansicht wird nicht unterstützt", "X-Ray : la vue orthographique n'est pas prise en charge",
        "X-Ray: la vista ortográfica no está soportada", "X-Ray：平行投影ビューは未対応です", "X-Ray：不支持正交视图"),
    "host gamedata not found: %s": (
        "нет gamedata хоста: %s", "немає gamedata хоста: %s", "gamedata des Hosts nicht gefunden: %s",
        "gamedata de l'hôte introuvable : %s", "no se encontró la gamedata del host: %s",
        "ホストの gamedata が見つかりません：%s", "未找到宿主的 gamedata：%s"),

    # сессия и связь с хостом
    "starting host…": ("запуск хоста…", "запуск хоста…", "Host wird gestartet…", "lancement de l'hôte…",
                       "iniciando el host…", "ホストを起動中…", "正在启动宿主…"),
    "connecting…": ("подключение…", "підключення…", "Verbindung…", "connexion…", "conectando…", "接続中…",
                    "正在连接…"),
    "loading level %s…": ("загрузка уровня %s…", "завантаження рівня %s…", "Level %s wird geladen…",
                          "chargement du niveau %s…", "cargando el nivel %s…", "レベル %s を読み込み中…",
                          "正在加载关卡 %s…"),
    "no free port from %d": ("нет свободного порта от %d", "немає вільного порту від %d", "kein freier Port ab %d",
                             "aucun port libre à partir de %d", "no hay puerto libre desde %d",
                             "%d 以降に空きポートがありません", "从 %d 起没有空闲端口"),
    "host executable not found: %s (run build.bat)": (
        "нет файла хоста: %s (собери build.bat)", "немає файлу хоста: %s (збери build.bat)",
        "Host-Programm nicht gefunden: %s (build.bat ausführen)", "exécutable de l'hôte introuvable : %s (lancez build.bat)",
        "no se encontró el ejecutable del host: %s (ejecute build.bat)",
        "ホストの実行ファイルがありません：%s（build.bat を実行）", "未找到宿主程序：%s（请运行 build.bat）"),
    "no fsgame.ltx in the game folder: %s": (
        "в каталоге игры нет fsgame.ltx: %s", "у теці гри немає fsgame.ltx: %s", "keine fsgame.ltx im Spielordner: %s",
        "pas de fsgame.ltx dans le dossier du jeu : %s", "no hay fsgame.ltx en la carpeta del juego: %s",
        "ゲームフォルダーに fsgame.ltx がありません：%s", "游戏文件夹中没有 fsgame.ltx：%s"),
    "the host appdata path must not contain spaces (-overlaypath): %s": (
        "путь к appdata хоста не должен содержать пробелов (-overlaypath): %s",
        "шлях до appdata хоста не повинен містити пробілів (-overlaypath): %s",
        "der appdata-Pfad des Hosts darf keine Leerzeichen enthalten (-overlaypath): %s",
        "le chemin appdata de l'hôte ne doit pas contenir d'espaces (-overlaypath) : %s",
        "la ruta appdata del host no debe contener espacios (-overlaypath): %s",
        "ホストの appdata パスに空白は使えません（-overlaypath）：%s", "宿主 appdata 路径不能包含空格（-overlaypath）：%s"),
    "%s not found: host not built by build.ps1? Set the game folder": (
        "нет %s — хост не из build.ps1? Укажи каталог игры", "немає %s — хост не з build.ps1? Вкажи теку гри",
        "%s nicht gefunden: Host nicht von build.ps1 erstellt? Spielordner angeben",
        "%s introuvable : hôte non construit par build.ps1 ? Indiquez le dossier du jeu",
        "no se encontró %s: ¿host no creado por build.ps1? Indique la carpeta del juego",
        "%s がありません：build.ps1 で作ったホストではない？ゲームフォルダーを指定してください",
        "未找到 %s：宿主不是由 build.ps1 生成？请设置游戏文件夹"),
    "no connection to the host": ("нет соединения с хостом", "немає з'єднання з хостом", "keine Verbindung zum Host",
                                  "pas de connexion à l'hôte", "sin conexión con el host", "ホストに接続していません",
                                  "未连接到宿主"),
    "profile %s is not supported yet": (
        "профиль %s пока не поддерживается", "профіль %s поки не підтримується", "Profil %s wird noch nicht unterstützt",
        "le profil %s n'est pas encore pris en charge", "el perfil %s aún no está soportado",
        "プロファイル %s はまだ未対応です", "暂不支持配置 %s"),
    "the engine does not know the command '%s'": (
        "движок не знает команду '%s'", "рушій не знає команди '%s'", "die Engine kennt den Befehl '%s' nicht",
        "le moteur ne connaît pas la commande '%s'", "el motor no conoce el comando '%s'",
        "エンジンはコマンド '%s' を知りません", "引擎不认识命令 '%s'"),
    "the host exited (code %s), see the log in appdata": (
        "хост завершился (код %s) — см. лог в appdata", "хост завершився (код %s) — див. журнал в appdata",
        "der Host wurde beendet (Code %s), siehe Log in appdata", "l'hôte s'est arrêté (code %s), voir le journal dans appdata",
        "el host terminó (código %s), vea el registro en appdata", "ホストが終了しました（コード %s）。appdata のログを参照",
        "宿主已退出（代码 %s），请查看 appdata 中的日志"),
    "the level did not load within 5 minutes": (
        "уровень не загрузился за 5 минут", "рівень не завантажився за 5 хвилин",
        "der Level wurde nicht innerhalb von 5 Minuten geladen", "le niveau ne s'est pas chargé en 5 minutes",
        "el nivel no cargó en 5 minutos", "5 分以内にレベルが読み込まれませんでした", "关卡在 5 分钟内未加载完成"),
    "the host exited (code %s)": ("хост завершился (код %s)", "хост завершився (код %s)",
                                  "der Host wurde beendet (Code %s)", "l'hôte s'est arrêté (code %s)",
                                  "el host terminó (código %s)", "ホストが終了しました（コード %s）", "宿主已退出（代码 %s）"),
    "host not ready: %s": ("хост не готов: %s", "хост не готовий: %s", "Host nicht bereit: %s", "hôte pas prêt : %s",
                           "host no listo: %s", "ホストの準備ができていません：%s", "宿主未就绪：%s"),
    "host closed connection": ("хост закрыл соединение", "хост закрив з'єднання", "der Host hat die Verbindung geschlossen",
                               "l'hôte a fermé la connexion", "el host cerró la conexión", "ホストが接続を閉じました",
                               "宿主关闭了连接"),
    "timeout waiting for '%s'": ("таймаут ожидания '%s'", "тайм-аут очікування '%s'", "Zeitüberschreitung bei '%s'",
                                 "délai dépassé pour '%s'", "tiempo de espera agotado para '%s'",
                                 "'%s' の待機がタイムアウトしました", "等待 '%s' 超时"),
    "timeout: the host did not answer %d of %d requests": (
        "таймаут: хост не ответил на %d из %d запросов", "тайм-аут: хост не відповів на %d з %d запитів",
        "Zeitüberschreitung: der Host hat %d von %d Anfragen nicht beantwortet",
        "délai dépassé : l'hôte n'a pas répondu à %d requêtes sur %d",
        "tiempo agotado: el host no respondió %d de %d solicitudes",
        "タイムアウト：ホストは %d / %d 件の要求に応答しませんでした", "超时：宿主未响应 %d / %d 个请求"),
    "host exited with code %s": ("хост завершился с кодом %s", "хост завершився з кодом %s",
                                 "Host mit Code %s beendet", "l'hôte s'est terminé avec le code %s",
                                 "el host terminó con el código %s", "ホストがコード %s で終了しました",
                                 "宿主以代码 %s 退出"),
    "can't connect to host on port %d: %s": (
        "не удалось подключиться к хосту на порту %d: %s", "не вдалося підключитися до хоста на порту %d: %s",
        "keine Verbindung zum Host auf Port %d: %s", "connexion à l'hôte impossible sur le port %d : %s",
        "no se pudo conectar al host en el puerto %d: %s", "ポート %d のホストに接続できません：%s",
        "无法连接端口 %d 上的宿主：%s"),
}

# билды разработки 2002 года: названия и описания строятся по номеру и дате — (номер, официальный, день, месяц)
_MONTHS = {1: ("January", "января", "січня", "Januar", "janvier", "enero"),
           2: ("February", "февраля", "лютого", "Februar", "février", "febrero"),
           3: ("March", "марта", "березня", "März", "mars", "marzo"),
           4: ("April", "апреля", "квітня", "April", "avril", "abril"),
           5: ("May", "мая", "травня", "Mai", "mai", "mayo"),
           6: ("June", "июня", "червня", "Juni", "juin", "junio"),
           7: ("July", "июля", "липня", "Juli", "juillet", "julio"),
           8: ("August", "августа", "серпня", "August", "août", "agosto"),
           9: ("September", "сентября", "вересня", "September", "septembre", "septiembre"),
           10: ("October", "октября", "жовтня", "Oktober", "octobre", "octubre"),
           11: ("November", "ноября", "листопада", "November", "novembre", "noviembre"),
           12: ("December", "декабря", "грудня", "Dezember", "décembre", "diciembre")}
for _n, _official, _day, _m in ((1097, True, 2, 2), (1098, True, 3, 2), (1102, False, 7, 3), (1105, False, 10, 4),
                             (1125, False, 30, 4), (1114, True, 19, 5), (1096, True, 1, 6),
                             (1109, False, 14, 6), (1121, False, 26, 7), (1139, False, 13, 8),
                             (1154, True, 28, 8), (1189, False, 2, 10), (1212, False, 25, 10),
                             (1230, True, 12, 11), (1233, True, 15, 11), (1254, True, 6, 12),
                             (1265, True, 17, 12), (1277, False, 29, 12), (1476, False, 16, 1),
                             (1485, False, 25, 2), (1465, True, 5, 3),
                             (1488, False, 28, 3), (1468, False, 8, 4), (1479, False, 19, 4),
                             (1490, False, 30, 4), (1469, True, 9, 5), (1472, True, 12, 5),
                             (1490, False, 30, 5), (1468, False, 8, 7), (1475, True, 15, 7), (1482, False, 22, 7),
                             (1510, True, 19, 8), (1512, True, 21, 8), (1537, True, 15, 9), (1558, True, 6, 10),
                             (1569, True, 17, 10), (1580, True, 28, 10), (1595, False, 12, 11), (1610, True, 27, 11),
                             (1616, True, 3, 12), (1623, True, 10, 12), (1629, True, 16, 12), (1632, True, 19, 12),
                             (1640, False, 27, 12), (1834, False, 9, 1),
                             (1844, False, 19, 1), (1851, True, 26, 1), (1828, True, 3, 2), (1829, True, 4, 2),
                             (1834, True, 9, 2), (1835, True, 10, 2), (1844, True, 19, 2), (1849, True, 24, 2),
                             (1849, False, 24, 3), (1828, False, 3, 4), (1840, False, 15, 4), (1853, False, 28, 4),
                             (1833, True, 8, 5), (1834, True, 9, 5), (1835, False, 10, 6), (1842, True, 17, 6), (1850, True, 25, 6),
                             (1841, False, 16, 7), (1865, True, 9, 8), (1893, True, 6, 9), (1902, True, 15, 9), (1911, True, 24, 9), (1917, True, 30, 9), (1925, True, 8, 10), (1935, True, 18, 10), (1936, True, 19, 10), (1964, True, 16, 11), (1971, True, 23, 11), (1994, True, 16, 12), (2008, True, 30, 12), (2212, True, 22, 1), (2218, True, 28, 1), (2194, False, 4, 2), (2205, False, 15, 2), (2205, False, 15, 3), (2205, True, 15, 4), (2215, True, 25, 4), (2217, True, 27, 7), (2232, True, 11, 8), (2246, False, 25, 8), (2265, False, 13, 9), (2307, True, 25, 10), (2365, False, 22, 12), (2566, False, 11, 1), (2562, False, 7, 3), (2571, True, 16, 3), (2559, True, 4, 5), (2588, True, 2, 8), (2590, True, 4, 8)):
    _y, _dx = 2002 if _n < 1300 else 2003 if _n < 1700 else 2004 if _n < 2100 else 2005 if _n < 2500 else 2006, 9 if _n > 1300 and _n != 1476 else 8
    _en, _ru, _uk, _de, _fr, _es = _MONTHS[_m]
    if _official:
        _when = "%d-%02d" % (_y, _m) if (_n, _m) == (1834, 5) else str(_y)         # 1834 есть и в феврале
        T["Build %d (%s)" % (_n, _when)] = (
            "Билд %d (%s)" % (_n, _when), "Білд %d (%s)" % (_n, _when), "Build %d (%s)" % (_n, _when), "Build %d (%s)" % (_n, _when),
            "Build %d (%s)" % (_n, _when), "ビルド%d（%s年）" % (_n, _when), "%d 版（%s）" % (_n, _when))
        T["S.T.A.L.K.E.R. development build %d (%d %s %d), DX%d" % (_n, _day, _en, _y, _dx)] = (
            "Билд разработки S.T.A.L.K.E.R. %d (%d %s %d), DX%d" % (_n, _day, _ru, _y, _dx),
            "Білд розробки S.T.A.L.K.E.R. %d (%d %s %d), DX%d" % (_n, _day, _uk, _y, _dx),
            "S.T.A.L.K.E.R.-Entwicklungsbuild %d (%d. %s %d), DX%d" % (_n, _day, _de, _y, _dx),
            "Build de développement %d de S.T.A.L.K.E.R. (%d %s %d), DX%d" % (_n, _day, _fr, _y, _dx),
            "Build de desarrollo %d de S.T.A.L.K.E.R. (%d de %s de %d), DX%d" % (_n, _day, _es, _y, _dx),
            "S.T.A.L.K.E.R. 開発ビルド%d（%d年%d月%d日）、DX%d" % (_n, _y, _m, _day, _dx),
            "S.T.A.L.K.E.R. 开发版 %d（%d年%d月%d日），DX%d" % (_n, _y, _m, _day, _dx))
    else:
        _when = "%d-%02d" % (_y, _m) if _n in (1468, 1490, 2205) else str(_y)         # номер повторяется: год с месяцем
        T["Checkpoint %d (%s)" % (_n, _when)] = (
            "Чекпоинт %d (%s)" % (_n, _when), "Чекпоінт %d (%s)" % (_n, _when), "Checkpoint %d (%s)" % (_n, _when),
            "Point de contrôle %d (%s)" % (_n, _when), "Punto de control %d (%s)" % (_n, _when),
            "チェックポイント%d（%s年）" % (_n, _when) if _when == str(_y) else "チェックポイント%d（%s）" % (_n, _when),
            "检查点 %d（%s）" % (_n, _when))
        T["Unofficial renderer checkpoint %d (%d %s %d), DX%d" % (_n, _day, _en, _y, _dx)] = (
            "Неофициальный чекпоинт рендера %d (%d %s %d), DX%d" % (_n, _day, _ru, _y, _dx),
            "Неофіційний чекпоінт рендера %d (%d %s %d), DX%d" % (_n, _day, _uk, _y, _dx),
            "Inoffizieller Renderer-Checkpoint %d (%d. %s %d), DX%d" % (_n, _day, _de, _y, _dx),
            "Point de contrôle non officiel du moteur de rendu %d (%d %s %d), DX%d" % (_n, _day, _fr, _y, _dx),
            "Punto de control no oficial del renderizador %d (%d de %s de %d), DX%d" % (_n, _day, _es, _y, _dx),
            "レンダラーの非公式チェックポイント%d（%d年%d月%d日）、DX%d" % (_n, _y, _m, _day, _dx),
            "渲染器非官方检查点 %d（%d年%d月%d日），DX%d" % (_n, _y, _m, _day, _dx))

_CONTEXTS = ("*", "Operator")


def _table():
    out = {}
    for i, lang in enumerate(LANGS):
        d = {}
        for msgid, tr_ in T.items():
            if i < len(tr_) and tr_[i]:
                for ctx in _CONTEXTS:
                    d[(ctx, msgid)] = tr_[i]
        out[lang] = d
    return out


def iface(msgid):
    return bpy.app.translations.pgettext_iface(msgid)


def tr(fmt, *args):
    """Перевести строку-шаблон и подставить значения (подстановка — после перевода)."""
    s = bpy.app.translations.pgettext_iface(fmt) if fmt else ""
    if not args:
        return s
    for f in (s, fmt):                       # перевод с ошибкой в подстановках — английский шаблон
        try:
            return f % args
        except (TypeError, ValueError):
            pass
    return " ".join([str(fmt)] + [str(a) for a in args])       # интерфейс не должен падать из-за сообщения


def err(e):
    """Текст исключения на языке интерфейса (XrbError хранит msgid и подстановки)."""
    fmt = getattr(e, "fmt", None)
    if fmt is not None:
        return tr(fmt, *getattr(e, "fargs", ()))
    return str(e) or type(e).__name__        # MemoryError и т. п. — без текста


def session_text(sess):
    """«состояние: сообщение» сессии хоста на языке интерфейса."""
    fmt, args = getattr(sess, "msg", ("", ()))
    return tr(fmt, *args) if fmt else iface(sess.state)


def register():
    try:
        bpy.app.translations.register(__package__, _table())
    except ValueError:                       # уже зарегистрировано (перезагрузка аддона)
        bpy.app.translations.unregister(__package__)
        bpy.app.translations.register(__package__, _table())


def unregister():
    try:
        bpy.app.translations.unregister(__package__)
    except (ValueError, RuntimeError):
        pass
