"""Additional complete Italian, Indonesian and Azerbaijani brief catalogs.

These strings are local design guidance, not translations of user requests
or model-generated answers.
"""

ADDITIONAL_CATALOG_SOURCES = {
    "it": """
step.new-game.core-loop|Scegli un'azione ripetuta del giocatore, il suo obiettivo e il riscontro immediato.
step.new-game.scene-flow|Definisci come il giocatore inizia, vince o perde e ricomincia la parte giocabile.
step.new-game.pixel-art|Proponi una scala per sprite o tile, una piccola palette e risorse originali o locali.
step.feature.mechanic|Definisci l'input, il cambiamento dello stato del gioco, il riscontro al giocatore e i casi limite.
step.feature.compatibility|Indica la scena, il ciclo di gioco e i comandi esistenti che la funzionalità deve preservare.
step.feature.pixel-art|Mantieni la scala degli sprite e la palette esistenti. Elenca le eventuali nuove risorse locali necessarie.
step.fix.player-observation|Indica cosa fa il giocatore, cosa succede e cosa dovrebbe succedere.
step.fix.smallest-change|Individua la singola regola, scena o modalità di riscontro da correggere.
step.fix.pixel-art|Preserva le risorse e la scala visiva già presenti, salvo quando è necessario correggere il difetto segnalato.
check.new-game.first|Completa un ciclo dall'inizio all'esito e osserva il punteggio o il riscontro previsto.
check.new-game.second|Ricomincia dalla schermata dell'esito e verifica che la nuova partita parta dallo stato iniziale.
check.feature.first|Attiva la funzionalità e osserva il cambiamento di stato e il riscontro previsti.
check.feature.second|Ripeti la sequenza di gioco esistente pertinente e verifica che continui a funzionare.
check.fix.first|Ripeti lo scenario di gioco originale e osserva lo stato atteso.
check.fix.second|Verifica un'azione normale correlata per assicurarti che continui a funzionare.
control.keyboard.check|Esegui la sequenza pertinente con la tastiera e verifica che il rilascio dei tasti sia gestito correttamente.
control.touch.check|Esegui la sequenza pertinente in un'area touch di altezza ridotta; i comandi devono restare raggiungibili.
control.both.check|Esegui la stessa sequenza con tastiera e touch; entrambe le modalità devono raggiungere l'esito previsto.
layout.portrait.label|Verticale
layout.portrait.decide|Mantieni visibili l'area di gioco, l'HUD e i comandi principali in un'area verticale stretta.
layout.portrait.check|Completa la sequenza di gioco pertinente in verticale senza che elementi di gioco o comandi risultino tagliati.
layout.landscape.label|Orizzontale
layout.landscape.decide|Adatta l'area di gioco e l'HUD a un'area orizzontale di altezza ridotta, lasciando spazio ai comandi.
layout.landscape.check|Completa la sequenza di gioco pertinente in orizzontale senza che elementi di gioco o comandi risultino tagliati.
layout.auto.label|Automatico (verticale e orizzontale)
layout.auto.decide|Pianifica entrambi gli orientamenti e conserva lo stato di gioco corrente quando ruota lo schermo.
layout.auto.check|Passa da verticale a orizzontale durante il gioco e viceversa; stato del gioco e comandi utilizzabili devono rimanere invariati.
genre.platformer.label|Platform
genre.platformer.decide|Se pertinente, proponi le regole di spostamento e atterraggio per la parte richiesta; non aggiungere il salto se non fa parte della richiesta.
genre.platformer.check|Verifica spostamento e atterraggio quando le relative meccaniche rientrano nell'ambito; conserva i comandi non interessati.
genre.top-down.label|Vista dall'alto
genre.top-down.decide|Se pertinenti, proponi assi di movimento, confini della mappa e riscontro delle interazioni per la parte richiesta.
genre.top-down.check|Per i movimenti o le interazioni previsti, prova un percorso consentito e verifica i confini dichiarati.
genre.puzzle.label|Rompicapo
genre.puzzle.decide|Se pertinente, proponi azioni valide, cambiamenti di stato e riscontro della soluzione per le regole richieste.
genre.puzzle.check|Se le regole del rompicapo sono pertinenti, prova un'azione valida e verifica stato e riscontro; prova il ripristino solo quando specificato.
default.kind|Modifica della portata di una funzionalità; scegli new-game per un nuovo progetto iniziale o fix per un errore.
default.controls|Tastiera e touch; imposta --controls se è prevista una sola modalità di input.
note|Bozza offline da rivedere prima di interpellare l'agente. Non sono stati usati modelli o file di progetto.
tile.new|Usa una griglia di tile da {grid} px; scegli separatamente le dimensioni degli sprite.
tile.existing|Usa una griglia da {grid} px per le tile interessate; conferma la griglia esistente prima di modificarla e mantieni le dimensioni degli sprite non interessati.
tile.check|Controlla le tile interessate sulla griglia da {grid} px: i bordi devono allinearsi senza spazi vuoti alla scala di visualizzazione prevista.
canvas.decide|Proponi un'area di {width} x {height} pixel logici, non una risoluzione del dispositivo. Pianifica un ridimensionamento nitido della pixel art con interpolazione nearest-neighbor quando opportuno.
canvas.existing|Conferma l'area logica esistente prima di modificarla.
canvas.aspect|Valuta la discrepanza di proporzioni rispetto all'orientamento selezionato ({layout}); decidi come adattarla prima dell'implementazione senza modificare tacitamente nessuna delle due preferenze.
canvas.tile_remainder|Valuta l'inquadratura della griglia di tile: restano {horizontal} px in orizzontale e {vertical} px in verticale sulla griglia scelta da {tile_size} px.
canvas.small_tile|L'area logica è più piccola di una tile lungo almeno un asse.
canvas.partial_question|Le tile parziali ai bordi sono intenzionali o servono solo tile intere?
canvas.check|Alla dimensione proposta di {width} x {height} pixel logici, verifica che l'HUD sia leggibile e che la pixel art sia nitida e allineata, mantenendo le proporzioni previste.
palette.decide|Proponi un limite di palette fino a {size} colori opachi per le risorse pixel art richieste, considerando separatamente la trasparenza.
palette.existing|Conferma prima la palette attuale e conserva le risorse grafiche non interessate.
palette.check|Verifica che la grafica sorgente pertinente usi al massimo {size} colori opachi distinti e un contrasto leggibile; escludi dal conteggio la trasparenza e gli artefatti di ridimensionamento.
md.title|Piano di sviluppo del gioco PixelForge
md.work_type|Tipo di lavoro
md.controls|Comandi
md.genre|Genere
md.layout|Orientamento
md.tile_size|Dimensione tile
md.logical_canvas|Area logica
md.palette_budget|Limite della palette
md.palette_value|Fino a {size} colori opachi
md.request|Richiesta
md.design|Decisioni progettuali
md.acceptance|Lista di verifica per l'accettazione
md.defaults|Impostazioni predefinite da rivedere
label.kind.new-game|Nuovo gioco
label.kind.feature|Funzionalità
label.kind.fix|Correzione
label.controls.keyboard|Tastiera
label.controls.touch|Touch
label.controls.both|Entrambi
section.core-loop|Ciclo di gioco
section.scene-flow|Flusso delle scene
section.pixel-art|Pixel art
section.mechanic|Meccanica
section.compatibility|Compatibilità
section.player-observation|Osservazione del giocatore
section.smallest-change|Modifica minima
section.viewport|Area di visualizzazione
section.tile-grid|Griglia di tile
section.genre|Genere
section.logical-canvas|Area logica
section.palette-budget|Limite della palette
md.profile|Profilo progettuale
profile.sprite-animation.label|Animazione degli sprite
section.sprite-animation|Animazione degli sprite
profile.sprite-animation.decide|Per gli sprite animati richiesti, specifica larghezza e altezza dei fotogrammi in pixel logici (indipendenti dalle dimensioni di tile e schermo), disposizione del foglio o atlante di sprite e identificatori dei fotogrammi in ordine. Decidi gli FPS dell'animazione o la durata dei singoli fotogrammi, la riproduzione ciclica o singola e le transizioni di stato pertinenti; usa il tempo di gioco trascorso, non il numero di fotogrammi renderizzati. Lascia aperti i valori non ancora decisi.
profile.sprite-animation.existing|Conferma prima la geometria dei fotogrammi, le chiavi delle animazioni e i tempi esistenti; preserva la grafica e gli stati di animazione non interessati.
profile.sprite-animation.frames_check|Alla dimensione di visualizzazione prevista, verifica i fotogrammi interessati: geometria logica e allineamento, ordine corretto e assenza di tagli o instabilità visive indesiderate. Mantieni stabili il punto di ancoraggio dello sprite e i limiti di collisione tra le pose.
profile.sprite-animation.timing_check|Verifica la riproduzione con gli FPS di animazione o le durate per fotogramma scelti a diverse frequenze di rendering; verifica ogni ciclo, completamento della riproduzione singola e transizione pertinenti senza ripristinare stati di gioco non interessati. Verifica che un comando mantenuto non riavvii la riproduzione a ogni aggiornamento e che un’animazione singola interrotta non attivi gli effetti di completamento.
profile.tilemap.label|Mappa di tile
section.tilemap|Mappa di tile
profile.tilemap.decide|Per la mappa richiesta specifica larghezza e altezza logiche delle tile, origine della griglia, limiti della mappa in tile quando applicabili, tileset e identificatori delle tile pertinenti, ruoli dei livelli e ordine di disegno. Identifica le celle percorribili e bloccate o le interazioni consentite senza aggiungere meccaniche non richieste. Se è prevista un'importazione, decidi come allineare tile e livelli sorgente alla griglia di gioco. Lascia aperti i valori non ancora decisi.
profile.tilemap.existing|Prima di modificare, conferma formato della mappa, identificatori dei tileset, origine della griglia, ordine dei livelli e regole di collisione esistenti; conserva livelli e dati della mappa non interessati.
profile.tilemap.grid_check|Nell'area di visualizzazione prevista, verifica l'allineamento dei bordi delle tile vicine e dei livelli, gli identificatori corretti dei tileset e l'assenza di spazi o scostamenti indesiderati. In caso di importazione verifica l'allineamento con la griglia e i ruoli dei livelli sorgente.
profile.tilemap.collision_check|Per movimenti o interazioni con tile pertinenti, prova celle consentite e bloccate e il relativo confine della mappa; assicurati che i livelli decorativi non introducano collisioni indesiderate.
profile.scene-flow.label|Flusso e ciclo di vita delle scene
section.scene-lifecycle|Ciclo di vita delle scene
profile.scene-flow.decide|Indica ruoli e chiavi delle scene richieste (menu, partita, pausa o esito solo se pertinenti). Specifica gli eventi di ingresso/uscita, le transizioni e la gestione dello stato da parte delle scene o della sessione condivisa; decidi come collegare e rilasciare i gestori di input. Stabilisci quale stato del turno si azzera e quale stato di sessione persiste durante transizioni o riavvio. Pianifica pausa e ripresa solo se supportate, compreso il comportamento del tempo e degli input mantenuti. Lascia aperte scene e valori di stato non ancora decisi.
profile.scene-flow.existing|Prima di modificare, conferma le chiavi delle scene, gli eventi del ciclo di vita, le transizioni e la gestione dello stato esistenti; conserva scene, risorse e comandi non interessati.
profile.scene-flow.transition_check|Esegui ogni evento di ingresso/uscita e transizione approvati; verifica che la scena prevista riceva l'input e che non vi siano sovrapposizioni indesiderate o gestori di input duplicati.
profile.scene-flow.state_check|Per le transizioni, il riavvio e la ripresa pertinenti, verifica quale stato del turno si azzera e quale stato della sessione persiste; controlla che non rimangano input obsoleti e non vi siano perdite o duplicazioni indesiderate di altri stati.
profile.input-accessibility.label|Input e accessibilità
section.input-accessibility|Input e accessibilità
profile.input-accessibility.decide|Per le modalità di input selezionate, pianifica le associazioni delle azioni (tastiera o touch secondo la scelta; gamepad solo se richiesto esplicitamente), risolvi i conflitti e distingui pressioni singole, azioni mantenute e azioni simultanee pertinenti. Definisci il comportamento al rilascio, annullamento, perdita del focus e ripresa, quando applicabile. Per i comandi interessati scegli dimensioni e spaziatura delle aree touch se pertinenti, etichette leggibili o icone riconoscibili alla scala prevista, focus visibile dove opportuno e riscontri significativi non affidati al solo colore. Lascia aperti i valori non ancora decisi.
profile.input-accessibility.existing|Conferma prima le associazioni esistenti, la gestione dello stato di input, il layout dei comandi e il riscontro; conserva comandi e disposizione visiva non interessati.
profile.input-accessibility.binding_check|Prova ogni associazione approvata, le azioni simultanee pertinenti e il cambio di modalità se supportato; verifica pressione, mantenimento, rilascio, annullamento, perdita del focus e ripresa dove opportuno, senza azioni duplicate o input bloccati.
profile.input-accessibility.usability_check|Nell'area di visualizzazione minima prevista e alla scala scelta, verifica etichette o icone riconoscibili, riscontri leggibili non affidati al solo colore, focus visibile dove opportuno, aree touch raggiungibili e distinte se pertinenti e assenza di azioni tagliate. Non considerare confermate le verifiche su dispositivi e tecnologie assistive prima di eseguirle.
""",
    "id": """
step.new-game.core-loop|Pilih satu tindakan pemain yang berulang, tujuannya, dan umpan balik langsung.
step.new-game.scene-flow|Tentukan bagaimana pemain memulai, menang atau kalah, lalu mengulang bagian permainan yang dapat dimainkan.
step.new-game.pixel-art|Usulkan skala sprite atau tile, palet kecil, serta aset orisinal atau lokal.
step.feature.mechanic|Tentukan masukan pemain, perubahan status permainan, umpan balik pemain, dan kondisi khusus.
step.feature.compatibility|Sebutkan scene, siklus permainan, dan kendali yang sudah ada dan harus dipertahankan oleh fitur.
step.feature.pixel-art|Pertahankan skala sprite dan palet yang sudah ada. Daftar aset lokal baru yang diperlukan.
step.fix.player-observation|Nyatakan apa yang dilakukan pemain, apa yang terjadi, dan apa yang seharusnya terjadi.
step.fix.smallest-change|Identifikasi satu aturan permainan, scene, atau saluran umpan balik yang perlu diperbaiki.
step.fix.pixel-art|Pertahankan aset dan skala visual yang sudah ada kecuali perbaikan masalah yang dilaporkan memerlukannya.
check.new-game.first|Selesaikan satu siklus dari awal hingga hasil dan amati skor atau umpan balik permainan yang diharapkan.
check.new-game.second|Mulai ulang dari hasil dan pastikan sesi baru dimulai dengan status awalnya.
check.feature.first|Aktifkan fitur dan amati perubahan status serta umpan balik yang direncanakan.
check.feature.second|Ulangi urutan permainan lama yang relevan dan pastikan masih berfungsi.
check.fix.first|Ulangi skenario permainan semula dan amati status permainan yang diharapkan.
check.fix.second|Periksa tindakan normal yang terkait untuk memastikan perilakunya tetap berfungsi.
control.keyboard.check|Mainkan urutan yang relevan menggunakan papan ketik dan pastikan masukan berhenti dengan benar ketika tombol dilepas.
control.touch.check|Mainkan urutan yang relevan pada area layar sentuh yang pendek; kendali harus tetap terjangkau.
control.both.check|Mainkan urutan yang sama dengan papan ketik dan sentuhan; setiap mode kendali harus mencapai hasilnya.
layout.portrait.label|Potret
layout.portrait.decide|Jaga agar area permainan, HUD, dan kendali utama terlihat pada area tampilan potret yang sempit.
layout.portrait.check|Selesaikan urutan permainan yang relevan dalam mode potret tanpa elemen permainan atau kendali terpotong.
layout.landscape.label|Lanskap
layout.landscape.decide|Sesuaikan area permainan dan HUD dengan area tampilan lanskap yang pendek, serta sisakan ruang untuk kendali.
layout.landscape.check|Selesaikan urutan permainan yang relevan dalam mode lanskap tanpa elemen permainan atau kendali terpotong.
layout.auto.label|Otomatis (potret dan lanskap)
layout.auto.decide|Rencanakan kedua orientasi dan pertahankan status permainan saat tampilan diputar.
layout.auto.check|Beralih antara potret dan lanskap di tengah permainan; status permainan dan kendali yang dapat digunakan harus tetap terjaga.
genre.platformer.label|Platformer
genre.platformer.decide|Usulkan aturan pergerakan dan pendaratan untuk bagian yang diminta jika relevan; jangan menambahkan lompatan kecuali termasuk dalam permintaan.
genre.platformer.check|Periksa pergerakan dan pendaratan apabila mekanik tersebut termasuk dalam cakupan; pertahankan kendali yang tidak terkait.
genre.top-down.label|Tampilan atas
genre.top-down.decide|Usulkan sumbu pergerakan, batas peta, dan umpan balik interaksi untuk bagian yang diminta jika relevan.
genre.top-down.check|Untuk pergerakan atau interaksi dalam cakupan, coba rute yang diizinkan dan periksa batas yang telah dinyatakan.
genre.puzzle.label|Teka-teki
genre.puzzle.decide|Usulkan tindakan yang sah, perubahan status, dan umpan balik saat teka-teki diselesaikan sesuai aturan yang diminta jika relevan.
genre.puzzle.check|Jika aturan teka-teki termasuk dalam cakupan, coba tindakan yang sah dan periksa status serta umpan balik; uji pengaturan ulang hanya jika ditentukan.
default.kind|Perubahan seukuran satu fitur; pilih new-game untuk proyek awal baru atau fix untuk perbaikan bug.
default.controls|Papan ketik dan sentuhan; atur --controls jika hanya satu mode masukan yang termasuk dalam cakupan.
note|Draf luring untuk disunting sebelum meminta bantuan agen. Tidak ada model atau berkas proyek yang digunakan.
tile.new|Gunakan grid tile {grid} px; pilih ukuran sprite secara terpisah.
tile.existing|Gunakan grid {grid} px untuk aset tile yang terdampak; konfirmasikan grid yang sudah ada sebelum mengubahnya dan pertahankan ukuran sprite lain.
tile.check|Periksa aset tile yang terdampak terhadap grid {grid} px: tepi tile sejajar tanpa celah pada skala tampilan yang direncanakan.
canvas.decide|Usulkan kanvas {width} x {height} piksel logis, bukan resolusi perangkat. Rencanakan penskalaan seni piksel yang tajam dengan metode nearest-neighbor jika sesuai.
canvas.existing|Konfirmasikan kanvas yang sudah ada sebelum mengubahnya.
canvas.aspect|Tinjau ketidaksesuaian rasio aspek terhadap orientasi {layout} yang dipilih; tentukan cara menyesuaikannya sebelum implementasi tanpa diam-diam mengubah salah satu pilihan.
canvas.tile_remainder|Tinjau pembingkaian grid tile: sisa horizontal {horizontal} px dan vertikal {vertical} px pada grid {tile_size} px yang dipilih.
canvas.small_tile|Kanvas lebih kecil dari satu tile pada setidaknya satu sumbu.
canvas.partial_question|Apakah tile parsial di tepi memang disengaja, atau diperlukan pembingkaian dengan tile utuh?
canvas.check|Pada ukuran {width} x {height} piksel logis yang diusulkan, periksa keterbacaan HUD dan penskalaan seni piksel yang tajam serta sejajar dengan tetap menjaga rasio aspek yang diinginkan.
palette.decide|Usulkan batas palet hingga {size} warna opak untuk aset seni piksel yang diminta; perlakukan transparansi secara terpisah.
palette.existing|Konfirmasikan terlebih dahulu palet yang sudah ada dan pertahankan karya grafis yang tidak terkait.
palette.check|Tinjau karya grafis sumber yang relevan untuk memastikan paling banyak {size} warna opak berbeda dan kontras yang jelas; jangan hitung transparansi dan artefak penskalaan tampilan.
md.title|Draf pengembangan permainan PixelForge
md.work_type|Jenis pekerjaan
md.controls|Kendali
md.genre|Genre
md.layout|Orientasi
md.tile_size|Ukuran tile
md.logical_canvas|Kanvas logis
md.palette_budget|Batas palet
md.palette_value|Hingga {size} warna opak
md.request|Permintaan
md.design|Keputusan desain
md.acceptance|Daftar periksa penerimaan
md.defaults|Nilai bawaan yang perlu ditinjau
label.kind.new-game|Permainan baru
label.kind.feature|Fitur
label.kind.fix|Perbaikan
label.controls.keyboard|Papan ketik
label.controls.touch|Sentuhan
label.controls.both|Keduanya
section.core-loop|Siklus permainan utama
section.scene-flow|Alur scene
section.pixel-art|Seni piksel
section.mechanic|Mekanik
section.compatibility|Kompatibilitas
section.player-observation|Pengamatan pemain
section.smallest-change|Perubahan terkecil
section.viewport|Area tampilan
section.tile-grid|Grid tile
section.genre|Genre
section.logical-canvas|Kanvas logis
section.palette-budget|Batas palet
md.profile|Profil desain
profile.sprite-animation.label|Animasi sprite
section.sprite-animation|Animasi sprite
profile.sprite-animation.decide|Untuk sprite animasi yang diminta, tentukan lebar dan tinggi frame dalam piksel logis (terpisah dari ukuran tile dan tampilan), tata letak lembar sprite atau atlas, serta urutan pengenal frame. Tentukan FPS animasi atau durasi per frame, pemutaran berulang atau sekali jalan, dan transisi status yang relevan; gunakan waktu permainan yang berlalu, bukan jumlah frame yang dirender. Biarkan nilai yang belum diputuskan tetap terbuka.
profile.sprite-animation.existing|Konfirmasikan dahulu geometri frame, kunci animasi, dan pewaktuan yang sudah ada; pertahankan karya grafis serta status animasi yang tidak terkait.
profile.sprite-animation.frames_check|Periksa frame yang terdampak pada ukuran tampilan yang direncanakan: geometri logis dan perataan, urutan frame yang benar, serta tidak ada pemotongan atau getaran visual yang tidak diinginkan. Pertahankan titik jangkar sprite dan batas tabrakan saat pose berubah.
profile.sprite-animation.timing_check|Periksa pemutaran pada FPS animasi atau durasi per frame yang dipilih di berbagai laju render; verifikasi setiap pengulangan, penyelesaian pemutaran sekali jalan, dan transisi yang relevan tanpa mengatur ulang status permainan lain. Pastikan input yang ditahan tidak mengulang pemutaran pada setiap pembaruan dan animasi sekali jalan yang terputus tidak memicu efek penyelesaian.
profile.tilemap.label|Peta tile
section.tilemap|Peta tile
profile.tilemap.decide|Untuk peta tile yang diminta, tentukan lebar dan tinggi tile logis, titik asal grid, batas peta dalam tile jika berlaku, tileset dan ID tile yang relevan, serta peran layer dan urutan penggambarannya. Identifikasi sel yang dapat dilalui dan terhalang atau interaksi tile yang sah tanpa menambahkan mekanik lain. Jika impor termasuk dalam cakupan, putuskan bagaimana tile dan layer sumber diselaraskan dengan grid permainan. Biarkan nilai yang belum diputuskan tetap terbuka.
profile.tilemap.existing|Konfirmasikan format peta, ID tileset, titik asal grid, urutan layer, dan aturan tabrakan yang sudah ada sebelum mengubahnya; pertahankan layer dan data peta yang tidak terkait.
profile.tilemap.grid_check|Pada tampilan yang direncanakan, periksa keselarasan tepi tile yang bersebelahan dan layer, ID tileset yang benar, serta tidak adanya celah atau pergeseran yang tidak diinginkan. Saat mengimpor, verifikasi keselarasan dengan grid sumber dan peran layer.
profile.tilemap.collision_check|Untuk pergerakan atau interaksi tile dalam cakupan, uji sel yang diizinkan dan yang terhalang serta batas peta yang berlaku; pastikan layer dekoratif tidak menimbulkan tabrakan yang tidak diinginkan.
profile.scene-flow.label|Alur dan siklus hidup scene
section.scene-lifecycle|Siklus hidup scene
profile.scene-flow.decide|Sebutkan peran dan kunci scene yang diminta (menu, permainan, jeda, atau hasil hanya jika termasuk dalam cakupan). Tentukan pemicu masuk dan keluar, transisi, serta kepemilikan status oleh scene atau sesi bersama; putuskan cara memasang dan melepas pengendali masukan. Tentukan status putaran mana yang diatur ulang dan status sesi mana yang dipertahankan saat transisi atau mulai ulang. Rencanakan jeda dan lanjutkan hanya jika didukung, termasuk perilaku waktu dan masukan yang ditahan. Biarkan scene dan nilai status yang belum diputuskan tetap terbuka.
profile.scene-flow.existing|Konfirmasikan kunci scene, hook siklus hidup, transisi, dan kepemilikan status yang sudah ada sebelum mengubah; pertahankan scene, aset, dan kendali yang tidak terkait.
profile.scene-flow.transition_check|Lakukan setiap pemicu masuk, keluar, dan transisi yang disetujui; pastikan scene yang dituju menerima masukan dan tidak ada scene yang tumpang tindih atau pengendali masukan ganda tanpa sengaja.
profile.scene-flow.state_check|Untuk transisi, mulai ulang, dan melanjutkan yang relevan, verifikasi status putaran yang diatur ulang dan status sesi yang dipertahankan; periksa masukan lama yang tertahan atau kehilangan maupun penggandaan status lain yang tidak diinginkan.
profile.input-accessibility.label|Masukan dan aksesibilitas
section.input-accessibility|Masukan dan aksesibilitas
profile.input-accessibility.decide|Untuk mode masukan yang dipilih, rencanakan pemetaan tindakan (papan ketik atau sentuhan sesuai pilihan; gamepad hanya jika diminta secara eksplisit), selesaikan konflik pemetaan, dan bedakan penekanan sekali, tindakan yang ditahan, serta tindakan bersamaan yang relevan. Tentukan perilaku saat melepas, membatalkan, kehilangan fokus, dan melanjutkan jika berlaku. Untuk kendali dalam cakupan, pilih ukuran dan jarak sasaran sentuh jika sentuhan termasuk, label terbaca atau ikon yang dikenali pada skala yang direncanakan, fokus terlihat jika relevan, serta umpan balik bermakna yang tidak hanya bergantung pada warna. Biarkan nilai yang belum diputuskan tetap terbuka.
profile.input-accessibility.existing|Konfirmasikan dahulu pemetaan, penanganan status masukan, tata letak kendali, dan umpan balik yang sudah ada; pertahankan kendali dan tata letak visual yang tidak terkait.
profile.input-accessibility.binding_check|Uji setiap pemetaan yang disetujui, tindakan bersamaan yang relevan, dan perpindahan mode jika didukung; periksa penekanan, menahan, melepas, pembatalan, kehilangan fokus, dan melanjutkan jika relevan, tanpa tindakan ganda atau masukan yang macet.
profile.input-accessibility.usability_check|Pada area tampilan terkecil yang direncanakan dan skala yang dipilih, periksa bahwa kendali terkait memiliki label atau ikon yang dikenali, umpan balik yang terbaca dan tidak hanya mengandalkan warna, fokus terlihat jika sesuai, sasaran sentuh terjangkau dan terpisah jika termasuk dalam cakupan, dan tidak ada tindakan yang terpotong. Jangan anggap pemeriksaan perangkat dan teknologi bantu terkonfirmasi sebelum diuji.
""",
    "az": """
step.new-game.core-loop|Oyunçunun təkrarladığı bir hərəkəti, məqsədini və dərhal verilən əks əlaqəni seçin.
step.new-game.scene-flow|Oyunçunun oynana bilən hissəni necə başladığını, qazandığını və ya uduzduğunu, yenidən başladığını müəyyən edin.
step.new-game.pixel-art|Sprayt və ya tayl miqyası, kiçik rəng palitrası və orijinal və ya yerli resurslar təklif edin.
step.feature.mechanic|Giriş əməlini, oyun vəziyyətindəki dəyişikliyi, oyunçuya verilən əks əlaqəni və sərhəd hallarını müəyyən edin.
step.feature.compatibility|Funksiyanın qoruyub saxlamalı olduğu mövcud səhnəni, əsas oyun dövrünü və idarəetməni göstərin.
step.feature.pixel-art|Mövcud sprayt miqyasını və palitranı saxlayın. Lazım olan yeni yerli resursların siyahısını hazırlayın.
step.fix.player-observation|Oyunçunun nə etdiyini, nə baş verdiyini və əslində nə baş verməli olduğunu yazın.
step.fix.smallest-change|Düzəldilməli olan bir oyun qaydasını, səhnəni və ya əks əlaqə vasitəsini müəyyənləşdirin.
step.fix.pixel-art|Bildirilən qüsurun düzəldilməsi üçün lazım olmadıqda mövcud resursları və vizual miqyası qoruyun.
check.new-game.first|Başlanğıcdan nəticəyə qədər bir oyun dövrünü tamamlayın və nəzərdə tutulan xalı və ya oyun əks əlaqəsini müşahidə edin.
check.new-game.second|Nəticədən yenidən başlayın və yeni oyunun ilkin vəziyyətdən başladığını yoxlayın.
check.feature.first|Funksiyanı işə salın və planlaşdırılan vəziyyət dəyişikliyini, əks əlaqəni müşahidə edin.
check.feature.second|Mövcud oyunun müvafiq ardıcıllığını təkrarlayın və hələ də işlədiyini yoxlayın.
check.fix.first|İlkin oyun ssenarisini təkrarlayın və gözlənilən oyun vəziyyətini müşahidə edin.
check.fix.second|Əlaqəli adi əməli yoxlayın və davranışının hələ də düzgün işlədiyinə əmin olun.
control.keyboard.check|Müvafiq ardıcıllığı klaviatura ilə oynayın və düymə buraxıldıqda girişin düzgün dayandığını yoxlayın.
control.touch.check|Müvafiq ardıcıllığı qısa sensor ekran sahəsində oynayın; idarəetmə elementləri əlçatan qalmalıdır.
control.both.check|Eyni ardıcıllığı klaviatura və toxunma ilə oynayın; hər iki idarəetmə rejimi nəticəyə çatmalıdır.
layout.portrait.label|Şaquli
layout.portrait.decide|Dar şaquli görünüş sahəsində oyun sahəsini, HUD-u və əsas idarəetmə elementlərini görünən saxlayın.
layout.portrait.check|Şaquli rejimdə müvafiq oyun ardıcıllığını oyun və ya idarəetmə elementləri kəsilmədən tamamlayın.
layout.landscape.label|Üfüqi
layout.landscape.decide|Oyun sahəsini və HUD-u qısa üfüqi görünüş sahəsinə sığdırın, idarəetmə üçün yer saxlayın.
layout.landscape.check|Üfüqi rejimdə müvafiq oyun ardıcıllığını oyun və ya idarəetmə elementləri kəsilmədən tamamlayın.
layout.auto.label|Avtomatik (şaquli və üfüqi)
layout.auto.decide|Hər iki istiqaməti planlaşdırın və görünüş istiqaməti çevrildikdə cari oyun vəziyyətini saxlayın.
layout.auto.check|Oyun zamanı şaquli və üfüqi istiqamətlər arasında keçid edin; oyun vəziyyəti və istifadəyə yararlı idarəetmə qorunmalıdır.
genre.platformer.label|Platformer
genre.platformer.decide|Müvafiq olduqda tələb olunan hissə üçün hərəkət və enmə qaydalarını təklif edin; tullanma tələbə daxil deyilsə, onu əlavə etməyin.
genre.platformer.check|Bu mexanikalar tapşırığın əhatəsindədirsə hərəkəti və enməni yoxlayın; əlaqəsiz idarəetməni saxlayın.
genre.top-down.label|Yuxarıdan görünüş
genre.top-down.decide|Müvafiq olduqda tələb olunan hissə üçün hərəkət oxlarını, xəritə sərhədlərini və qarşılıqlı əlaqə barədə geribildirimi təklif edin.
genre.top-down.check|Əhatə dairəsinə daxil olan hərəkət və ya qarşılıqlı əlaqə üçün icazəli marşrutu sınayın və göstərilən sərhədləri yoxlayın.
genre.puzzle.label|Tapmaca
genre.puzzle.decide|Müvafiq olduqda tələb edilən qaydalar üçün qanuni hərəkətləri, vəziyyət dəyişikliklərini və həllin əks əlaqəsini təklif edin.
genre.puzzle.check|Tapmaca qaydaları əhatə dairəsindədirsə, icazəli hərəkəti sınayın və vəziyyəti, əks əlaqəni yoxlayın; sıfırlamanı yalnız göstərildikdə sınayın.
default.kind|Bir funksiya miqyasında dəyişiklik; yeni ilkin layihə üçün new-game, xəta üçün fix seçin.
default.controls|Klaviatura və toxunma; yalnız bir giriş rejimi nəzərdə tutulubsa --controls parametrini təyin edin.
note|Agentə müraciət etməzdən əvvəl redaktə etmək üçün oflayn qaralama. Model və ya layihə fayllarından istifadə edilməyib.
tile.new|{grid} px ölçülü tayl şəbəkəsindən istifadə edin; sprayt ölçülərini ayrıca seçin.
tile.existing|Dəyişdirilən tayl resursları üçün {grid} px şəbəkədən istifadə edin; dəyişməzdən əvvəl mövcud şəbəkəni təsdiqləyin və əlaqəsiz spraytların ölçülərini qoruyun.
tile.check|Dəyişdirilən tayl resurslarını {grid} px şəbəkəsinə uyğun yoxlayın: nəzərdə tutulan ekran miqyasında tayl kənarları boşluqsuz birləşsin.
canvas.decide|Cihaz ekranının ayırdetmə qabiliyyətini deyil, {width} x {height} məntiqi piksel ölçülü oyun sahəsini təklif edin. Uyğun hallarda nearest-neighbor üsulu ilə aydın piksel qrafikası miqyaslamasını planlaşdırın.
canvas.existing|Dəyişdirməzdən əvvəl mövcud məntiqi sahəni təsdiqləyin.
canvas.aspect|Seçilmiş {layout} istiqaməti ilə en-hündürlük nisbətinin uyğunsuzluğunu nəzərdən keçirin; seçimlərdən birini səssizcə dəyişmək əvəzinə tətbiqdən əvvəl uyğunlaşdırma üsulunu müəyyən edin.
canvas.tile_remainder|Tayl şəbəkəsinin çərçivələnməsini nəzərdən keçirin: seçilmiş {tile_size} px şəbəkədə üfüqi {horizontal} px, şaquli {vertical} px qalıq var.
canvas.small_tile|Məntiqi oyun sahəsi ən azı bir ox üzrə bir tayldan kiçikdir.
canvas.partial_question|Kənarlardakı natamam tayllar qəsdəndir, yoxsa yalnız bütöv tayllar tələb olunur?
canvas.check|Təklif edilən {width} x {height} məntiqi piksel ölçüsündə HUD-un oxunaqlığını və nəzərdə tutulan tərəf nisbətini qorumaqla aydın, düzgün hizalanmış piksel qrafikası miqyaslamasını yoxlayın.
palette.decide|Tələb olunan piksel qrafikası resursları üçün şəffaflığı ayrıca nəzərə alaraq {size} ədədə qədər qeyri-şəffaf rəngdən ibarət palitra həddi təklif edin.
palette.existing|Əvvəl mövcud palitranı təsdiqləyin və əlaqəsiz qrafikanı qoruyun.
palette.check|Müvafiq mənbə qrafikasını ən çox {size} müxtəlif qeyri-şəffaf rəng və oxunaqlı kontrast baxımından yoxlayın; şəffaflığı və ekran miqyaslama artefaktlarını saymayın.
md.title|PixelForge oyun hazırlanması üçün plan
md.work_type|İş növü
md.controls|İdarəetmə
md.genre|Janr
md.layout|Ekran istiqaməti
md.tile_size|Tayl ölçüsü
md.logical_canvas|Məntiqi oyun sahəsi
md.palette_budget|Palitra həddi
md.palette_value|{size} ədədə qədər qeyri-şəffaf rəng
md.request|Sorğu
md.design|Dizayn qərarları
md.acceptance|Qəbul yoxlamalarının siyahısı
md.defaults|Nəzərdən keçiriləcək ilkin seçimlər
label.kind.new-game|Yeni oyun
label.kind.feature|Funksiya
label.kind.fix|Düzəliş
label.controls.keyboard|Klaviatura
label.controls.touch|Toxunma
label.controls.both|Hər ikisi
section.core-loop|Əsas oyun dövrü
section.scene-flow|Səhnələrin axını
section.pixel-art|Piksel qrafikası
section.mechanic|Mexanika
section.compatibility|Uyğunluq
section.player-observation|Oyunçunun müşahidəsi
section.smallest-change|Ən kiçik dəyişiklik
section.viewport|Görünüş sahəsi
section.tile-grid|Tayl şəbəkəsi
section.genre|Janr
section.logical-canvas|Məntiqi oyun sahəsi
section.palette-budget|Palitra həddi
md.profile|Dizayn profili
profile.sprite-animation.label|Sprayt animasiyası
section.sprite-animation|Sprayt animasiyası
profile.sprite-animation.decide|Tələb edilən animasiyalı spraytlar üçün kadrın enini və hündürlüyünü məntiqi piksel ilə (tayl və ekran ölçüsündən asılı olmadan), sprayt vərəqinin və ya atlasının quruluşunu, kadr identifikatorlarının sırasını qeyd edin. Animasiya FPS-ini və ya hər kadrın müddətini, dövri və ya bir dəfəlik oynadılmanı, müvafiq vəziyyət keçidlərini müəyyən edin; render edilən kadr sayını deyil, keçən oyun vaxtını əsas götürün. Hələ müəyyənləşdirilməmiş dəyərləri açıq saxlayın.
profile.sprite-animation.existing|Əvvəl mövcud kadr həndəsəsini, animasiya açarlarını və vaxtlamanı təsdiqləyin; əlaqəsiz qrafika və animasiya vəziyyətlərini qoruyun.
profile.sprite-animation.frames_check|Dəyişdirilən kadrları nəzərdə tutulan görünüş ölçüsündə yoxlayın: məntiqi həndəsə və hizalanma, düzgün kadr sırası, istənməyən kəsilmə və vizual titrəmənin olmaması. Pozalar arasında spraytın lövbər nöqtəsini və toqquşma sərhədlərini sabit saxlayın.
profile.sprite-animation.timing_check|Seçilmiş animasiya FPS-i və ya kadr müddətləri ilə müxtəlif render tezliklərində animasiyanı yoxlayın; əlaqəsiz oyun vəziyyətini sıfırlamadan hər müvafiq dövrü, bir dəfəlik oynadılmanın tamamlanmasını və keçidi təsdiqləyin. Saxlanılan girişin hər yeniləmədə animasiyanı yenidən başlatmadığını və yarımçıq kəsilən birdəfəlik animasiyanın tamamlanma effektini işə salmadığını yoxlayın.
profile.tilemap.label|Tayl xəritəsi
section.tilemap|Tayl xəritəsi
profile.tilemap.decide|Tələb olunan tayl xəritəsi üçün taylın məntiqi enini və hündürlüyünü, şəbəkənin başlanğıc nöqtəsini, tətbiq olunduqda tayllarla xəritə sərhədlərini, müvafiq tayl dəsti və tayl identifikatorlarını, layların rollarını və çəkilmə sırasını qeyd edin. Əlaqəsiz mexanikalar əlavə etmədən keçilə bilən və bağlı xanaları və ya icazəli tayl qarşılıqlı əlaqələrini müəyyən edin. İdxal nəzərdə tutulubsa mənbə taylları və layların oyun şəbəkəsinə necə uyğunlaşdırıldığını müəyyənləşdirin. Hələ müəyyənləşdirilməmiş dəyərləri açıq saxlayın.
profile.tilemap.existing|Dəyişdirməzdən əvvəl mövcud xəritə formatını, tayl dəsti identifikatorlarını, şəbəkənin başlanğıcını, lay sırasını və toqquşma qaydalarını təsdiqləyin; əlaqəsiz layları və xəritə məlumatlarını qoruyun.
profile.tilemap.grid_check|Nəzərdə tutulan görünüş sahəsində qonşu tayl kənarlarını və lay hizalanmasını, düzgün tayl dəsti identifikatorlarını və istənməyən boşluq və sürüşmənin olmamasını yoxlayın. İdxal zamanı mənbə şəbəkəsi və lay rolları ilə uyğunluğu yoxlayın.
profile.tilemap.collision_check|Əhatə dairəsinə daxil olan hərəkət və ya tayl qarşılıqlı əlaqələri üçün icazəli və bağlı xanaları, müvafiq xəritə sərhədini sınayın; dekorativ layların istənməyən toqquşmalar yaratmadığına əmin olun.
profile.scene-flow.label|Səhnə axını və həyat dövrü
section.scene-lifecycle|Səhnənin həyat dövrü
profile.scene-flow.decide|Tələb olunan səhnələrin rollarını və açarlarını göstərin (menyu, oyun, fasilə və ya nəticə yalnız əhatə dairəsindədirsə). Giriş-çıxış tətikləyicilərini, keçidləri və vəziyyətin səhnəyə və ya ortaq sessiyaya aid olmasını müəyyən edin; giriş işləyicilərinin necə qoşulduğunu və ayrıldığını planlaşdırın. Keçidlər və ya yenidən başlatma zamanı hansı raund vəziyyətinin sıfırlandığını və hansı sessiya vəziyyətinin saxlanıldığını müəyyən edin. Fasilə və davam etməni yalnız dəstəkləndikdə, vaxt və basılı saxlanan girişin davranışı daxil olmaqla planlaşdırın. Müəyyənləşdirilməmiş səhnələri və vəziyyət dəyərlərini açıq saxlayın.
profile.scene-flow.existing|Dəyişdirməzdən əvvəl mövcud səhnə açarlarını, həyat dövrü işləyicilərini, keçidləri və vəziyyətin kimə aid olduğunu təsdiqləyin; əlaqəsiz səhnələri, resursları və idarəetməni qoruyun.
profile.scene-flow.transition_check|Təsdiqlənmiş hər giriş-çıxış tətikləyicisini və keçidi sınayın; nəzərdə tutulan səhnənin girişi qəbul etdiyini, istənməyən səhnə üst-üstə düşmələrinin və təkrarlanan giriş işləyicilərinin olmadığını yoxlayın.
profile.scene-flow.state_check|Müvafiq keçid, yenidən başlatma və davam etmə zamanı hansı raund vəziyyətinin sıfırlandığını, hansı sessiya vəziyyətinin saxlanıldığını yoxlayın; köhnə girişin qalmasını və əlaqəsiz vəziyyətin istənməyən itkisini və ya təkrarlanmasını yoxlayın.
profile.input-accessibility.label|Giriş və əlçatanlıq
section.input-accessibility|Giriş və əlçatanlıq
profile.input-accessibility.decide|Seçilmiş giriş rejimləri üçün əməl təyinatlarını planlaşdırın (seçimə uyğun klaviatura və ya toxunma; oyun pultu yalnız açıq şəkildə tələb edilərsə), təyinat ziddiyyətlərini həll edin, bir dəfə basma, basılı saxlama və müvafiq eynivaxtlı əməlləri fərqləndirin. Uyğun hallarda buraxma, ləğv etmə, fokusun itməsi və davam etmə davranışını müəyyən edin. Tapşırığa daxil olan idarəetmə üçün toxunma əhatə dairəsindədirsə toxunma hədəflərinin ölçüsünü və aralığını, nəzərdə tutulan miqyasda oxunaqlı yazıları və ya tanınan nişanları, müvafiq hallarda görünən fokusu və təkcə rəngə əsaslanmayan mənalı əks əlaqəni seçin. Müəyyənləşdirilməmiş dəyərləri açıq saxlayın.
profile.input-accessibility.existing|Əvvəl mövcud əməl təyinatlarını, giriş vəziyyətinin işlənməsini, idarəetmə elementlərinin düzülüşünü və əks əlaqəni təsdiqləyin; əlaqəsiz idarəetməni və vizual düzülüşü qoruyun.
profile.input-accessibility.binding_check|Təsdiqlənmiş hər əməl təyinatını, müvafiq eynivaxtlı əməlləri və dəstəklənirsə rejim keçidini sınayın; uyğun hallarda basma, basılı saxlama, buraxma, ləğv etmə, fokusun itməsi və davam etməni təkrarlanan əməl və ya ilişib qalan giriş olmadan yoxlayın.
profile.input-accessibility.usability_check|Nəzərdə tutulan ən kiçik görünüş sahəsində və seçilmiş ekran miqyasında müvafiq idarəetmə elementlərinin tanınan yazı və nişanlarını, təkcə rəngə əsaslanmayan oxunaqlı əks əlaqəni, uyğun hallarda görünən fokusu, əhatə dairəsindədirsə əlçatan və ayrı toxunma hədəflərini, əməllərin kəsilmədiyini yoxlayın. Cihaz və köməkçi texnologiya yoxlamalarını sınaqdan əvvəl təsdiqlənmiş saymayın.
""",
}
