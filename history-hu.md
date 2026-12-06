# A BraiLab mögötti chipek: a MEA8000 és a PCF8200 időrendje

[In English: history-en.md](history-en.md)

A BraiLab két Philips chipen keresztül beszélt: a BraiLab Basic és a Plus a MEA8000-en, a BraiLab PC a
PCF8200-on. Ez az oldal évről évre sorra veszi, mit mondanak a nyilvános források erről a két chipről
és a rájuk épült gépekről: Budapesten, Barcelonában, és néhány olyan helyen, ahol senki sem keresné a
BraiLab rokonait.

Minden tétel szögletes zárójelben, számmal jelöli a forrását; a források a lap végén állnak. Minden
tétel azt is megmondja, milyen bizonyítékon áll:

- **közlemény:** folyóiratcikk, konferencia-előadás vagy értekezés azoktól, akik a gépet építették;
- **gyártó:** a chip gyártójának saját adatlapja vagy folyóirata;
- **múzeum:** *A magyar beszédtechnológia múzeuma* (magyarbeszed.hu) oldalai, amelyeket Olaszy Gábor és
  Abari Kálmán gondoz, olyan rendszerekről, amelyeknek Olaszy maga is alkotója volt;
- **emulátor:** amit a MAME projekt rögzít a gépet emuláló meghajtójában;
- **program:** maga a szoftver, amely fennmaradt és ma is olvasható;
- **jegyzőkönyv:** egy szervezet saját jegyzőkönyve vagy nyilvántartása;
- **későbbi beszámoló:** amit utólag más írt le.

Ahol két forrás ellentmond egymásnak, mindkettő szerepel. Itt minden ellenőrizhető nyilvános forrásban.

## A két chip

- **MEA8000.** Egyetlen chipre épített formáns beszédszintetizátor a Philipstől; az adatlapjai a Mullard
  és a Signetics nevét viselik [3]. Nincs beépített hangja, és nincs benne mikroprocesszor: a gazdagép
  32 bites kereteket (frame-eket) küld neki, így ugyanaz a chip bármilyen nyelven megszólal, amelyhez
  a gazdagépnek van adata [4]. A Philips saját leírása szerint nyolcadrendű szűrő három programozható
  formánsfrekvenciával és négy programozható sávszélességgel, NMOS technológiával, 4 kHz-es
  beszédsávval [24]. A MAME modelljében négy, 8 kHz-en dolgozó formánsszűrő és 8, 16, 32 vagy 64 ms
  hosszú keretek vannak [5].
- **PCF8200.** A Philips CMOS utódja: „elődjéhez, a MEA8000-hez hasonlóan a PCF8200 is formáns
  szintézist használ” (saját fordítás) [1]. Öt formánsszűrője van (a férfihang ötöt használ, a női
  négyet), a beszédsávja 0-tól 5 kHz-ig tart, a keretei 8,8 és 88 ms közöttiek, az adatsebessége 455
  és 4545 bit/s közötti, van párhuzamos és I²C busza, és 11 bites átalakító is van a chipen [1][2].
  Egy kerete öt bájt [2]. A CPCWiki megjegyzi, hogy visszafelé nem kompatibilis, de hasonlóan működik
  [4]. Egyetlen 5 voltos tápfeszültségről jár, jellemzően 10 mA-t vesz fel, és van készenléti
  üzemmódja. Amikor a beszéd leáll, az utolsó keretet egyszer megismétli gerjesztés nélkül, aztán
  kikapcsolt órajellel takarékos üzemmódba áll [40].
- **Amit mindkettő a gazdagépre hagy.** Egyik chip sem tud semmilyen nyelvet. Az alább felsorolt
  gépek mindegyikének magával kellett hoznia a saját hangtáblázatát és az összefűzés szabályait. Ezért
  szólhat két, azonos chipre épült gép ennyire másképp.
- **Honnan származnak.** Sieb Nooteboom az eindhoveni Észleléskutató Intézet (IPO) beszédszintézisének
  történetéről azt írja, hogy a MEA8000-et a nyolcvanas évek elején a Philips ELCOMA, az
  alkatrészdivízió fejlesztette ki egy korábbi „voice response unit” integrált változataként, és
  hogy a PCF8200 ennek az utódja lett. A chip ottani holland bemutatója így nevezi: „a beszélő
  chip, amelyet az IPO, a Nat. lab. és az ELCOMA fejlesztett ki” (saját fordítás) [30].

## A BraiLab típusai

Öt gép viselte ezt a nevet. Ez a felsorolás azt mondja el, melyik mi volt, és hol hiányos a
forrásanyag; az évszámos tételek lejjebb következnek.

- **BraiLab Basic** (1985). MEA8000-rel kiegészített HomeLab számítógép; a BASIC-je, az assemblere és
  a monitora is beszél [7]. Arató 1987-es cikke szerint a beszédet „a Homelab 3 személyi
  számítógépbe” építették be [38]; a MAME az általa emulált gépet „Brailab 4”-nek hívja [6]; egy
  német otthoniszámítógép-múzeum oldala pedig 1985-ös „Homelab-4 Brailab”-ot tart számon, mint a
  Homelab-4 különleges kiadását, egy olyan gép fényképével, amelynek a házán HOMELAB-4 felirat áll
  [43]. Egy későbbi beszámoló szerint mindkettő létezett: a korábbi HomeLabból házilag készült
  „Brailab-3” és a Brailab IV is [45]. Készült
  belőle egy soros vonalas, sorozatban nem gyártott változat is: ez volt az első magyar olvasógép
  beszélő fele [7].
- **BraiLab Plus** (1987). CP/M-es gép Z80-nal és MEA8000-rel, már munkára szánva [7]. Az
  Informatika Történeti Kiállítás egyik fényképén látható egy példánya: a házán fehér bottal
  haladó ember piktogramja, a BRAILAB PLUS felirat, amelyben az I betű egy fehér bot, és egy kis
  embléma után „-77” [47]. A fénykép leírása tőlünk származik.
- **BraiLab PC** (1990 vagy 1991). Nem számítógép: hangszóródoboz, benne PCF8200, a PC
  nyomtatóportján [7]. Legalább három formában létezett:
  - az alapváltozat, amely a port néhány adatvezetékén, I²C-n éri el a chipet [7];
  - az akkumulátoros: „a hangszóróba akkumulátor is építhető, ekkor a hálózati adapter töltőként is
    üzemel” [7]. A szövetség raktára 2013-ban még mindig külön tartotta számon a kettőt, „Brailab
    PC” és „akus” néven, 26 000 és 33 100 forintos értéken [39]. A 2002-es árukatalógusa 29 410
    és 32 710 forintért kínálja őket, a tagoknak 2000 forinttal olcsóbban [42];
  - a „szabályos centronics változat” [7], amelyről ennél többet nem tudunk.
- **BraiLab CD** (legkésőbb 2000). A BraiLab PC adapter doboza, benne egy TMS320C31 jelfeldolgozó
  processzor, amelyen Klatt-féle formáns szintetizátor modell fut. Azért készült, mert „ma már a
  PCF8200-as áramkör beszerzése is egyre nehezebbé vált”, a nevét pedig a CD-n megjelenő hibrid
  hangoskönyvről kapta [37]. A szövetség 2002-es árukatalógusában 40 000 forintba kerül, és
  „nemcsak szintetizált beszédhang érhető el” vele, „hanem wav fájlokat is kezel” [42].
- **BraiLab BookReader** (2000). Zárt dobozú, hordozható gép, amely hibrid hangoskönyveket játszik
  le, braille billentyűzettel; soros vonalon képernyőolvasók beszélőjeként is használható [37].
- **BraiLab Windows alatt.** Ugyanez az előadás: „Készült egy olyan emuláció is, mely az újabban
  megjelent Windows-os ernyőolvasókkal is tud beszélni” [37]. Azt nem mondja meg, mi mit emulál.
  Két évvel később: „A BraiLab szoftverei DOS-osak, de kiegészítéssel Windows alól is
  használhatóak” [42]. A fennmaradt programokban két út látszik, és mindkettő az adapternél ér
  véget [20]. A 2000 júniusi rezidens program a sajátja mellett egy második, számozott
  meghajtófelületre is válaszol a DOS multiplex megszakításán (a D0h számon); 2026 novemberi
  próbánkban a Windows 98-on futó JAWS 5.10, „DECtalk PC” szintetizátorra állítva, azonnal
  megtalálta, és egy valódi BraiLab PC-n szólalt meg, bár billentyűvel nem lehetett
  elhallgattatni. Egy 2000 májusi kis program pedig azt mondja ki, ami a soros vonalon érkezik,
  egy olyan táblázattal, amely visszaalakítja szöveggé, amit a Window-Eyes és a JAWS for Windows
  a magyar ékezetes betűk és az írásjelek helyett küld. Ez a programok saját olvasatunk szerinti
  leírása és a saját próbánk; egyiket sem írja le olyan közlemény, amelyet megtaláltunk.
- **Hang adapter nélkül.** Az a Windows-os beszédmotor, amelyet ennek a tárolónak az első
  kiegészítője hajt meg, BraiLab hardver nélkül szólal meg (lásd a [README](README.md) fájlt).
  Nyomtatásban semmit sem találtunk róla.
- **Nem BraiLab, de a hangja az.** A PC Voice, Szűcs László PC-be dugható kártyája, amely Arató
  engedélyével „sorról sorra” átvette a MEA-8000-re írt text-to-speech programját, és változtatás
  nélkül használja a beszéd-adatbázisát [7].

## A chipek előtt

- **1979-től 1982-ig: HungaroVox** (múzeum, közlemény). Az első magyar szövegfelolvasó rendszer az MTA
  Nyelvtudományi Intézetének Fonetikai Osztályán készült; alkotói Olaszy Gábor, Nikléczy Péter és Kiss
  Gábor, 1982-ben mutatták be. A múzeum cipősdoboz méretű, digitálisan vezérelhető analóg
  formánsszintetizátort (VOX-12) és egy könyvszekrény nagyságú DEC PDP-11/34-et ír le [14a]. Egy
  1987-es cikk az Intézet kutatórendszerét svéd OVE III szintetizátorként és PDP-11/34-ként írja le
  [8]. Akárhogy is: egy szobányi gép, nem egy chip.
- **Az 1980-as évek eleje: beszéd egyetlen chipen.** Ugyanez az 1987-es cikk fel is sorolja azokat a
  chipeket, amelyek lehetővé tették a beszélő készülékeket: „UAA1003, TMS5200, SC-01, SP0256, MEA8000”
  [8].

## 1982-től 1984-ig: megérkezik a MEA8000

- **1982. február: a Philips bejelenti a MEA8000-et** (gyártó). A Philips folyóirata bemutatja az
  „újonnan kifejlesztett, teljesen digitális integrált beszédszintetizátort”, a MEA8000-et (saját
  fordítás), és egy holland verklivel magyarázza el: a chip a hangszer, a beszédadat pedig a
  lyukkártyás kotta [24]. A PCF8200-ról négy évvel később megjelent cikk ugyanezt a verklit
  használja [1].
- **1982. február 24.: szabadalom a felolvasott betűkről** (gyártó). Egy ilyen elsőbbségi napú
  Philips-szabadalom, Johannes N. Kroon munkája, olyan eszközt ír le, amely karaktereket mond ki, és
  a nagybetűt nem plusz szavakkal, hanem a hang megváltoztatásával különbözteti meg a kisbetűtől. A
  szintetizátorát meg is nevezi: „PHILIPS MEA 8000” [25]. A képernyőolvasók ma is hangmagassággal
  jelzik a nagybetűt. Az IPO 1987-es jelentése Kroonnak tulajdonítja a Typophone nevű beszélő
  írógép 1983-as tervét [35].
- **1983, más források szerint.** A múzeum szerint a Philips 1983-ban dobta piacra a chipet [14b].
  A CPCWiki egy abban az évben megjelent Philips-kiadványt említ („MEA8000 voice synthesizer:
  principles and interfacing”, Technical Publication 101), amelyet nem láttunk [4].
- **1982: elkezdődik a Scriptovox munkája** (múzeum). A Budapesti Műszaki Egyetem beszédkutató
  csoportja Gordos Géza vezetésével gépi beszéddel kezd foglalkozni, együtt az MTA Fonetikai
  Laboratóriumával; a fonetikai vezérlést Olaszy Gábor, a fejlesztői szoftvert Takács György készíti.
  Az áramkör MEA8000-et vezérel [14c].
- **1985 előtt: Arató fejlesztőrendszerei** (közlemény). A Központi Fizikai Kutatóintézetben (KFKI)
  Arató András egy Intel SDK-85 készletet kötött szavas, angolul beszélő rendszerré alakított, hogy
  vakok is használhassák. Ezt braille-klaviatúrával és MEA8000-rel egészíti ki, és Kiss Gábor
  segítségével egy második, Commodore 64-re épülő MEA8000-es fejlesztőrendszert is készít, a magyar
  formánsparaméterek kialakítására [7]. A Commodore-os rendszerről külön cikk szól [9]. A kötött
  szavas készletben egy 144 szavas Digitalker szintetizátor volt [15].
- **1984, a MAME keltezése szerint: „Brailab 4”** (emulátor). A MAME Lukács József és Endre HomeLab
  gépeit emuláló meghajtójában szerepel egy Brailab 4-nek nevezett, 1984-re keltezett gép, amelyben a
  MEA8000 az F8h és F9h porton ül, 3,84 MHz-es órajellel [6]. A név és az évszám a MAME-é. Arató saját
  leírása 1985-öt mond (lásd lent).

## 1985

- **BraiLab Basic** (közlemény). Arató értekezése szerint az első BraiLab, „1985-ben”, egy HomeLab gép
  MEA8000 szintetizátoros kiegészítő blokkal. A HomeLab Lukács József és Endre Z80-as gépe; a BraiLab
  változatban 64 kilobájt RAM és öt darab 4 kilobájtos EPROM van, és a BASIC-je, az assemblere és a
  monitora is beszél [7]. A MEA8000 teljes magyar hangadatbázisa 4 kilobájt alatt maradt [7]. Az
  intézet saját történeti oldala ugyanezt az évet adja meg, és azt írja, hogy ez volt az első eszköz,
  amellyel a magyar vakok megismerkedhettek a számítástechnikával [22]. A fejlesztők 1994-es
  áttekintése szerint 1985 nyarán készült el, oktatási célra, és 48 kilobájt maradt szabadon a
  felhasználó programjainak [15].
- **Az első 23** (közlemény). Arató 1987-es cikke szerint a text-to-speech rendszert, „melyben az
  MTA Nyelvtudományi Intézete is segített”, 1985 nyarán építették be a Homelab 3-ba, és a
  Tudományszervezési és Informatikai Intézet megrendelésére 1985 őszére 23 BraiLab készült [38].
- **1985. szeptember 18.: a szabadalmi bejelentés** (közlemény). Az értekezés hivatkozik egy aznap
  Budapesten benyújtott szabadalmi bejelentésre: eljárás és berendezés hang szintetizálására,
  előnyösen „beszéd és/vagy ének” szótár nélküli, a vezérléssel azonos idejű előállítására [7].
- **Fejlesztőrendszer személyi számítógépen** (gyártó). A Philips folyóirata egy IBM PC-re és HP
  9816S-re készült rendszert ír le, amely elemzi a felvett beszédet, képként mutatja a paramétereit,
  és kódolja; a közepe egy „beszédadapter-doboz”, amely MEA8000 formáns szintetizátort használ, és
  amely továbbfejleszthető, ahogy új szintetizátorok jelennek meg [31]. A rendszer saját, 1985
  márciusi adatlapja OM8210-nek hívja, és már az új chipet nevezi meg: a szintetizátorkártyáján
  PCF8200 van, és egy foglalat a MEA8000-nek [40]. A Philips folyóirata 1986-ban a PCF8200-hoz
  való rendszerként mutatja be [1]. A cikk azzal kezdi, mire valók az ilyen chipek: a látássérülteknek a
  tárcsázott számot kimondó telefon, a beszélő írógép és sütő nagy segítség a mindennapokban; és
  előre tekint egy olyan navigációs rendszer beszédére, amely kompaktlemezről olvassa a térképeit
  [31].
- **1985. március: a PCF8200 papíron** (gyártó). A Philips 1986-os adatkönyve egy 1985 márciusi,
  „Development data” jelzésű PCF8200-adatlapot közöl: ez a legkorábbi keltezett dokumentum a
  chipről, amelyet találtunk. Mellette, ugyanazzal a dátummal, egy bemutatókártya (OM8200), a hozzá
  való, 9 voltos elemről is működő bemutatódoboz (OM8201) és az OM8210 adatlapja áll. A MEA8000
  adatlapja ugyanebben a könyvben 1984 októberi [40].

## 1986

- **A PCF8200 a Philips folyóiratában** (gyártó). Egy későbbi, még mindig „Development data”
  jelzésű adatlap 1986 júliusi. A chip alkalmazásai között felsorolja a fogyatékos embereknek szánt segédeszközöket is [2]. A
  Philips saját folyóirata ugyanabban az évben mutatja be, egy bemutatókártyával (OM8200), amelyen
  akár tizenkét percnyi beszéd is elfér, és egy IBM PC-re készült beszédfejlesztő rendszerrel
  (OM8210) [1].
- **Az első magyar olvasógép** (közlemény). A Számítástechnikai Kutató Intézet Recognita nevű
  karakterfelismerő programja egy Proper 16 gépen fut, és soros vonalon küldi a felismert szöveget egy
  BraiLab Basicnek, amely felolvassa. Az értekezés ezt nevezi az első magyar olvasógépnek, és azt
  írja, hogy 1986-ban állították ki [7].
- **Egy flipper** (emulátor). A Stargame *Space Ship* (1986) és *White Force* (1987) gépében a
  hangchipek mellett egy MEA8000 is van [16].

## 1987

- **BraiLab Plus** (közlemény). A hardverkártyája 1987-ben készül el Arató útmutatásai alapján; a
  hardvert és a CP/M-kompatibilis alapszoftvert Lukács József és Endre tervezte. A Basichez hasonlóan
  Z80 és MEA8000 van benne. Beszélő szövegszerkesztőt, terminálkezelőt és adatbázis-kezelőt kap, és
  braille fordító- és nyomtatórendszert; az értekezés szerint ez a gép már valós munkarehabilitációs
  elvárásoknak is megfelel [7]. Az 1994-es áttekintés szerint 1987 végére készült el, és német
  nyelvű text-to-speech rendszert is kapott [15]. Arató abban az évben megjelent cikke szerint a
  KFKI a 77 Műszeripari Szövetkezettel dolgozott rajta: 64 kilobájt ROM és 256 kilobájt RAM, ebből
  186 kilobájt RAM-lemez [38].
- **95 gép** (közlemény). Kiss, Arató, Lukács, Sulyán és Vaspöri abban az évben megjelent cikke
  bemutatja a „Braille-Lab”-ot és a „Braille-Lab+”-t, közli, hogy a vakok országos szövetsége
  jóváhagyta és átvette a gépet, és meg is számolja: eddig 95 darabot helyeztek üzembe [8]. A hangot
  is leírja: 218 keret, úgy elrendezve, hogy minden hangkapcsolatot szomszédos keretek adnak ki, a
  minőség rovására: első hallásra nehezen érthető, a rendszeres használóknak viszont semmi gondot nem
  okoz [8]. Arató ugyanabban az évben megjelent saját cikke így számol: „Ma kb. 30 gép működik és
  további 60 gyártása van folyamatban” [38].
- **1987. október: vak gyerekek programozói versenyen** (későbbi beszámoló). A pécsi Medisoft '87
  kiállításon, az országban először, külön kategóriában vak és gyengénlátó általános iskolások is
  versenyeznek. Három iskola küld csapatot. A gyerekek kilenc hónapja tanulnak BASIC-ben
  programozni, a dombóvári Color Ipari Szövetkezet gyártotta BraiLabon. Kovács Győző, a Neumann
  János Számítógép-tudományi Társaság alelnöke, a zsűri vezetője végignézte, ahogy egy vak gyerek
  hallás után megtalálja és egy pillanat alatt kijavítja a hibáját: „ha nem látom, nem hiszem”
  [38].
- **A Scriptovox mint olvasógép** (múzeum, közlemény). Olaszy és Gordos az edinburgh-i európai
  beszédtechnológiai konferencián mutatja be [13]. A Commodore 64 párhuzamos portjára csatlakoztatva
  Microvox-64 néven került forgalomba, a sorozatgyártást a Magamicro szövetkezet végezte; évszámot a
  múzeum ehhez nem ad. Azt viszont hozzáteszi, hogy a kereskedelmi változat már a PCF8200-at
  használta [14c]. Ez az egyik a két magyar vonal közül, amely az egyik chipről átlép a másikra. A
  BraiLab fejlesztői Mikro-vox néven emlékeznek rá, amelynek Basic-vox szoftvere a vakoknak segített
  megtanulni a BASIC-et, és hozzáteszik: ezekből az eszközökből csak ötöt vásároltak meg [15]. A
  múzeum szerint sokan vásárolták [14c]; lehet, hogy a két forrás más vevőket számol.
- **Elindul a Multivox család** (múzeum). A múzeum a családot 1987-től 2002-ig keltezi, a mögötte álló
  közös munkát pedig 1983-tól: a Műszaki Egyetem adta a hardvert és a szoftvert, az MTA Fonetikai
  Laboratóriuma a fonetikai adatokat, a szabályokat és a nyelvi adaptációkat [14d].
- **A Pocketstem megkapja az új chipet** (közlemény). Az IPO 1987-es éves jelentése egy zsebméretű
  segédeszközt ír le, amely tárolt mondatokat mond ki azok helyett, akik nem tudnak beszélni. Öt
  prototípust 24 beszédsérült ember próbált ki rehabilitációs központokban, kórházakban és otthon,
  és az új beszédszintetizátor, a PCF8200 beépítése bekerült egy új változatba, amely kérésre női
  hangon is megszólal [35]. Ez a legkorábbi keltezhető eszköz, amelyről tudjuk, hogy PCF8200 van benne.

## 1988

- **A BraiLab németül beszél, és énekel** (közlemény). A *Beyond Number Crunching* című osztrák-magyar
  konferencián Arató bemutatja a BraiLab Plusba épített magyar és német nyelvű rendszerét. A
  MEA8000-re készült német adatbázist Olaszy Gábor segítségével dolgozták ki. Az énekhez, magyarul és
  németül, Arató mindkét adatbázisból külön változatot készített [7].
- **Ki fizette** (közlemény). A szövetség folyóirata Vaspöri Teréz előszavával közli újra Arató
  cikkét. Azt írja: a fejlesztések 1986 végéig „emberi jószándékból” folytak, barátok, ismerősök,
  munkatársak akaratából és a KFKI támogatásával; a BraiLab Basicet kifejlesztő csoport munkadíját
  a szövetség fizeti ki. 1986 novemberétől hivatalos téma, de anyagi fedezet nélkül, „tehát a
  fejlesztési költségeket a gépekre kell terhelni”. Megnevezi az adakozókat: a Fővárosi Kefe- és
  Seprűgyártó Vállalatot (százezer forint), a Fregat Sörözőt (ötvenkilencezer) és a Volán-Tefu egy
  brigádját, amely gyűjtésből és segélykoncertből mintegy 50–60 ezer forintot adott össze [38].
- **BraiLab a PC-re, nyomtatásban kérve** (későbbi beszámoló). Ugyanebben a számban Kovács Győző
  IBM-kompatibilis gépekkel felszerelt munkahelyeket sürget a vak programozóknak, „esetleg az IBM
  PC-re átdolgozott Brailab modullal kiegészítve” [38]. Ez két évvel az adapter előtt van.
- **1988. november: PCF8200 a nyomtatóporton, Franciaországban** (közlemény, későbbi beszámoló). A
  francia *Micro-Systèmes* közli az „Une synthèse vocale sur PC” című cikket: kis kártya PCF8200-zal
  a PC párhuzamos portjára, BASIC programmal és gépi kódú rutinnal. A cikk szerint a chip, amelyet
  Franciaországban az RTC, a Philips francia vállalata forgalmaz, „végre kereskedelmi forgalomban
  kapható” (saját fordítás) [41]. A cikk szerzője, aki az RTC-nél dolgozott, 2023 decemberében egy
  francia fórumon hozzáteszi, hogy a kártyához francia kifejezésekből és a számjegyekből álló
  szókészlet tartozott; hogy a PCF8200-hoz fonémakönyvtárat is készített a MEA8000-éből
  átalakítva, amely gyengébb lett, mert a két chip másképp modellezi a hangot; és hogy a PCF8200
  „kevesebb alkalmazásban szerepelt, mint a MEA8000” (saját fordítás). A programjai és a
  szókészletei hét darab 5¼ hüvelykes lemezen voltak, ezeket abban a hónapban postán elküldte a
  fórum egy másik tagjának [41].

## 1989

- **MULTIVOX a PCF8200-on** (közlemény). Olaszy az Eurospeech 1989-en: szöveg-beszéd átalakító rendszer
  IBM PC-re magyar, finn, német, eszperantó és olasz nyelven; a spanyol és a portugál készülőben. Egy
  nyelv programjai, adatai és szabályai legfeljebb 32 kilobájtot foglalnak, és egy új nyelv egy-három
  hónap munka. A MULTIVOX-ot a Philips PCF 8200 formáns szintetizátorra tervezték [10].
- **Multivox-8** (múzeum). A PCF8200-ra épülő különálló egység a PC párhuzamos portján, amelyet az
  egyes nyelvekre fejlesztett szoftverek vezérelnek. A múzeum nyolc nyelvet sorol fel: magyar, német,
  holland, spanyol, finn, olasz, arab és eszperantó [14e]. Ezek több év alatt készültek el: a cikkek
  az olaszt 1990-re és 1991-re, az arabot 1992-re teszik [11][12]. Európában a NIKOL Kkt. forgalmazza
  1989-től 2000-ig [14e]. A NIKOL Nikléczy Péter és Olaszy Gábor cége [21].

## 1990

- **BraiLab PC** (közlemény). „A BraiLab PC rendszer 1990-ben készült el.” A hardver egy jó minőségű
  hangszóróba épített PCF8200, végerősítővel és szűrővel. A chip az I²C buszán keresztül csatlakozik a
  PC nyomtatóportjára úgy, hogy annak csak néhány adatvezetékét használja, a csatlakozó pedig átmenő,
  így más eszköz is rádugható ugyanarra a portra. A fogyasztása olyan csekély, hogy a hangszóróba
  akkumulátor is építhető, és ekkor a hálózati adapter töltőként is üzemel; az ábra 6 voltos töltőt
  jelöl. Az adapter hardverének és az I²C illesztésnek a kialakításában Lukács
  József és Endre segített; készült szabályos centronics változat is [7].
- **Új hang az új chiphez** (közlemény). A beszédparaméterek 4 kilobájtról 20 kilobájtra nőnek, és
  ezúttal nem hétköznapi, hanem erősen artikulált beszédmintákból készülnek. A beszélő szoftver a
  kivételszótárral együtt 45 kilobájt, tárrezidens DOS-os ernyőfelolvasóként 53 kilobájt [7]. Ez a
  másik magyar vonal, amely a MEA8000-ről átlép a PCF8200-ra.
- **Barcelona: CIBERVEU** (későbbi beszámoló). A spanyol tiflotechnika egyik története 1990-re teszi
  Andrés Ursueguía Balbuena távközlési mérnök CIBERVEU vagy CIBERVOZ nevű rendszerét, és az első
  Spanyolországban gyártott beszédszintézisnek nevezi; célja a jobb érthetőség és a több nyelv volt,
  köztük a katalán [18].
- **A MULTIVOX az első beszédszintézis-műhelyen** (közlemény). Olaszy, Gordos és Németh Géza az első
  ESCA beszédszintézis-műhelyen mutatja be: magyar, német, finn, olasz és eszperantó IBM PC-n, a
  spanyol, a francia és a portugál készülőben, a „szabadon programozható Philips PCF8200 formáns
  szintetizátor chipen” (saját fordítás) [26].
- **1990-től 1991-ig: a MULTIVOX megtanul olaszul** (közlemény). Az olasz változat az eszperantóból
  készül, mert annak hangkészlete és szóhangsúlya közel áll hozzá [11].
- **Egy amerikai bevezető** (közlemény). A washingtoni RESNA-konferencián (1990. június 15–20.) Craig
  Gruber, Robert Cecil és Jeri Lynn Hoffman, az ohiói Solonban működő Innocomp munkatársai „The
  PCF8200 Formant Speech Synthesizer: A Primer” címmel mutatják be a chipet a kommunikációs
  segédeszközök építőinek. A következtetésük: a PCF8200 az alacsony fogyasztásával, a beszédadatok
  nagyfokú tömörítésével és az alacsony árával a hordozható beszédszintézis jobb megoldása lesz
  (saját fordítás). Hivatkoznak a Philips saját alkalmazási jelentésére is, amelyet H. W. Zelle és
  M. ten Have írt a chiphez (EDP8807 számú jelentés) [32].

## 1991

- **Eladják a német MULTIVOX-ot** (múzeum). A német nyelvű rendszer szabadalmát egy osztrák és egy
  német vállalat veszi meg [14e].
- **A legrégebbi BraiLab PC szoftver, amelyünk van** (program). Az Internet Archive-on a szerzők
  engedélyével közzétett BraiLab PC gyűjtemény 1991 és 2003 közötti változatokat őriz. A legkorábbi
  1991-es [20]. Az intézet történeti oldala a BraiLab PC-t szintén 1991-hez írja [22], és a fejlesztők
  1994-es áttekintése is: 1991-ben készítették el a BraiLab PC-t, egy PCF-8200 szintetizátor chipre
  épülő külső beszédkimeneti adaptert [15].
- **A PCF8200 kommunikációs segédeszközökben** (közlemény). Az Eurospeech 1991-en R. W. King olyan
  eszközöket ír le, amelyekkel olcsó szöveg-beszéd átalakító építhető kommunikációs segédeszközökbe,
  többféle akcentussal, férfi- és női hanggal: egy szerkesztőt egy fonémakészlet formáns- és
  gerjesztési adataihoz, amely a Philips PCF8200 egychipes soros formáns szintetizátorhoz készült
  [27].
- **A Philips Nederland nem szállítja tovább a PCF8200-at** (gyártó). A *Componenten Kompas*, a
  Philips Nederland alkatrészvásárlóinak küldött értesítője 1991. májusi számában kétsoros közlemény
  áll „Spraak-synthesizer niet meer leverbaar” címmel: „De spraak-synthesizer PCF 8200 is met
  onmiddellijke ingang niet meer leverbaar”, vagyis a PCF 8200 beszédszintetizátor azonnali
  hatállyal nem szállítható többé (saját fordítás) [49]. Ugyanez a szám a többi megszűnő
  alkatrésznél megadja az utolsó rendelési napot; ebben a közleményben nincs sem határidő, sem
  indoklás. A holland értékesítő szervezet szól itt a saját vevőihez: azt nem mondja meg, mikor
  gyártották utoljára a chipet, sem azt, mit tett a Philips más országokban. Az egyetlen PC-ROBOT
  kártyán, amelyet láttunk, a chip dátumkódja két évvel későbbi (lásd 1994-nél). Az értesítőnek az
  Internet Archive-on őrzött számaiban, 1990 júliusától 1996 áprilisáig, a chip neve többször nem
  fordul elő; ez a saját keresésünk a beolvasott oldalak felismert szövegében.

## 1992

- **Arató értekezése** (közlemény): *A BraiLab beszélő számítógépcsalád*, Budapest, 1992. A fenti
  BraiLab-tételek többségének ez a forrása [7]. Ekkor a PCF8200-ra írt német text-to-speech program
  már megvan, hangadatbázis még nincs hozzá [7].
- **MULTIVOX arabul** (közlemény). Sabah, Gordos és Olaszy két cikke 255 akusztikai építőelemet ír le,
  amelyek a szabadon programozható PCF-8200 formáns szintetizátor chipre készültek, és közli, hogy a
  MULTIVOX német, olasz, magyar, holland, finn és eszperantó nyelvre kereskedelmi forgalomban van
  [12].
- **Egy díj** (múzeum). A MULTIVOX-8 a *Software for Europe* verseny egyik magyar nyertese. A
  hannoveri CeBIT-en több ízben is bemutatták [14e].

## 1993

- **A Ciber232 nyomtatásban** (közlemény). A fogyatékos embereknek szánt beszéd- és nyelvtechnológiáról
  rendezett ESCA-műhelyen (Stockholm, 1993. május 31. – június 2.) Llisterri, Fernández, Gudayol,
  Poyatos és Martí arról számol be, hogyan fogadják a vak felhasználók a Ciber232-t, egy spanyol és
  katalán szöveg-beszéd átalakítót. A leírásuk ott ér véget, ahol a BraiLab PC-é: a végső hullámformát
  egy Philips PCF8200 formáns szintetizátor állítja elő (saját fordítás) [17]. A megkérdezett
  felhasználók egy része két éve használta, tehát 1991 körül már forgalomban lehetett; ez a mi
  következtetésünk, a cikk ilyen évszámot nem közöl.

## 1994

- **PC-ROBOT** (múzeum, program). Beszélő kártya a PC-ben, amelyből kívülről csak a hangszóró
  csatlakozója látszik; Tihanyi Attila (BME) tervezte, a NIKOL gyártotta 1994-től. Magyarul olvas fel,
  és négy oktáv terjedelemben énekel [14f]. A fennmaradt RobotVOX Multimedia 2.0, amely a kártya
  helyett Sound Blasteren szólal meg, a NIKOL 1994-es copyrightját viseli [21]. Azon az egy PC-ROBOT
  kártyán, amellyel ez a projekt dolgozott, egy Philips PCF8200 van, amelyet ennek a tárolónak a
  DOS-os meghajtója is meg tud szólaltatni ([dos_speaker/NOTES.md](dos_speaker/NOTES.md)). A chip
  dátumkódja 9318, vagyis 1993 18. hete; ez a saját megfigyelésünk.
- **BraiLab PC mindenütt** (későbbi beszámoló). Egy 1994 után írt hangoskönyv-katalógus program
  elsősorban a BRAILAB-PC beszélő adaptert támogatja, „amelyet a magyar vakok széles körben
  használnak” (saját fordítás) [19]. Az intézet saját történeti oldala később azt írta, hogy az
  MS-DOS éveiben szinte minden magyar vak a BraiLab PC segítségével használta a számítógépét [22].
- **Tíz év, visszatekintve** (közlemény). 1994 júliusában Vaspöri Teréz és Arató András, a BraiLab
  fejlesztői, áttekintik a magyarországi vakok számítógép-használatának egy évtizedét. A számaik:
  1993 végéig négyszáz BraiLab Basic, hetven BraiLab Plus és több mint kétszáz BraiLab PC adapter
  kelt el. Mintegy hatszáz tanulót számolnak a speciális iskolákban, 125-öt a középiskolákban és
  ötvenet a felsőoktatásban, és azt írják, hogy mindannyian beszélő számítógépet használnak [15].
- **A többi hang, ahogy a BraiLab készítői hallották** (közlemény). Ugyanez az áttekintés azt írja,
  hogy a Mikro-vox fejlesztői általános célú magyar text-to-speech programot készítettek a
  PCF8200-ra, amely mintegy 150 kilobájt rezidens memóriát igényel, képernyőolvasóval nem
  foglalkoztak, később pedig további nyelveket fejlesztettek hozzá. Megemlíti Király József PC
  Talkerét is, amely Sound Blaster hardveren szólt: a beszéde tisztább volt a PCF8200-énál, többe
  került, és sokkal több rezidens memóriát igényelt [15]. A PC-TALKER-ben egyáltalán nem volt
  beszédchip: Király saját hangjának felvételeiből kivágott elemeket fűzött össze. 1987-ben kezdte
  el, és az 1988-as budapesti vásáron mutatta be, a nyomtatóportra kötött átalakítóval.
  Az 1991-es Sound Blasteres kiadás előtt a puszta PC-hangszóróra is készültek változatok, a
  legkorábbi 1990. március 18-i keltezésű. A hangszórós és a Sound Blasteres kiadás egy
  testvérprojektben újra megszólal, az ő engedélyével [29].
- **Ciber 232P** (későbbi beszámoló). Ugyanaz a spanyol történet egy 1994-re keltezett Ciber 232P-t
  mutat a CIBERVEU-t követő „javított változatok” között [18]. Arról, hogy mi van benne, semmit sem
  találtunk nyomtatásban.

## 2000-től 2002-ig

- **A BraiLab CD és a BookReader** (közlemény). A Networkshop 2000 konferencián Molnár Árpád,
  Csizmazia Rafael, Vaspöri Teréz és Arató András (KFKI) bemutatja a BraiLab BookReadert: vakoknak
  szánt hordozható gép AMD Élan (Am386 SC300) processzorral és TMS320C31 jelfeldolgozó
  processzorral, CD-olvasóval, nyolcpontos braille billentyűzettel és négy nyíllal, ROM-DOS
  alatt. „Hibrid” hangoskönyveket játszik le, és a programjai között van a „soros vonali beszélő”
  is, amely a soros porton át Windows-os ernyőolvasókkal működik együtt; az angol kivonat a Linuxot
  is említi [37].
  Útközben az előadás három olyan dolgot rögzít a BraiLabról, amelyet máshol nyomtatásban nem
  találtunk. A PCF8200 beszerzése nehézzé vált, ezért a csoport Klatt-féle formáns szintetizátor
  modellt készített a TMS320C31-re. Ez a processzor, még a BookReader elkészülte előtt a BraiLab
  PC adapter dobozába téve, lett a BraiLab CD adapter. És „készült egy olyan emuláció is, mely az
  újabban megjelent Windows-os ernyőolvasókkal is tud beszélni”. Az előadás számokat is ad: a
  PCF8200 adatbázisa több mint 3000 különböző beszédkeretet tartalmaz, a PC és a CD adapter pedig
  több mint 1000 magyar vak embernek teszi lehetővé a számítógép használatát. Köszönetet mond a
  77 Elektronika Kft.-nek, amely minden BraiLab eszköz létrehozásában segített; a BookReader
  kifejlesztését az OMFB IKTA programja támogatta [37].
- **Multivox 4** (múzeum). Hardver nélküli Windows-program SAPI 4.0 felülettel, 2002-től szabadon
  letölthető: „Az első ingyenes magyar beszédszintetizátor szoftver” [14g]. Az Internet Archive-on a
  szerző kérésére közzétett oldala hozzáteszi, hogy a PCF8200 működését az egyetemen előbb egy TMS320
  jelfeldolgozó processzoron utánozták, és a szoftver ebből a munkából nőtt ki [23].
- **2002. október: a BraiLab a szövetség árukatalógusában** (későbbi beszámoló). Egy könyvtáros
  szaklap felkeresi a vakok szövetsége (MVGYOSZ) informatikai csoportját. Az egyik asztalon, két
  kis hangfal között egy BraiLab PC áll, a BASIC-re, majd a CP/M-re alapozott megoldás után „már
  a harmadik generáció képviselője”, és „a következő lépcső is látszik már: a BraiLab CD”. A cikk
  közöl egy részletet a szövetség árukatalógusából: Brailab CD 40 000 forint; Brailab PC 29 410;
  akkumulátoros Brailab PC 32 710; a PC adapterek tagságival 2000 forinttal olcsóbbak. A
  legolcsóbb külföldi hang, a cseh WinTalker 3.3, 69 000 forint, egy Windows-os képernyőolvasó
  pedig mintegy 150 ezer. A szövetség elektronikus könyvtárának szövegeit továbbra is „a még
  mindig legelterjedtebb DOS-os megoldásokkal” teszik hangzóvá. A Multivox program májusban
  került a kínálatba, a szövetségen keresztül száz licenc erejéig ingyen. A szövetség adatai
  szerint Magyarországon mintegy 44 ezer vak ember él, és közülük öt százalékra tehető azoknak a
  száma, akik számítógépet használnak [42].

## 2013

- **Az utolsó BraiLab PC-k a raktárban** (jegyzőkönyv). A Magyar Vakok és Gyengénlátók Országos
  Szövetsége (MVGYOSZ) Országos Elnöksége 2013. július 15-én ülésezik; az 5. napirendi pont: „Raktáron lévő Brailab PC-k további sorsának megvitatása”. A
  raktárban 73 darab Brailab PC és 5 darab „akus”
  van, vadonatújan, dobozban, 2 143 308 forint könyv szerinti értéken; egy-egy eszköz értéke
  26 000 forint volt, az akkumulátorosé 33 100. A jegyzőkönyv szerint: „A Brailab PC-k már
  kimentek a divatból, azokat a fiatalabb generáció sosem használta, nem ismeri.” Az elnökség azt
  javasolja, kérdezzék meg a beszélő segédeszközök forgalmazóit, tudják-e alkatrészként
  hasznosítani őket, a döntést pedig a következő ülésre hagyja [39].

## 2026

- **A gyűjtemények** (program). A BraiLab PC szoftvere, a PC-ROBOT és a Multivox 4 a szerzők
  engedélyével megjelent az Internet Archive-on [20][21][23].
- **Ez a tároló.** A BraiLab PC saját rezidens programja emuláció alatt fut, és az ötbájtos kereteit
  egy szoftveres PCF8200-nak küldi; 2026 novemberében egy valódi BraiLab PC adapterről felvétel
  készült, és a modellt ahhoz igazítottuk. A részletek az
  [src/talkhun_emu/README.md](src/talkhun_emu/README.md) és az
  [src/pcf8200/README.md](src/pcf8200/README.md) fájlban vannak. Ezek ennek a projektnek az
  eredményei, nem a fenti nyilvános források része.
- **A PC-ROBOT** NVDA-kiegészítőn keresztül újra megszólal a mai Windowson [14f].

## A MEA8000 máshol

Magyarországon kívül a MEA8000 főleg Franciaországban élt, ahol az otthoni számítógépek erre a
chipre épülő beszédbővítőket kaptak, és otthon, Hollandiában.

- **A TMPI** (Techni-musique & parole informatique) több 8 bites géphez (Thomson, Amstrad, Oric)
  készített beszédbővítőt, és a chip azért volt népszerű Franciaországban, mert ki tudta mondani a
  francia u-t [5]. Az Amstrad CPC-hez készültet a CPCWiki dokumentálja [4].
- **Thomson.** A MAME a Thomson gépekhez egy „Cedic-Nathan Speech Synthesizer” nevű bővítőt emulál a
  MEA8000-ével [16], a CPCWiki pedig őriz egy felvételt a chipről, amely egy Thomson TO8-on készült
  [4].
- **Egy könyv.** *Parole et micros: synthèse vocale* (1985), franciául, a chipről és a használatáról
  [4].
- **A Stargame flipperei:** lásd 1986-nál.
- **Hollandia: hang azoknak, akik nem tudnak beszélni** (későbbi beszámoló). A Tiepstem („gépelt
  hang”), amelyet Deliege írt le 1989-ben, billentyűzetről beszédet előállító rendszer volt azoknak,
  akik elvesztették a beszédképességüket; a diádjai az IPO-ban készültek, és a MEA8000
  paramétereire kódolták át őket. Mondatokat is elő tudott készíteni egy kisebb, hordozható
  segédeszköz, a Pocketstem számára (Waterham, 1989) [30]. Az IPO 1987-es jelentésében már
  mindkettő a felhasználók kezében van: a Pocketstem 28 tárolt mondata elég volt a korlátozott
  kommunikációhoz, azok, akik az intenzív osztályon átmenetileg elvesztették a beszédüket, nagyon
  kedvezően fogadták, és senkinek sem okozott gondot a szintetikus beszéd elfogadása vagy megértése [35].
- **A PCF8200-as Pocketstem belülről** (közlemény). F. L. C. Winthagen beszámolója az 1987.
  szeptember 1. és 1988. március 1. közötti eindhoveni szakmai gyakorlatáról a legrészletesebb
  leírás, amelyet a chipre épített eszközről ismerünk [50]. Az előd, a Compacte Spraakhulp I, és az
  első Pocketstem egyaránt MEA8000-rel készült. A Philips azóta bevezette ennek a beszédchipnek az
  utódját, a PCF8200-at, és a Pocketstem már ezzel működött, ami jobb hangminőséget adott, és
  lehetővé tette a női hangot, amelyre a régebbi chip nem volt képes.
  - *Sebesség.* A MEA8000 a sebességét csak megkétszerezni vagy megfelezni tudta, ettől a mondatok
    érthetetlenné váltak, ezért ezt sosem használták. A PCF8200-nak négy keretsebessége van. Tíz
    hallgató párosával hasonlított össze négyféle második felolvasást, és a hatvan választásból 29-et
    a valamivel gyorsabb (123%) kapott. A kész eszközben egy gomb második megnyomása gyorsabban
    ismétli meg a mondatot, a harmadik lassabban (73%). Egy második próbában, váratlan mondatokkal,
    a lassú felolvasás az esetek 70%-ában érthetővé tette azt a mondatot, amelyet elsőre nem
    értettek meg.
  - *Memória.* A PCF8200-nak egy mondathoz több memória kell, mint a MEA8000-nek (keretenként öt
    bájt négy helyett), ezért elhagyták a második dallamot, amelyet a régebbi változat minden
    mondathoz tárolt. Így a 32 kilobájtos EPROM-ból 14 kilobájt szabadult fel: ide került az ábécé
    betűi és egy betűzőábécé („anna, bernard, cornelis”), amelyeket háromállású kapcsolóval lehet
    kiválasztani.
  - *Hogyan készült a beszéd.* Szalagra mondták, az IPO VAX gépén az LVS programokkal a chip
    paramétereivé elemezték, átvitték egy Apple IIe-re, és ott egy BASIC program írta be az
    EPROM-ba. A programlista megnevezi a fájlokat: RONALDPCF, a vezérlőprogram, ahogy addig volt;
    FRANK, amelyet ez a beszámoló ír le; BLOK1, a mondatok, a 0800h címtől; SPELALFABET, 4700h-tól;
    ALFABET, 6300h-tól; TEKSTBLOK, a mondatok szövege, 7800h-tól. Fennmaradt lemezről nem tudunk.
  - *Amit olvasott.* Magáról a chipről a beszámoló egy 1985-ös Philips laboratóriumi jelentést
    idéz: M. ten Have, „System specification voice synthesizer PCF8200 (M4790)”. Ezt nem láttuk.
- **Franciaország: tanítórendszer vak és látó gyerekeknek** (közlemény). Ugyanazon az 1990-es
  RESNA-konferencián Burger, Beltrando, Liard és Sagot (INSERM, Párizs) egy IBM PC kompatibilis
  gépbe való kártyát ír le, amelyen a beszédrészleteket egy Philips RTC MEA 8000 állítja elő [32].

## A PCF8200 máshol

A Philips saját kártyáin kívül [1] minden PCF8200-ra épülő termék, amelyet nyomtatásban találtunk,
szerepel ezen az oldalon: Budapesten a Microvox-64, a BraiLab PC és a Multivox-8, Barcelonában a
Ciber232, Eindhovenben a későbbi Pocketstem (lásd 1987-nél), Franciaországban pedig egy folyóirat
PC-s kártyája (lásd 1988-nál). A PC-ROBOT a Multivox családhoz
tartozik, amelynek chipjeiként a múzeum a MEA8000-et, majd a PCF8200-at nevezi meg [14d]; a saját
oldala nem írja le, melyik chip van a kártyán [14f], de azon a kártyán, amellyel dolgoztunk,
PCF8200 van (lásd 1994-nél). Ha tudsz még egy termékről, kérlek, nyiss egy issue-t.

További nyomok. Többet a SpeechChips.com-on, Scott Savage beszédchip-múzeumában találtunk [28],
amelynek irodalomjegyzéke a fenti 1982-es cikkhez és szabadalomhoz is elvezetett [24][25]:

- **Kommunikációs segédeszközök:** King 1991-es eszközei erre a chipre készültek (lásd 1991-nél)
  [27], és az Innocomp 1990-es bevezetője is (lásd 1990-nél) [32]. Az Innocomp gyártotta a
  Say-It-All II Plust, amely szerepel egy 1990 júliusi, kommunikációs segédeszközökről szóló
  útmutatóban [36]. Ha egy ilyen gyártó bevezetőt ír a chipről, az arra utal, hogy az eszközei ezt
  használták, de az útmutató nem írja le, mi van az eszközben, és nem találtunk kézikönyvet vagy
  kártyát, amely kimondaná.
- **Egy autó** (későbbi beszámoló). A SpeechChips.com a BMW E38 navigációs egységét olyan gépként
  sorolja fel, amely PCF8200-on keresztül mondta be az útirányt [28]. Az oldal sem évszámot, sem
  forrást nem ad. Az adatlaphoz illene, amelynek alkalmazási listája az autóipari felhasználással
  kezdődik [2]. A BMW saját oktatási anyaga szerint a navigációs rendszerei az 1997-es E38 óta
  vannak használatban, és a rendszer a Philips Electronics által fejlesztett CARiN-ra épül [34], a
  Philips folyóirata pedig már 1985-ben elképzelte a beszédet egy ilyen rendszerben [31]. Ettől
  valószínű, hogy az egységben Philips beszédchip van. Bizonyítani nem bizonyítja.
- **Egy autó hangja, a chip saját formátumában** (program). A szoftver ennél többet mond. A BMW
  navigációs számítógépeit frissítő lemezen, amely a VDO Car Communication 1999-es szerzői jogi
  jelzését viseli, hét hangfájl van, 2000. május 31-i dátummal: német, brit angol, amerikai angol,
  francia, olasz, spanyol és svéd. Mindegyikben 93 kimondott kifejezés áll (a spanyolban 94),
  összesen mintegy 39 000 keret, és minden kifejezés pontosan olyan PCF8200-adatfolyam, amilyet az
  adatlap leír: a DAC erősítési tényezője (70h, néhánynál 50h), egy kezdő hangmagasság, a 00h 80h
  parancs, ötbájtos keretek, végül a 00h A0h leállító parancs [51]. Vagyis ehhez a chiphez
  kódoltak beszédet, hét nyelven, a BMW navigációjához. Ez a lemez saját olvasatunk szerinti
  tartalma. Azt a lemez nem mondja meg, hogy melyik számítógép játssza le ezeket a fájlokat, és
  azt sem, milyen chip van a lapján. Két utalást ad: a kiadási táblázata a mappát az „MMI93” alatt
  sorolja fel, a rendszerazonosítók listája pedig a navigációs számítógépet „CC93”-nak és „PHILIPS
  cctype”-nak nevezi. A fájlok neve férfihangra utal, és egy, ezekről a rendszerekről szóló
  útmutató szerint az első számítógép férfihangon, a második női hangon beszélt [51]. Ez az első
  számítógéphez kötné őket, de ez a mi következtetésünk, és a lapot nem láttuk.
- **Egy 1988-as chip.** Az ott lefényképezett PCF8200P-n a 8814-es kód áll, ami 1988 14. hete, ha
  úgy olvasandó, mint a többi Philips dátumkód [28]. A feliratot egy kis fényképről olvastuk le.

## A Ciber232 és ez a projekt

A Ciber232 azért szerepel ezen az időrenden, mert egy cikk megnevezi a chipjét. Ettől még nem része
ennek a szoftvernek. A Ciber232-ből és a Ciber 232P-ből semmi sincs sem ebben a tárolóban, sem a
kiadásaiban, és az, hogy itt szerepel, nem jelenti azt, hogy ezt tervezzük.

## Amit nem tudtunk eldönteni

- **Mikortól lehetett megvenni a MEA8000-et.** A Philips 1982 februárjában újonnan kifejlesztettnek
  nevezte [24]; a múzeum szerint 1983-ban került piacra [14b].
- **BraiLab Basic: 1984 vagy 1985.** A MAME 1984-et mond [6], Arató 1985-öt [7].
- **Hány BraiLab készült.** 1987-ig 95 darabot helyeztek üzembe [8]. 1993 végéig 400 BraiLab Basic,
  70 BraiLab Plus és több mint 200 BraiLab PC adapter kelt el [15]; az intézet történeti oldala
  megismétli a 400-at [22]. A múzeum az első gépekből több százról, a 90-es évekre pedig több ezer,
  felhasználóknál lévő BraiLab PC-ről ír [14b]. Arató 1987-es cikkében 1985 őszére 23 gép készült,
  mintegy 30 működik, és további 60 gyártása folyik [38]; az értekezésében 1992-ig mintegy 400
  alapgép, 60 BraiLab Plusz és 70 BraiLab PC adapter szerepel [7]. 2000-ben a PC és a CD adapter
  együtt „több mint 1000” embert szolgál [37], 2013-ban pedig a szövetségnek még 78 eladatlan
  darabja van [39].
- **Melyik HomeLab volt az első BraiLab.** Arató 1987-es cikke szerint a Homelab 3 [38], és a
  Neumann János Számítógép-tudományi Társaság informatikatörténeti adattára is ezt mondja: a gép
  „a Homelab háziszámítógép-család HomeLab-3 modelljének átalakított változata”, a dombóvári Color
  Ipari Szövetkezet gyártotta, 1985-ben bocsátották ki, mintegy 400 működő darabbal, 64 kilobájt
  RAM-mal és 20 kilobájt ROM-mal [48]. A MAME
  meghajtója „Brailab 4”-nek hívja a gépét [6]; egy múzeumi oldal a Homelab-4 különleges
  kiadásának nevezi, 1985-re teszi, és 4 MHz-es Z80-at és 64 kilobájt RAM-ot ad meg hozzá [43]; a
  HomeLab-rajongók saját honlapja pedig a gépek között, a HomeLab III és IV után, „BraiLab IV”-et
  sorol fel [44]. Egy gyűjtői ismertető sorrendben mondja el: a HomeLab 4 változatokat a dombóvári
  Color Ipari Szövetkezet gyártotta, a géppel „részt vettek a második iskolaszámítógép
  pályázaton, kevés sikerrel”, „később ehhez a típushoz a vakok számára kifejlesztettek egy
  beszélő opciót”, és „ezt a típust HomeLab 4 BraiLab néven forgalmazták” [46]. Egy 2014-es retró
  számítógépes blogbejegyzésben a 3-as és a 4-es is elfér: a Brailab
  IV-et „a Homelab IV unokatestvérének” nevezi, amely „egy MEA-8000 beszédszintetizátorral
  kibővített változat”, és hozzáteszi: „Készült korábbi Homelab változatból is házilag Brailab,
  pl. Brailab-3 néven” [45]. Ugyanez a bejegyzés azt írja, hogy a Homelab III és IV kit „már a
  Color Ipari Szövetkezet gyártmánya (is), 100 és 400 gép körüli példányszámban”; a számokhoz
  forrást nem nevez meg [45]. A magyar Wikipédia „HomeLab” szócikke (2026 áprilisi állapotában,
  forráshiányosnak jelölve) megismétli őket. A 400 egyben az eladott BraiLab Basicek száma is
  [7][15]; hogy ez több-e véletlennél, nem tudjuk megmondani.
- **A BraiLab CD: mikor, és mennyi.** Nyomtatásban kétszer találtuk: a 2000-es előadásban,
  amelyből annyi látszik, hogy azon a tavaszon már létezett [37], és a szövetség 2002-es
  árukatalógusában, amelyről szólva egy cikk még mindig a következő lépcsőnek nevezi [42]. Hogy mikor készült az első, hány darab
  volt belőle, és megtartotta-e a PCF8200 hangját, azt nem találtuk meg.
- **A BraiLab PC akkumulátoros változata.** 1992-ben lehetőségként szerepel [7], 2002-ben kapható
  [42], 2013-ban külön tartják számon [39]. Hogy hány készült, és mikortól, nem tudjuk.
- **A Windows-os emuláció.** A 2000-es előadás sem nevet, sem évszámot nem ad hozzá, és azt sem
  mondja meg, mit emulál [37]. A 2000 júniusi rezidens program második meghajtófelülete illik rá,
  de ez a mi olvasatunk. Hogy az adapter nélküli Windows-os beszédmotor mikor készült először,
  nem tudjuk.
- **BraiLab PC: 1990 vagy 1991.** Az értekezés szerint a rendszer 1990-ben készült el [7]. Az 1994-es
  áttekintés és az intézet oldala 1991-et mond [15][22], és a legrégebbi változat, amelyünk van,
  1991-es [20].
- **A PC-ROBOT első éve.** A múzeum szerint a NIKOL 1994-től gyártotta [14f]. Az Internet Archive-on
  lévő leírás, amelyet ez a projekt írt, 1990-től 1995-ig mondja [21]; a korábbi évszámra nincs
  keltezett dokumentumunk. Az általunk látott kártyán lévő chip 1993 tavaszán készült.
- **Mikortól lehetett megvenni a PCF8200-at.** Az 1985 márciusi adatlapon „Development data” áll
  [40], és az 1986 júliusin is [2]; egy francia folyóirat 1988 novemberében írja, hogy a chip
  „végre kereskedelmi forgalomban kapható” [41]; Nooteboom szerint a MEA8000 1988-ban kapta meg az utódját [30]; a legkorábbi dátumkód,
  amelyet chipen láttunk, 1988 tavaszáról való [28]. Az IPO 1987-es jelentésében viszont az „új
  beszédszintetizátor”, a PCF8200 már benne van a Pocketstemben [35], tehát abban az évben létezett
  a chip, és egy ottani hallgató 1987 szeptemberétől dolgozott vele, egy 1985-ös keltezésű Philips
  laboratóriumi specifikáció alapján [50]. Mindegyikhez illene, hogy 1985-től létezett papíron,
  1987-ben a fejlesztők kezében volt, és 1988-tól adták el nagyobb számban, de ez csak a mi
  feltevésünk.
- **Mikor szűnt meg a PCF8200 gyártása.** Valamikor 1993 és 2000 között. A legkorábbi keltezett
  jel arra, hogy a chip kifelé tartott, 1991 májusából való: a Philips Nederland ekkor közölte a
  vevőivel, hogy a chip azonnali hatállyal nem szállítható többé [49]. Ez egyetlen ország ellátását
  keltezi, semmi többet: a PC-ROBOT kártyán lévő chip 1993 tavaszán készült (lásd 1994-nél). 2000.
  március 4-én Dale Grover azt írta a Useneten,
  hogy a PCF8200 már nem kapható, „add hozzá a már nem létező egychipes beszédszintetizátorok
  hosszú listájához” (saját fordítás), és hogy a Philips nem válaszolt, amikor egy évvel korábban
  azt kérte, tegyék elérhetővé az alkalmazási jelentést [33].
- **A Ciber232 évszámai** a fenti kettőn túl.

## Források

1. Menno ten Have, „Speech synthesis: the complete approach with the PCF8200”, *Electronic Components
   and Applications*, 7. évf. 4. szám, 229–238. o. Philips; a szám copyrightja 1986.
   <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-7-No-4.pdf>
2. Philips, *PCF8200 Voice Synthesizer*, adatlap („Development data”), 1986. július. Egy beolvasott
   példánya a vintage-soundchip-collection gyűjteményben:
   <https://github.com/DL1XY/vintage-soundchip-collection/blob/main/PCF8200/PCF8200_datasheet.pdf>
3. A MEA8000 adatlapjai Mullard és Signetics néven, ugyanabban a gyűjteményben:
   <https://github.com/DL1XY/vintage-soundchip-collection/tree/main/MEA8000>
4. CPCWiki, „MEA8000” (utolsó szerkesztés: 2024. június 21.).
   <https://www.cpcwiki.eu/index.php/MEA8000>
5. Antoine Miné, `mea8000.cpp`, MAME projekt, 2006.
   <https://github.com/mamedev/mame/blob/master/src/devices/sound/mea8000.cpp>
6. `homelab.cpp`, MAME projekt.
   <https://github.com/mamedev/mame/blob/master/src/mame/homelab/homelab.cpp>
7. Arató András, *A BraiLab beszélő számítógépcsalád: műszaki leírás* (kandidátusi értekezés),
   Budapest, 1992. Magyar Elektronikus Könyvtár. <https://mek.oszk.hu/02000/02025/>
8. Kiss G., Arató A., Lukács J., Sulyán J., Vaspöri T., „Braille-Lab, a full Hungarian text-to-speech
   microcomputer for the blind”, *Magyar Fonetikai Füzetek* 17 (1987), 116–131. o.
   <https://real.mtak.hu/237547/>
9. Arató András, Kiss Gábor, Tajthy Tamás, „A MEA 8000 beszédszintetizátor Commodore 64 számítógépen
   működő fejlesztő rendszere”, *Magyar Fonetikai Füzetek* 15, 143–154. o. (a repozitórium szerint
   1986). <https://real.mtak.hu/237543/>
10. Olaszy Gábor, „MULTIVOX: a flexible text-to-speech system for Hungarian, Finnish, German,
    Esperanto, Italian and other languages for IBM-PC”, *Eurospeech 1989*, 2525–2528. o.
    <https://www.isca-archive.org/eurospeech_1989/olaszy89_eurospeech.html>
11. Olaszy Gábor, „Adaptation of the MULTIVOX text-to-speech system to Italian”, *Eurospeech 1991*,
    1247–1250. o. <https://www.isca-archive.org/eurospeech_1991/olaszy91_eurospeech.html>
12. M. A. Sabah, Gordos G., Olaszy G., „Acoustic building units for formant synthesis text-to-speech
    converter system for Modern Standard Arabic”, *Periodica Polytechnica Electrical Engineering*
    36/1 (1992), 39–52. o., <https://pp.bme.hu/ee/article/download/4507/3612/8265>; és „Data-base
    rule-system for the MULTIVOX text-to-speech converter application for Arabic language”, 36/2
    (1992), 93–105. o., <https://pp.bme.hu/ee/article/download/4512/3617/8270>
13. Olaszy G., Gordos G., „Automatic text-to-speech system applied in a reading machine”, European
    Conference on Speech Technology, Edinburgh, 1987, 25–29. o. A [14c] alapján idézzük; nem olvastuk.
14. *A magyar beszédtechnológia múzeuma* (Olaszy Gábor és Abari Kálmán), az oldalak utolsó frissítése:
    2026. szeptember 11.:
    - a. HungaroVox: <https://www.magyarbeszed.hu/tts-kezdetek/hungarovox_03/>
    - b. Brailab PC: <https://www.magyarbeszed.hu/tts-kezdetek/brailab_06/>
    - c. Scriptovox C-64: <https://www.magyarbeszed.hu/tts-kezdetek/scriptvox_05/>
    - d. A Multivox család: <https://www.magyarbeszed.hu/tts-multivox/>
    - e. MULTIVOX: <https://www.magyarbeszed.hu/tts-multivox/multivox_01/>
    - f. PC-robot: <https://www.magyarbeszed.hu/tts-multivox/pcrobot_02/>
    - g. MULTIVOX 4: <https://www.magyarbeszed.hu/tts-multivox/multivox_03/>
15. Vaspöri Teréz, Arató András, „Ten Years of Computer Use by Visually Impaired People in Hungary”,
    *Information Technology and Disabilities*, 1. évf. 3. szám, 1994. július. A folyóirat saját címe ma a
    kezdőlapjára vezet; archivált példány:
    <https://web.archive.org/web/20241004235239/https://easi.cc/itd/volume1/number3/arato.html>
16. `stargame.cpp` és `bus/thomson/speech.cpp`, MAME projekt.
    <https://github.com/mamedev/mame/blob/master/src/mame/pinball/stargame.cpp>,
    <https://github.com/mamedev/mame/blob/master/src/devices/bus/thomson/speech.cpp>
17. J. Llisterri, N. Fernández, F. Gudayol, J. J. Poyatos, J. Martí, „Testing user's acceptance of
    Ciber232, a text-to-speech system used by blind persons”, in *Speech and Language Technology for
    Disabled Persons*, ESCA-műhely, Stockholm, 1993, 203–206. o.
    <https://joaquimllisterri.cat/publicacions/Stockholm_93/>
18. Xavier Doménech Riera, „Historia de la Tiflotecnología en España”, *No Solo Usabilidad*, 9. szám,
    2010. <https://www.nosolousabilidad.com/articulos/tiflotecnologia.htm>
19. A „Tallózó” program saját oldala. <https://legeza.oszk.hu/histeng2.htm>
20. *BraiLab PC: Hungarian talking screen access system for blind users (KFKI, 1991–2003)*, Internet
    Archive. <https://archive.org/details/brailab-pc-archive>
21. *PC-ROBOT / RobotVOX Multimedia 2.0*, Internet Archive. <https://archive.org/details/pcrobot-archive>
22. „History of our solutions developed for the blind and autistic people”, Wigner Fizikai
    Kutatóközpont. Az oldal már nem érhető el; archivált példány:
    <https://web.archive.org/web/20231203004727/https://rehab.wigner.hu/en/node/36>
23. *Multivox 4*, Internet Archive. <https://archive.org/details/multivox-4>
24. H. E. van Brück, D. J. A. Teuling, „Integrated voice synthesiser”, *Electronic Components and
    Applications*, 4. évf. 2. szám, 1982. február, 72–79. o. Philips.
    <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-4-No-2.pdf>
25. Johannes N. Kroon, „Device for generating the audio information of a set of characters”, 4 783 810
    számú amerikai szabadalom, U.S. Philips Corp., elsőbbség: 1982. február 24., megadva: 1988.
    november 8. <https://patents.google.com/patent/US4783810A/en>
26. Olaszy Gábor, Gordos Géza, Németh Géza, „Phonetic aspects of the MULTIVOX text-to-speech system”,
    First ESCA Workshop on Speech Synthesis, 1990, 277–280. o.
    <https://www.isca-archive.org/ssw_1990/olaszy90_ssw.html>
27. R. W. King, „Tools and processes for developing low-cost and high-quality text-to-speech synthesis
    for communication aids”, *Eurospeech 1991*, 325–329. o.
    <https://www.isca-archive.org/eurospeech_1991/king91_eurospeech.html>
28. SpeechChips.com (Scott Savage), „Philips PCF8200” és „BMW E38 Navigation System unit”.
    <https://speechchips.com/chips/pcf8200.html>,
    <https://speechchips.com/devices/bmw-navigation.html>
29. *pctalker-nvda*: Király József PC-TALKER-e NVDA beszédszintetizátorként, a történetével a
    README-ben. <https://github.com/tgeczy/pctalker-nvda>
30. Sieb Nooteboom, „A brief history of speech synthesis in the former Institute for Perception
    Research (IPO), Eindhoven”. <https://www.siebnooteboom.nl/index.php/history>
31. M. ten Have, J. den Ouden, „Stand-alone speech development system using a personal computer”,
    *Electronic Components and Applications*, 7. évf. 1. szám, 1985, 2–6. o. Philips.
    <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-7-No-1.pdf>
32. *RESNA '90: Proceedings of the 13th Annual Conference*, Washington, D.C., 1990. június 15–20.
    (ERIC-dokumentum: ED 385 996): C. Gruber, R. Cecil, J. L. Hoffman, „The PCF8200 Formant Speech
    Synthesizer: A Primer”, 335–336. o.; D. Burger, E. Beltrando, C. Liard, J. Sagot, „A sound-based
    computer system for teaching both blind and sighted children”, a 135. oldaltól.
    <https://files.eric.ed.gov/fulltext/ED385996.pdf>
33. Dale Grover, a „Speech Synthesizer module under development - help needed!” című szálban,
    comp.robotics.misc, 2000. március 4. <https://groups.google.com/g/comp.robotics.misc/c/Yai2gU_Ti74>
34. BMW, „On Board Monitor and Navigation Systems: Overview” (szervizoktatási anyag), a DiagnostData
    oldalán közölt formában.
    <https://diagnostdata.com/bmw/7-series/e38-1994-1998/remont/gauges-instrument-panels/on-board-monitor-and-navigation-systems-overview-e38-ee39-e46-e52-e65-e85/overview/>
35. H. E. M. Melotte, „Developments” (a Communication Aids for the Handicapped munkacsoport
    beszámolója), valamint a jelentés bevezetője, in *IPO Annual Progress Report* 22, 1987, 124–125.
    o. Institute for Perception Research, Eindhoven. Az egyetem szervere ennek írásakor nem
    válaszolt; archivált példány:
    <https://web.archive.org/web/20240417191115/http://alexandria.tue.nl/tijdschrift/IPO%2022.pdf>
36. Beth Mineo, *Augmentative and Alternative Communication. Tech Use Guide: Using Computer
    Technology*, Council for Exceptional Children, 1990. július (ERIC-dokumentum: ED 339 152).
    <https://files.eric.ed.gov/fulltext/ED339152.pdf>
37. Molnár Árpád, Csizmazia Rafael, Vaspöri Teréz, Arató András, „Nyílt architektúrájú mobil
    kommunikációs rendszer vakoknak”, Networkshop 2000, Gödöllő, a konferencia CD-jén az 51.
    előadás, ott „Nyílt rendszer - mobil, kommunikációs eszköz a vakoknak” címmel. A konferencia
    oldala már nem szolgálja ki; archivált példányok: az előadás,
    <http://web.archive.org/web/20060825043656/http://nws.iif.hu:80/ncd2000/docs/eloadas/51/index.htm>;
    a szerzők névjegye,
    <http://web.archive.org/web/20060823150321/http://nws.iif.hu/ncd2000/docs/nevjegy/nj51.htm>;
    a magyar kivonat,
    <http://web.archive.org/web/20060825043837/http://nws.iif.hu/ncd2000/docs/kivonat/ahu-51.htm>;
    az angol kivonat,
    <http://web.archive.org/web/20060825043631/http://nws.iif.hu/ncd2000/docs/kivonat/aen-51.htm>
38. *Vakok Világa* (a Vakok és Gyengénlátók Országos Szövetségének folyóirata), 1988/3. szám: Kovács
    Győző, „Egy diákversenyről, nagyon komolyan”, 3–5. o., átvétel a *Mikro Magazin* 1988/2.
    számából; Vaspöri Teréz, „Kedves olvasó”, 10. o.; Arató András, „Számítástechnikai
    segédeszközök...”, 11–13. o., átvétel a *Magyar Elektronika* 1987/8. számából. Elektronikus
    Periodika Archívum, Országos Széchényi Könyvtár.
    <https://epa.oszk.hu/01400/01434/00232/pdf/EPA01434_vakok_vilaga_1988_03.pdf>; archivált
    példány:
    <https://web.archive.org/web/20261128164242/https://epa.oszk.hu/01400/01434/00232/pdf/EPA01434_vakok_vilaga_1988_03.pdf>
39. Magyar Vakok és Gyengénlátók Országos Szövetsége (MVGYOSZ), az Országos Elnökség 2013. július
    15-i ülésének jegyzőkönyve (iktatószám: OE 324/2013), 5. napirendi pont.
    <https://mvgyosz.hu/wp-content/uploads/2018/10/Eln%C3%B6ks%C3%A9gi-%C3%BCl%C3%A9s-jegyz%C5%91k%C3%B6nyve-2013-07-15-ei.pdf>;
    archivált példány:
    <http://web.archive.org/web/20260106081510/https://mvgyosz.hu/wp-content/uploads/2018/10/Eln%C3%B6ks%C3%A9gi-%C3%BCl%C3%A9s-jegyz%C5%91k%C3%B6nyve-2013-07-15-ei.pdf>
40. Philips, *Data handbook: Integrated circuits, Book IC01, 1986. Radio, audio and associated
    systems; Bipolar, MOS*: MEA8000 (1984. október), 35–47. o.; OM8200, OM8201 és OM8210 (1985.
    március), 55–63. o.; PCF8200 (1985. március, „Development data”), 79–91. o. Szkennelt példánya
    a Bitsavers gyűjteményében:
    <https://bitsavers.org/components/philips/_dataBooks/1986_IC01_Philips_Radio_Audio_and_Associated_Systems.pdf>
41. „Une synthèse vocale sur PC”, *Micro-Systèmes*, 91. szám, 1988. november, a 105. oldaltól. A
    Forum Retrotechnique „Spécification PCF 8200” című szálában (2023. december) közzétett
    szkennekből olvastuk, a szerző ottani beszámolójával együtt.
    <https://forum.retrotechnique.org/t/specification-pcf-8200/110515>
42. Fejős László, „Megszólal a számítógép, hogy a látássérültek is használhassák”, *Könyvtári
    Levelező/lap*, 2002. október, 26–28. o. Elektronikus Periodika Archívum, Országos Széchényi
    Könyvtár. <https://epa.oszk.hu/00300/00365/00011/pdf/KLL_EPA00365_2002-10_026-028.pdf>;
    archivált példány:
    <https://web.archive.org/web/20261128172654/https://epa.oszk.hu/00300/00365/00011/pdf/KLL_EPA00365_2002-10_026-028.pdf>
43. „Homelab-4 Brailab”, HCM, a HomeComputer.de otthoniszámítógép-múzeuma, S. Walgenbach
    fényképével. <http://www.homecomputer.de/pages/f_info.html?Homelab-4_Brailab.html>; a szócikk
    szövege 2021-ben archiválva:
    <http://web.archive.org/web/20210401181107/http://www.homecomputer.de/pages/MachineInfo/Homelab-4_Brailab.html>
44. „Hardver”, *HOMELAB: a Homelab / Aircomp számítógépek honlapja* (homelab.8bit.hu). Az oldal
    azóta a homelab.homeserver.hu címre költözött, és ezt a lapot már nem szolgálja ki; 2019-es
    archivált példány:
    <http://web.archive.org/web/20190719020322/http://homelab.8bit.hu/?q=node/3>
45. „Gépismertető - A keleti blokk - Magyarország III.”, *RetEmu* (retró számítógépes blog), 2014.
    július 15. <https://retemu.blog.hu/2014/07/15/gepismerteto-_a_keleti_blokk-_magyarorszag_iii>;
    2014 augusztusi archivált példány:
    <http://web.archive.org/web/20140811043301/http://retemu.blog.hu:80/2014/07/15/gepismerteto-_a_keleti_blokk-_magyarorszag_iii>
46. „HomeLab és Aircomp16 számítógépek”, a HoldComputers gyűjtemény ismertetője; a fájl 2017
    novemberi, szerzőjeként Vidovenyecz Zsoltot nevezi meg.
    <https://www.holdcomputers.com/holdcomputers_elemei/doc/info/homelab.pdf>; 2024-es archivált
    példány:
    <http://web.archive.org/web/20240722110012/https://www.holdcomputers.com/holdcomputers_elemei/doc/info/homelab.pdf>
47. „BraiLab plus, beszélő számítógép”, *A jövő múltja: Informatika Történeti Kiállítás*,
    egy BraiLab Plus fényképével. <https://ajovomultja.hu/brailab-beszelogep>; archivált
    példányok: a lap,
    <http://web.archive.org/web/20260714163918/https://ajovomultja.hu/brailab-beszelogep>; a
    fénykép,
    <https://web.archive.org/web/20261128201828/https://ajovomultja.hu/sites/default/files/content_images/94_brailab.jpg>
48. „Brailab háziszámítógép”, Informatikatörténeti Fórum, Neumann János Számítógép-tudományi
    Társaság (7115. számú tétel, létrehozva 2016-ban, utoljára módosítva 2026. augusztus 3-án).
    <https://itf.njszt.hu/termek_hardware/brailab-hazi-szamitogep/>; archivált példány:
    <https://web.archive.org/web/20261128201933/https://itf.njszt.hu/termek_hardware/brailab-hazi-szamitogep/>
49. „Spraak-synthesizer niet meer leverbaar”, *Componenten Kompas*, 15. szám, 1991. május, 5. o.
    Philips Nederland B.V., Marktgroep Components, Eindhoven; ISSN 0924-1787. Az értesítő számai az
    Internet Archive-on: <https://archive.org/details/componenten-kompas>; ez a szám:
    <https://archive.org/download/componenten-kompas/Componenten_Kompas_15_1991_05.pdf>
50. F. L. C. Winthagen, *Uitbreiding van de pocketstem en ondersteuningsprogrammatuur* (A Pocketstem
    és a támogató programok bővítése), IPO-Rapport 679, Instituut voor Perceptie Onderzoek,
    Eindhoven, 1988. december 1.; szakmai gyakorlati beszámoló az Eindhoveni Műszaki Egyetem
    Villamosmérnöki Karán. <https://pure.tue.nl/ws/files/182955483/IPO_679.pdf>
51. BMW navigációs szoftverfrissítő lemez, „SW 4-1/00 (V32)”, VDO Car Communication Germany GmbH
    (szerzői jogi jelzés: 1999): a LANGUAGES/0200 mappában lévő hangfájlok, valamint az
    MMIRelease.table és a ccsysid.lst fájl. A lemezt ismerteti és elérhetővé teszi: „BMW E39:
    Navigation System Upgrades: (Computer, Display, Software, Maps)”, E39Source; ugyanez az útmutató
    szól a számítógépek hangjáról is. <https://www.e39source.com/blog/nav-guide/>
