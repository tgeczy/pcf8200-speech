# The chips behind BraiLab: a timeline of the MEA8000 and the PCF8200

[Magyarul: history-hu.md](history-hu.md)

BraiLab spoke through two Philips chips: the MEA8000 in the BraiLab Basic and Plus, and the PCF8200 in
the BraiLab PC. This page sets out, year by year, what the published record says about those two chips
and the machines built on them: in Budapest, in Barcelona, and in a few places nobody would look for a
relative of BraiLab.

Every entry names its source by a number in square brackets; the sources are listed at the end. Each
entry also says what kind of evidence it rests on:

- **paper:** a journal or conference paper, or a dissertation, by the people who built the thing;
- **maker:** the chip maker's own data sheet or journal;
- **museum:** the pages of *A magyar beszédtechnológia múzeuma* (magyarbeszed.hu), kept by Olaszy Gábor
  and Abari Kálmán, on systems Olaszy helped to build;
- **emulator:** what the MAME project records in the driver that emulates the machine;
- **program:** the software itself, preserved and readable today;
- **record:** an organisation's own minutes or accounts;
- **later account:** something written afterwards by someone else.

Where two sources disagree, both are given. Everything here can be checked in a public source.

## The two chips

- **MEA8000.** A formant speech synthesizer on one chip, by Philips; data sheets carry the Mullard and
  Signetics names [3]. It has no built-in voice and no microprocessor: the host sends it 32-bit frames,
  so the same chip can speak any language its host has data for [4]. Philips' own description: an
  8th-order filter "with three programmable formant frequencies and four programmable bandwidths",
  NMOS, a 4 kHz speech band [24]. MAME's model has four formant filters working at 8 kHz and frames
  of 8, 16, 32 or 64 ms [5].
- **PCF8200.** Philips' CMOS successor: "Like its predecessor the MEA8000, the PCF8200 uses vocal
  formant synthesis" [1]. It has five formant filters (male speech uses five, female four), a speech
  band of 0 to 5 kHz, frames from 8.8 to 88 ms, a bit rate of 455 to 4545 bits a second, a parallel bus
  and an I²C bus, and an 11-bit converter on the chip [1][2]. Its frames are five bytes long [2].
  CPCWiki notes that it "isn't backwards-compatible, but works similarly" [4]. It runs from a single
  5 V supply, typically drawing 10 mA, and has a stand-by mode. When speech stops it repeats the
  last frame once with no excitation, and then powers down with its clock switched off [40].
- **What both leave to the host.** Neither chip knows any language. Each product below had to bring
  its own table of sounds and its own rules for joining them, and that is why two machines with the
  same chip can sound so different.
- **Where they came from.** Sieb Nooteboom's history of speech synthesis at the Institute for
  Perception Research (IPO) in Eindhoven says the MEA8000 "was developed in the early eighties by
  Philips ELCOMA", the components division, as an integrated version of an earlier "voice response
  unit", and that the PCF8200 followed as its successor. The chip's own Dutch demonstration there
  calls it "the talking chip, developed by IPO, Nat. lab. and ELCOMA" (our translation) [30].

## The BraiLab models

Five machines carried the name. This list says what each one was, and where the record is thin; the
dated entries follow below.

- **BraiLab Basic** (1985). A HomeLab home computer with a MEA8000 added; its BASIC, assembler and
  monitor all speak [7]. Arató's article of 1987 says the speech went into "the Homelab 3 personal
  computer" (our translation) [38]; MAME calls the machine it emulates "Brailab 4" [6]; and a German
  home-computer museum site lists a "Homelab-4 Brailab" of 1985, "a special edition of the Homelab-4",
  with a photograph of a machine whose case reads HOMELAB-4 [43]. A later account says both
  existed: a "Brailab-3" built at home from the earlier HomeLab, and the Brailab IV [45]. One
  variant
  with a serial line was built and never made in series: it was the speaking half of the first
  Hungarian reading machine [7].
- **BraiLab Plus** (1987). A CP/M machine with a Z80 and a MEA8000, built for work [7]. A
  photograph in the Hungarian exhibition of computing history shows one: on its case a pictogram
  of a person walking with a white cane, the name BRAILAB PLUS with its I drawn as a cane, and
  "-77" after a small emblem [47]. The description of the photograph is ours.
- **BraiLab PC** (1990 or 1991). Not a computer: a loudspeaker box with a PCF8200 in it, on the PC's
  printer port [7]. It existed in at least three forms:
  - the ordinary adapter, which reaches the chip over I²C on a few of the port's data lines [7];
  - one with a rechargeable battery: "a battery can also be built into the loudspeaker, and then
    the mains adapter works as a charger too" (our translation) [7]. In 2013 the federation's
    storeroom still counted the two apart, as "Brailab PC" and "akus" (with battery), at 26,000 and
    33,100 forints [39]. Its catalogue of 2002 sells them at 29,410 and 32,710 forints, 2,000 less
    for members [42];
  - "a regular Centronics version" (our translation) [7], of which we know nothing more.
- **BraiLab CD** (by 2000). The BraiLab PC adapter's box with a TMS320C31 signal processor in it,
  running a Klatt formant synthesizer model. It was made because "by now even the PCF8200 has become
  harder and harder to get" (our translation), and is named for the hybrid talking book, which came
  on CD [37]. In the federation's catalogue of 2002 it costs 40,000 forints, and besides
  synthesized speech it "handles wav files too" (our translation) [42].
- **BraiLab BookReader** (2000). A closed, portable machine that plays hybrid talking books, with a
  braille keyboard; over a serial line it can also be the speaking device of a screen reader [37].
- **BraiLab under Windows.** The same paper: "An emulation was also made, which can talk with the
  Windows screen readers that have appeared more recently" (our translation) [37]. It does not say
  what imitates what. Two years on: BraiLab's programs are for DOS, "but with a supplement they can
  be used from Windows too" (our translation) [42]. The preserved programs show two ways in, and
  both end at the adapter [20]. The resident program dated June 2000 answers a second, numbered
  driver interface on the DOS multiplex interrupt (number D0h) besides its own; in our test of
  November 2026, JAWS 5.10 on Windows 98 with its synthesizer set to "DECtalk PC" found it at once
  and spoke through a real BraiLab PC, though a key press did not silence it. And a small program
  of May 2000 speaks what arrives on a serial line, with a table that turns what Window-Eyes and
  JAWS for Windows send for Hungarian accented letters and punctuation back into text. That is our
  reading of the programs and our own test; no paper we have found describes either.
- **A voice with no adapter.** The Windows speech engine that this repository's first add-on drives
  speaks with no BraiLab hardware at all (see the [README](README.md)). We have found nothing in
  print about it.
- **Not a BraiLab, but its voice.** PC Voice, a card for the PC by Szűcs László, which with Arató's
  permission took over his MEA8000 text-to-speech program "line by line" and uses his speech database
  unchanged [7].

## Before the chips

- **1979 to 1982: HungaroVox** (museum, paper). Hungary's first text-to-speech system, built at the
  Phonetics Department of the Linguistics Institute of the Hungarian Academy of Sciences by Olaszy
  Gábor, Nikléczy Péter and Kiss Gábor, and shown in 1982. The museum describes a shoebox-sized
  analogue formant synthesizer, the VOX-12, driven by a DEC PDP-11/34 the size of a bookcase [14a].
  A 1987 paper describes the Institute's research system as a Swedish OVE III synthesizer and a
  PDP-11/34 [8]. Either way: a room, not a chip.
- **The early 1980s: speech on one chip.** The same 1987 paper names the chips that made a talking
  appliance possible: "UAA1003, TMS5200, SC-01, SP0256, MEA8000" [8].

## 1982 to 1984: the MEA8000 arrives

- **February 1982: Philips announces the MEA8000** (maker). Philips' journal presents "our newly
  developed, totally digital integrated voice synthesiser MEA8000", and explains it with a Dutch
  street organ: the chip is the instrument, and the speech data is the punched-card score [24]. The
  article on the PCF8200 four years later uses the same organ [1].
- **24 February 1982: a talking-characters patent** (maker). A Philips patent with that priority
  date, by Johannes N. Kroon, describes a device that speaks characters, and makes a capital letter
  sound different from a small one by changing the voice instead of adding words. It names its
  synthesizer as the "PHILIPS MEA 8000" [25]. Screen readers still mark capitals by pitch today.
  IPO's report for 1987 credits Kroon with the 1983 design of the Typophone, a talking typewriter
  [35].
- **1983, in other accounts.** The museum says Philips put the chip on the market in 1983 [14b].
  CPCWiki lists a Philips publication of that year, "MEA8000 voice synthesizer: principles and
  interfacing" (Technical Publication 101), which we have not seen [4].
- **1982: work on Scriptovox begins** (museum). The speech group of the Technical University of
  Budapest, led by Gordos Géza, starts on machine speech with the Academy's Phonetics Laboratory;
  Olaszy Gábor develops the phonetic control, Takács György the development software. The circuit
  drives a MEA8000 [14c].
- **Before 1985: Arató's development systems** (paper). At the Central Research Institute for
  Physics (KFKI), Arató András had made an Intel SDK-85 kit talk in fixed English words so that blind
  people could use it. He adds a braille keyboard and a MEA8000 to it, and builds a second
  MEA8000 development system on a Commodore 64, with Kiss Gábor, to work out the Hungarian formant
  data [7]. The Commodore system is described in a paper of its own [9]. The fixed-word kit used a
  Digitalker synthesizer with 144 words [15].
- **1984, by MAME's dating: "Brailab 4"** (emulator). MAME's driver for the HomeLab computers of Lukács
  József and Endre includes a machine it calls Brailab 4, dated 1984, with a MEA8000 at ports F8h and
  F9h clocked at 3.84 MHz [6]. The name and the year are MAME's. Arató's own account gives 1985 (see
  below).

## 1985

- **BraiLab Basic** (paper). Arató's dissertation: the first BraiLab, "in 1985", is a HomeLab computer
  with an added MEA8000 block. The HomeLab is a Z80 machine by Lukács József and Endre; the BraiLab
  version has 64 KB of RAM and five 4 KB EPROMs, and its BASIC, assembler and monitor all speak [7].
  The whole Hungarian sound database for the MEA8000 stayed under 4 KB [7]. The institute's own
  history page gives the same year, and calls it the first device that let blind Hungarians get to
  know computers [22]. The developers' 1994 survey says it "was built in the summer of 1985", for
  teaching, with 48 KB left free for the user's programs [15].
- **The first 23** (paper). Arató's article of 1987: the text-to-speech system, "with which the
  Linguistics Institute of the Academy also helped", went into the Homelab 3 in the summer of 1985,
  and 23 BraiLabs were made for that autumn to the order of the Institute for Science Organisation
  and Informatics (our translations) [38].
- **18 September 1985: the patent application** (paper). The dissertation cites a patent application
  filed in Budapest on that day, for a method and device that synthesize speech "and/or singing" (our
  translation) with no dictionary, in real time [7].
- **A development system on a personal computer** (maker). Philips' journal describes a system for
  the IBM PC and the HP 9816S that analyses recorded speech, shows its parameters as a picture, and
  codes it, around a "speech adapter box" that "uses an MEA8000 formant synthesizer" and "can be
  upgraded as new synthesizers become available" [31]. The system's own data sheet, dated March
  1985, calls it the OM8210 and already names the new chip: its synthesizer card holds a PCF8200 "and
  a socket for the MEA8000" [40]. Philips' journal presents it for the PCF8200 in 1986 [1]. The
  article opens with what such chips are for: "For the visually handicapped, telephones
  that speak the numbers dialled and talking typewriters and ovens greatly assist day-to-day life",
  and looks ahead to speech in a navigation system that reads its maps from a compact disc [31].
- **March 1985: the PCF8200 on paper** (maker). Philips' data handbook for 1986 prints a PCF8200
  data sheet dated March 1985 and marked "Development data": the earliest dated document on the chip
  we have found. Beside it, with the same date, are a demonstration board (OM8200), a demonstration
  box for it that runs on a 9 V battery (OM8201), and the OM8210. The MEA8000's sheet in the same
  book is dated October 1984 [40].

## 1986

- **The PCF8200 in Philips' journal** (maker). A later data sheet, still marked "Development data",
  is dated July 1986. It lists "aids for the handicapped" among the chip's uses [2]. Philips' own journal introduces
  it the same year, with a demonstration board (OM8200) that holds up to twelve minutes of speech, and
  a speech development system for the IBM PC (OM8210) [1].
- **The first Hungarian reading machine** (paper). Recognita, the character-recognition program of the
  Computing Research Institute (SZKI), runs on a Proper 16 computer and sends the text it reads over a
  serial line to a BraiLab Basic, which speaks it. The dissertation calls this the first Hungarian
  reading machine, and says it was exhibited in 1986 [7].
- **A pinball machine** (emulator). Stargame's *Space Ship* (1986) and *White Force* (1987) carry a
  MEA8000 beside their sound chips [16].

## 1987

- **BraiLab Plus** (paper). Its hardware card is finished in 1987, to Arató's specification; the
  hardware and the CP/M-compatible system are by Lukács József and Endre. Like the Basic it has a Z80
  and a MEA8000. It adds a talking word processor, terminal program and database, and a braille
  translation and printing system; the dissertation says this machine already meets the demands of
  real work [7]. The 1994 survey has it ready "by the end of 1987", and supplied with a German
  text-to-speech system as well [15]. Arató's article of that year says KFKI was developing it with
  the 77 Műszeripari Szövetkezet, a cooperative: 64 KB of ROM and 256 KB of RAM, 186 KB of it a RAM
  disk [38].
- **95 machines** (paper). A paper of that year by Kiss, Arató, Lukács, Sulyán and Vaspöri introduces
  "Braille-Lab" and "Braille-Lab+", states that the Hungarian federation of the blind has approved and
  adopted the machine, and counts: "95 sets have been installed so far" [8]. It also describes the
  voice: 218 frames, laid out so that each pair of sounds is made of neighbouring frames, at some cost
  in quality: hard to follow at first hearing, and no trouble at all for its regular users [8].
  Arató's own article of the same year counts "about 30 machines working today, and another 60
  being made" (our translation) [38].
- **October 1987: blind pupils in a programming contest** (later account). At the Medisoft '87
  exhibition in Pécs, primary-school pupils who are blind or partially sighted compete in a
  category of their own, for the first time in the country. Three schools send teams. The children
  have been learning BASIC for nine months, on BraiLabs made by the Color cooperative of Dombóvár.
  Kovács Győző, vice-president of the John von Neumann Computer Society, who chaired the jury,
  watched a blind child find a mistake by ear and correct it at once: "if I had not seen it, I
  would not believe it" (our translation) [38].
- **Scriptovox as a reading machine** (museum, paper). Olaszy and Gordos present it at the European
  Conference on Speech Technology in Edinburgh [13]. Attached to the Commodore 64's parallel port it
  was sold as the Microvox-64, made in series by the Magamicro cooperative; the museum gives no year
  for that. It adds that the commercial version already used the PCF8200 [14c]. That is one of the
  two Hungarian lines crossing from one chip to the other. BraiLab's developers remember it as the
  Mikro-vox, whose Basic-vox software helped blind people learn BASIC, and add: "Only five of these
  devices were purchased" [15]. The museum says many people bought it [14c]; the two may be counting
  different buyers.
- **The Multivox family begins** (museum). The museum dates the family 1987 to 2002, and the joint
  work behind it, between the Technical University (hardware and software) and the Academy's Phonetics
  Laboratory (phonetic data, rules, languages), from 1983 [14d].
- **The Pocketstem takes the new chip** (paper). IPO's annual report for 1987 describes a
  pocket-size aid that speaks stored phrases for people who cannot. Five prototypes had been tried
  by 24 speech-impaired people in rehabilitation centres, hospitals and at home, and "the
  implementation of the new speech synthesizer PCF8200" has gone into a new version, "which
  optionally features a woman's voice" [35]. It is the earliest dated device we know of with a
  PCF8200 in it.

## 1988

- **BraiLab speaks German, and sings** (paper). At the Austrian-Hungarian conference *Beyond Number
  Crunching*, Arató demonstrates the Hungarian and German systems built into the BraiLab Plus. The
  German database for the MEA8000 was worked out with Olaszy Gábor's help. For singing, in Hungarian
  and in German, Arató made separate versions of both databases [7].
- **Who paid for it** (paper). The federation's magazine reprints Arató's article with a foreword
  by Vaspöri Teréz. Until the end of 1986, she writes, the work was done out of goodwill, by friends
  and colleagues with KFKI's support; the federation pays the fee of the group that developed the
  BraiLab Basic. Since November 1986 it has been an official project with no money behind it, so
  the cost of development is charged to the machines. She names the donors: a Budapest brush and
  broom factory (100,000 forints), the Fregat beer hall (59,000), and a transport company's work
  brigade, which raised some 50 to 60 thousand with a collection and a benefit concert [38].
- **A BraiLab for the PC, asked for in print** (later account). In the same issue Kovács Győző
  calls for workplaces for blind programmers on IBM-compatible computers, "perhaps with a BraiLab
  module reworked for the IBM PC" (our translation) [38]. That is two years before the adapter.
- **November 1988: a PCF8200 on the printer port, in France** (paper, later account). The French
  magazine *Micro-Systèmes* prints "Une synthèse vocale sur PC": a small card with a PCF8200 for the
  PC's parallel port, with a program in BASIC and a routine in machine code. It says the chip, sold
  in France by RTC, Philips' French company, is "at last commercially available" (our translation)
  [41]. Writing on a French forum in December 2023, the article's author, who worked at RTC, adds
  that it came with a vocabulary of French expressions and the digits, that he had made a phoneme
  library for the PCF8200 by converting the MEA8000's, of lower quality because the two chips model
  the voice differently, and that the PCF8200 "was used in fewer applications than the MEA8000"
  (our translation). His programs and vocabularies were on seven 5¼-inch disks, which he posted to
  another member of the forum that month [41].

## 1989

- **MULTIVOX on the PCF8200** (paper). Olaszy, at Eurospeech 1989: a text-to-speech system for the IBM
  PC in Hungarian, Finnish, German, Esperanto and Italian, with Spanish and Portuguese in progress.
  One language's programs, data and rules take at most 32 KB, and a new language takes one to three
  months. "MULTIVOX is designed to use the Philips PCF 8200 formant synthesizer" [10].
- **Multivox-8** (museum). An external unit built on the PCF8200, on the PC's parallel port, driven by
  software written for each language. The museum lists eight: Hungarian, German, Dutch, Spanish,
  Finnish, Italian, Arabic and Esperanto [14e]. They came over several years: the papers date Italian
  to 1990 and 1991 and Arabic to 1992 [11][12]. NIKOL sells it in Europe from 1989 to 2000 [14e].
  NIKOL is the company of Nikléczy Péter and Olaszy Gábor [21].

## 1990

- **BraiLab PC** (paper). "The BraiLab PC system was finished in 1990" (our translation). Its hardware
  is a PCF8200 with an amplifier and a filter, built into a good loudspeaker. The chip is reached over
  its I²C bus through the PC's printer port, using only a few of the port's data lines, and the
  connector passes through so that another device can share the port. It draws so little that a
  battery can be built into the loudspeaker, and then the mains adapter is its charger too; the
  drawing marks a 6 V charger. Lukács József and Endre helped with the adapter and the I²C code;
  a version with a regular printer-port interface was made as well [7].
- **A new voice for the new chip** (paper). The speech data grows from 4 KB to 20 KB, cut this time
  from carefully articulated speech instead of everyday speech. The talking software is 45 KB with its
  exception dictionary, and 53 KB as a memory-resident DOS screen reader [7]. This is the other
  Hungarian line crossing from the MEA8000 to the PCF8200.
- **Barcelona: CIBERVEU** (later account). A history of assistive technology in Spain dates to 1990
  the CIBERVEU or CIBERVOZ of the telecommunications engineer Andrés Ursueguía Balbuena, and calls it
  the first speech synthesis made in Spain, built to add intelligibility and languages, Catalan among
  them [18].
- **MULTIVOX at the first speech synthesis workshop** (paper). Olaszy, Gordos and Németh Géza describe
  it at the first ESCA workshop on speech synthesis: Hungarian, German, Finnish, Italian and
  Esperanto on IBM PCs, with Spanish, French and Portuguese on the way, speaking through the "Philips
  PCF8200 free programmable formant synthesizer chip" [26].
- **1990 to 1991: MULTIVOX learns Italian** (paper). The Italian version is derived from the Esperanto
  one, whose sounds and word stress are close to it [11].
- **An American primer** (paper). At the RESNA conference in Washington (15 to 20 June 1990), Craig
  Gruber, Robert Cecil and Jeri Lynn Hoffman of Innocomp, of Solon, Ohio, present "The PCF8200
  Formant Speech Synthesizer: A Primer" to people who build communication aids. Their conclusion:
  "The PCF8200 with its low power consumption, high degree of speech data compression and low cost
  will prove to be a superior solution to the portable speech synthesis problem." They cite Philips'
  own application report for the chip, by H. W. Zelle and M. ten Have (report EDP8807) [32].

## 1991

- **The German MULTIVOX is sold** (museum). An Austrian and a German company buy the patent of the
  German-language system [14e].
- **The oldest BraiLab PC software we have** (program). The BraiLab PC collection on the Internet
  Archive, published with its authors' permission, holds versions from 1991 to 2003. Its earliest
  build is from 1991 [20]. The institute's history page also puts the BraiLab PC at 1991 [22], and
  so does the developers' 1994 survey: "in 1991 we created BraiLab PC, an external speech output
  adapter built with PCF-8200 synthesizer chip" [15].
- **The PCF8200 in communication aids** (paper). At Eurospeech 1991, R. W. King describes tools for
  building low-cost text-to-speech for communication aids, with several accents and male and female
  voices: an editor for a phoneme set's formant and excitation data, written for the "Philips
  PCF8200 single chip serial formant synthesizer device" [27].
- **Philips Nederland stops supplying the PCF8200** (maker). The May 1991 issue of *Componenten
  Kompas*, the bulletin Philips Nederland sent to its component customers, carries a two-line notice
  headed "Spraak-synthesizer niet meer leverbaar": "De spraak-synthesizer PCF 8200 is met
  onmiddellijke ingang niet meer leverbaar" (the speech synthesizer PCF 8200 is no longer available,
  with immediate effect; our translation) [49]. For the other parts it withdraws, the same issue
  gives a last day for orders; this notice gives no date and no reason. It is the Dutch sales
  organisation speaking to its own customers: it does not say when the chip was last made, or what
  Philips did in other countries. The chip on the one PC-ROBOT card we have seen carries a date code
  two years later (see 1994). In the issues of the bulletin that the Internet Archive holds, July
  1990 to April 1996, the chip is not named again; that is our own search of the scans' recognised
  text.

## 1992

- **Arató's dissertation** (paper): *A BraiLab beszélő számítógépcsalád* ("The BraiLab talking computer
  family"), Budapest, 1992: the source for most of the BraiLab entries above [7]. In it the German
  text-to-speech program for the PCF8200 is written, and still has no sound database [7].
- **MULTIVOX in Arabic** (paper). Two papers by Sabah, Gordos and Olaszy describe 255 acoustic building
  units made for "the free programmable PCF-8200 formant synthesizer chip", and report MULTIVOX on
  sale for German, Italian, Hungarian, Dutch, Finnish and Esperanto [12].
- **A prize** (museum). MULTIVOX-8 is one of the Hungarian winners of the *Software for Europe*
  competition. It was shown at CeBIT in Hannover more than once [14e].

## 1993

- **Ciber232, in print** (paper). At the ESCA workshop on speech and language technology for disabled
  persons (Stockholm, 31 May to 2 June 1993), Llisterri, Fernández, Gudayol, Poyatos and Martí report
  on how blind users accept Ciber232, a Spanish and Catalan text-to-speech system. Their description
  ends where BraiLab PC's does: "the final waveform is generated by a Philips PCF8200 formant
  synthesizer" [17]. Some of the users they interviewed had had it for two years, which suggests it
  was in use by about 1991; that is our reading, not a date the paper gives.

## 1994

- **PC-ROBOT** (museum, program). A speech card inside the PC, with only a loudspeaker socket showing,
  designed by Tihanyi Attila of the Technical University and made by NIKOL from 1994. It reads
  Hungarian and sings over four octaves [14f]. The preserved RobotVOX Multimedia 2.0, which speaks
  through a Sound Blaster instead of the card, carries NIKOL's 1994 copyright [21]. The one PC-ROBOT
  card this project has worked with holds a Philips PCF8200, which this repository's DOS driver can
  feed ([dos_speaker/NOTES.md](dos_speaker/NOTES.md)). The chip's date code is 9318, the 18th week of
  1993; that is our own observation.
- **BraiLab PC everywhere** (later account). A catalogue of talking books for blind readers, written
  after 1994, "primarily supports the BRAILAB-PC speaking adaptor which is widely used by the
  Hungarian blinds" [19]. The institute's own history page later said that in the MS-DOS years
  nearly all blind Hungarians used their computers through BraiLab PC [22].
- **Ten years, looked back on** (paper). In July 1994 Vaspöri Teréz and Arató András, the developers
  of BraiLab, survey a decade of computer use by blind people in Hungary. Their count: "four hundred
  BraiLab Basic, seventy BraiLab Plus and more than two hundred BraiLab PC adapters sold by the end
  of 1993". They count about six hundred pupils in the special schools, 125 in secondary schools and
  fifty in higher education, and write: "All of these students use talking computers" [15].
- **The other voices, as BraiLab's makers heard them** (paper). The same survey says the Mikro-vox
  developers wrote a general Hungarian text-to-speech program for the PCF8200 that needs about 150 KB
  of resident memory, did not deal with screen readers, and later gained more languages. It also
  mentions Király József's PC Talker, on Sound Blaster hardware, whose speech "was purer than
  PCF8200's, cost more and required much more resident memory" [15]. PC-TALKER had no speech chip
  at all: it joined elements cut from recordings of Király's own voice. He began it in 1987 and
  showed it at the 1988 Budapest fair driving a converter on the printer port. Editions for the bare
  PC speaker came before the Sound Blaster one of 1991, the earliest dated 18 March 1990. The
  speaker and Sound Blaster editions speak again in a sibling project, with his permission [29].
- **Ciber 232P** (later account). The same Spanish history shows a Ciber 232P dated 1994, among the
  "improved versions" that followed CIBERVEU [18]. We have found nothing in print about what is
  inside it.

## 2000 to 2002

- **BraiLab CD and the BookReader** (paper). At the Networkshop 2000 conference, Molnár Árpád,
  Csizmazia Rafael, Vaspöri Teréz and Arató András of KFKI describe the BraiLab BookReader: a
  portable machine for blind users built on an AMD Élan (Am386 SC300) processor and a TMS320C31
  signal processor, with a CD-ROM drive, an 8-dot braille keyboard and four arrow keys, running
  ROM-DOS. It plays "hybrid" talking books, and among its programs is a "serial speech device for
  screen readers (Windows or Linux)" [37]. On the way there the paper records three things about
  BraiLab that we have found nowhere else in print. The PCF8200 had become hard to get, so the
  group wrote a Klatt formant synthesizer model for the TMS320C31. That processor, put into the
  BraiLab PC adapter's box before the BookReader was finished, became the BraiLab CD adapter. And
  "an emulation was also made, which can talk with the Windows screen readers that have appeared
  more recently" (our translation). The paper also counts: the PCF8200's database holds more than
  3000 different speech frames, and the PC and CD adapters let more than 1000 blind Hungarians use
  computers. It thanks 77 Elektronika Kft. for help with every BraiLab device; the BookReader was
  funded by the IKTA programme of the national committee for technological development (OMFB)
  [37].
- **Multivox 4** (museum). A Windows program with no hardware at all, with a SAPI 4.0 interface, free
  to download from 2002: "the first free Hungarian speech synthesizer software" (our translation)
  [14g]. Its Internet Archive page, published at its author's request, adds that the PCF8200 had first
  been imitated on a TMS320 signal processor at the university, and that the software grew out of
  that [23].
- **October 2002: BraiLab in the federation's catalogue** (later account). A librarians' monthly
  visits the informatics group of the federation of the blind (MVGYOSZ). A BraiLab PC stands on a
  desk between two small loudspeakers, "the third generation" after the BASIC and CP/M machines,
  and the next step "can already be seen": the BraiLab CD. The article prints part of the
  federation's catalogue: BraiLab CD, 40,000 forints; BraiLab PC, 29,410; BraiLab PC with a battery,
  32,710; the PC adapters 2,000 less for members. The cheapest foreign voice, the Czech WinTalker
  3.3, is 69,000, and a Windows screen reader costs about 150,000. Texts for the federation's
  electronic library are still made to speak "with the DOS solutions, which are still the most
  widespread" (our translation). The Multivox program has been in the catalogue since May, with a
  hundred free licences through the federation. By the federation's figures about 44,000 blind
  people live in Hungary, and some five per cent of them use a computer [42].

## 2013

- **The last BraiLab PCs in the storeroom** (record). The national board of the Hungarian
  Federation of the Blind and Partially Sighted (MVGYOSZ) meets on 15 July 2013; item 5 is the
  fate of the BraiLab PCs in stock. There are 73 BraiLab PCs and 5 with a battery, brand new and
  still in their boxes, with a book value of 2,143,308 forints; one had been worth 26,000 forints,
  the battery one 33,100. The minutes say: "The BraiLab PCs have gone out of fashion; the younger
  generation never used them and does not know them" (our translation). The board proposes asking
  the dealers in talking aids whether they could use them for parts, and leaves the decision to
  its next meeting [39].

## 2026

- **The collections** (program). The BraiLab PC software, PC-ROBOT and Multivox 4 are published on the
  Internet Archive with their authors' permission [20][21][23].
- **This repository.** The BraiLab PC's own resident program runs under emulation and sends its
  five-byte frames to a software PCF8200; a real BraiLab PC adapter was recorded in November 2026 and
  the model corrected from it. The details are in [src/talkhun_emu/README.md](src/talkhun_emu/README.md)
  and [src/pcf8200/README.md](src/pcf8200/README.md). These are this project's findings, not part of
  the published record above.
- **PC-ROBOT** speaks again on today's Windows through an NVDA add-on [14f].

## The MEA8000 elsewhere

Outside Hungary the MEA8000 lived mostly in France, where home computers got speech add-ons built
on it, and at home in the Netherlands.

- **TMPI** (Techni-musique & parole informatique) "provided speech extensions for several 8-bit
  computers (Thomson, Amstrad, Oric)", and the chip "was quite popular in France because of its
  ability to spell 'u'" [5]. CPCWiki documents the Amstrad CPC one [4].
- **Thomson.** MAME emulates a "Cedic-Nathan Speech Synthesizer" for the Thomson computers on its
  MEA8000 [16], and CPCWiki keeps a recording of the chip made on a Thomson TO8 [4].
- **A book.** *Parole et micros: synthèse vocale* (1985), in French, on the chip and its use [4].
- **Stargame's pinball machines:** see 1986.
- **The Netherlands: a voice for people who cannot speak** (later account). The Tiepstem ("typing
  voice"), described by Deliege in 1989, was a keyboard-to-speech system for people who had lost
  their speech; its diphones were made at IPO and re-coded for the MEA8000. It could also prepare
  utterances for a smaller portable aid, the Pocketstem (Waterham, 1989) [30]. IPO's 1987 report
  has both in users' hands: the Pocketstem's 28 stored utterances were enough for limited
  communication, people who had lost their speech for a time in intensive care reacted very positively,
  and nobody had trouble accepting or understanding the synthetic speech [35].
- **Inside the Pocketstem with the PCF8200** (paper). F. L. C. Winthagen's report of his placement at
  Eindhoven, from 1 September 1987 to 1 March 1988, is the fullest account we have of a device built
  on the chip [50]. Its forerunner, the Compacte Spraakhulp I, and the first Pocketstem both had the
  MEA8000. Philips had since "introduced a successor to this speech chip; the PCF8200", and the
  Pocketstem now had it, "which results in a better sound quality and the possibility of creating a
  woman's voice", which the older chip could not give (our translations).
  - *Speed.* The MEA8000 could only double or halve its speed, which left sentences beyond
    understanding, so that was never used. The PCF8200 has four frame speeds. Ten listeners compared
    four second readings in pairs, and the slightly faster one (123%) won 29 of the 60 choices. In
    the finished device a second press of a key repeats the sentence faster, and a third press
    slower (73%). In a second test, with sentences nobody would expect, the slow reading made a
    sentence understood in 70% of the cases where the first reading had failed.
  - *Memory.* The PCF8200 needs more memory for a sentence than the MEA8000 (five bytes a frame
    against four), so the second melody the older version kept for each sentence was dropped. That
    freed 14 kilobytes of the 32-kilobyte EPROM, which went to the letters of the alphabet and to a
    spelling alphabet ("anna, bernard, cornelis"), chosen by a three-position switch.
  - *How the speech was made.* Spoken on tape, analysed into the chip's parameters on IPO's VAX
    with its LVS programs, moved to an Apple IIe, and written into the EPROM there by a BASIC
    program. The listing names the files: RONALDPCF, the control program as it was; FRANK, the one
    this report describes; BLOK1, the sentences, from address 0800h; SPELALFABET, from 4700h;
    ALFABET, from 6300h; TEKSTBLOK, the sentences as text, from 7800h. We know of no surviving disk.
  - *What it read.* For the chip itself the report cites a Philips laboratory report of 1985,
    M. ten Have's "System specification voice synthesizer PCF8200 (M4790)". We have not seen it.
- **France: a teaching system for blind and sighted children** (paper). At the same 1990 RESNA
  conference, Burger, Beltrando, Liard and Sagot (INSERM, Paris) describe a board for IBM PC
  compatibles on which "spoken fragments are produced ... from a Philips RTC MEA 8000" [32].

## The PCF8200 elsewhere

Outside Philips' own boards [1], every PCF8200 product we have found in print is on this page:
Microvox-64, the BraiLab PC and Multivox-8 in Budapest, Ciber232 in Barcelona, the later
Pocketstem in Eindhoven (see 1987), and a French magazine's card for the PC (see 1988). PC-ROBOT
belongs
to the Multivox family, whose chips the museum names as the MEA8000 and then the PCF8200 [14d]; its
own page does not say which chip is on the card [14f], but the card we have worked with holds a
PCF8200 (see 1994). If you know of another product, please open an issue.

More traces. Several were found through SpeechChips.com, Scott Savage's museum of speech chips [28],
whose reference lists also led us to the 1982 article and patent above [24][25]:

- **Communication aids:** King's 1991 tools were written for the chip (see 1991) [27], and so was
  Innocomp's 1990 primer (see 1990) [32]. Innocomp made the Say-It-All II Plus, listed in a July
  1990 guide to communication aids [36]. A maker of such aids writing a primer on the chip suggests
  its aids used it, but the guide does not say what is inside, and we have found no manual or board
  that does.
- **A car** (later account). SpeechChips.com lists the navigation unit of the BMW E38 as a machine
  that gave its spoken directions through a PCF8200 [28]. The page gives no year and no source. It
  would fit the data sheet, whose list of uses begins with "automotive" [2]. BMW's own training text
  says its navigation systems "have been in use since the E38 in 1997" and that the system "is based
  on the CARiN(tm) system developed by Philips Electronics" [34], and Philips' journal had imagined
  speech in such a system in 1985 [31]. That makes a Philips speech chip in the unit likely. It does
  not prove it.
- **A car's voice, in the chip's own format** (program). The software says more. The disc that
  updates these BMW navigation computers, copyright 1999 by VDO Car Communication, holds seven voice
  files dated 31 May 2000: German, British English, American English, French, Italian, Spanish and
  Swedish. Each has 93 spoken phrases (the Spanish 94), about 39,000 frames in all, and every phrase
  is a PCF8200 stream exactly as the data sheet lays it out: the DAC amplitude factor (70h, in some
  50h), a start pitch, the command 00h 80h, five-byte frames, and the stop command 00h A0h [51]. So
  speech was encoded for this chip, in seven languages, for BMW's navigation. That is our own reading
  of the disc. The disc does not say which of the computers plays these files or what chip is on its
  board. It gives two hints: its release table lists the folder under "MMI93", and its list of system
  identifiers calls the navigation computer "CC93" and "PHILIPS cctype". The files are named for a
  male voice, and a guide to these systems says the first computer spoke with a male voice and the
  second with a female one [51]. That would put them with the first computer, but it is our
  inference, and we have seen no board.
- **A 1988 chip.** The PCF8200P photographed there carries the code 8814, the 14th week of 1988 if
  it reads like other Philips date codes [28]. The marking is read from a small photograph.

## Ciber232 and this project

Ciber232 is on this timeline because a paper names its chip. That does not make it part of this
software. Nothing from Ciber232 or Ciber 232P is included in this repository or in its releases,
and its place on this page is not a plan to include it.

## What we could not settle

- **When the MEA8000 could first be bought.** Philips called it newly developed in February 1982
  [24]; the museum says it reached the market in 1983 [14b].
- **BraiLab Basic: 1984 or 1985.** MAME says 1984 [6]; Arató says 1985 [7].
- **How many BraiLabs.** 95 installed by 1987 [8]. By the end of 1993: 400 BraiLab Basics, 70
  BraiLab Plus machines and more than 200 BraiLab PC adapters sold [15]; the institute's history page
  repeats the 400 [22]. The museum speaks of several hundred of the first machines and of several
  thousand BraiLab PCs with users by the 1990s [14b]. Arató's 1987 article has 23 made for the
  autumn of 1985, about 30 working and 60 more being made [38]; his dissertation, about 400 Basics,
  60 Plus machines and 70 PC adapters by 1992 [7]. In 2000 the PC and CD adapters together serve
  "more than 1000" people [37], and in 2013 the federation still has 78 unsold [39].
- **Which HomeLab the first BraiLab was.** Arató's 1987 article says the Homelab 3 [38], and so
  does the John von Neumann Computer Society's database of computing history: "a modified version
  of the HomeLab-3 model", made by the Color cooperative in Dombóvár, released in 1985, with
  about 400 working units, 64 KB of RAM and 20 KB of ROM (our translation) [48]. MAME's
  driver calls its machine "Brailab 4" [6]; a museum site calls it a special edition of the
  Homelab-4, dates it 1985, and gives it a Z80 at 4 MHz and 64 KB of RAM [43]; and the HomeLab
  enthusiasts' own site lists a "BraiLab IV" among the machines, after the HomeLab III and IV
  [44]. A collectors' information sheet tells it as a sequence: the HomeLab 4, made by the Color
  cooperative of Dombóvár, was entered in the second school-computer tender "with little
  success"; "later a talking option was developed for this type for the blind"; and that type was
  sold as the "HomeLab 4 BraiLab" (our translations) [46]. A retro-computing blog of 2014 has room
  for both a 3 and a 4. It calls the Brailab IV "a
  cousin of the Homelab IV", extended with a MEA-8000, and adds that Brailabs were also built at
  home from an earlier HomeLab, "for example under the name Brailab-3" (our translations) [45].
  The same post says the HomeLab III and IV kits were made by the Color cooperative, among others,
  in runs of about 100 and about 400 machines; it names no source for the figures [45]. Hungarian
  Wikipedia's article "HomeLab" (as of April 2026, marked as unsourced) repeats them. The 400 is
  also the number of BraiLab Basics sold [7][15]; whether that is more than a coincidence, we
  cannot say.
- **BraiLab CD: when, and how many.** We have found it in print twice: in the paper of 2000, which
  shows that it existed by that spring [37], and in the federation's catalogue of 2002, where an
  article still calls it the next step [42]. When it was first made, how many there were, and
  whether it kept the voice of the PCF8200, we could not find.
- **The battery version of the BraiLab PC.** Described as possible in 1992 [7], on sale in 2002
  [42] and counted apart in 2013 [39]. How many were made, and from when, we do not know.
- **The Windows emulation.** The paper of 2000 gives it no name and no date, and does not say what
  is emulated [37]. The second driver interface in the resident program of June 2000 fits it, but
  that is our reading. When the adapter-less Windows engine was first made, we do not know.
- **BraiLab PC: 1990 or 1991.** The dissertation says the system was finished in 1990 [7]. The 1994
  survey and the institute's page say 1991 [15][22], and the oldest build we have is from 1991 [20].
- **PC-ROBOT's first year.** The museum says NIKOL made it from 1994 [14f]. The description on its
  Internet Archive page, which this project wrote, says 1990 to 1995 [21]; we have no dated document
  for the earlier year. The chip on the card we have seen was made in the spring of 1993.
- **When the PCF8200 could first be bought.** Its data sheet of March 1985 is marked "Development
  data" [40], and so is the one of July 1986 [2]; a French magazine calls the chip "at last
  commercially available" in November 1988 [41]; Nooteboom writes that the MEA8000 got its successor "in 1988" [30]; the earliest date
  code we have seen on a chip is from the spring of 1988 [28]. But IPO's report for 1987 already has
  "the new speech synthesizer PCF8200" in the Pocketstem [35], so chips existed that year, and a
  student there worked with one from September 1987, from a Philips laboratory specification dated
  1985 [50]. On paper from 1985, in developers' hands in 1987 and sold in numbers from 1988 would fit
  all of them, but that is our guess.
- **When the PCF8200 stopped being made.** Somewhere between 1993 and 2000. The earliest dated sign
  that it was on its way out is from May 1991, when Philips Nederland told its customers that the
  chip was no longer available, with immediate effect [49]. That dates one country's supply and
  nothing more: the chip on the PC-ROBOT card was made in the spring of 1993 (see 1994). On 4 March
  2000 Dale Grover wrote on Usenet: "Yes,
  the PCF8200 is no longer available--add it to the long list of single-chip speech synthesizers no
  longer with us", and that Philips had not answered when he asked, the year before, to make its
  application report available [33].
- **Ciber232's dates,** beyond the two above.

## Sources

1. Menno ten Have, "Speech synthesis: the complete approach with the PCF8200", *Electronic Components
   and Applications*, vol. 7, no. 4, pp. 229–238. Philips; the issue is copyright 1986.
   <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-7-No-4.pdf>
2. Philips, *PCF8200 Voice Synthesizer*, data sheet ("Development data"), July 1986. A scan is kept in
   the vintage-soundchip-collection:
   <https://github.com/DL1XY/vintage-soundchip-collection/blob/main/PCF8200/PCF8200_datasheet.pdf>
3. MEA8000 data sheets under the Mullard and Signetics names, in the same collection:
   <https://github.com/DL1XY/vintage-soundchip-collection/tree/main/MEA8000>
4. CPCWiki, "MEA8000" (page last edited 21 June 2024). <https://www.cpcwiki.eu/index.php/MEA8000>
5. Antoine Miné, `mea8000.cpp`, the MAME project, 2006.
   <https://github.com/mamedev/mame/blob/master/src/devices/sound/mea8000.cpp>
6. `homelab.cpp`, the MAME project.
   <https://github.com/mamedev/mame/blob/master/src/mame/homelab/homelab.cpp>
7. Arató András, *A BraiLab beszélő számítógépcsalád: műszaki leírás* (candidate's dissertation),
   Budapest, 1992. Hungarian Electronic Library. <https://mek.oszk.hu/02000/02025/>
8. G. Kiss, A. Arató, J. Lukács, J. Sulyán, T. Vaspöri, "Braille-Lab, a full Hungarian text-to-speech
   microcomputer for the blind", *Magyar Fonetikai Füzetek* 17 (1987), pp. 116–131.
   <https://real.mtak.hu/237547/>
9. Arató András, Kiss Gábor, Tajthy Tamás, "A MEA 8000 beszédszintetizátor Commodore 64 számítógépen
   működő fejlesztő rendszere", *Magyar Fonetikai Füzetek* 15, pp. 143–154 (dated 1986 by the
   repository). <https://real.mtak.hu/237543/>
10. Gábor Olaszy, "MULTIVOX: a flexible text-to-speech system for Hungarian, Finnish, German,
    Esperanto, Italian and other languages for IBM-PC", *Eurospeech 1989*, pp. 2525–2528.
    <https://www.isca-archive.org/eurospeech_1989/olaszy89_eurospeech.html>
11. Gábor Olaszy, "Adaptation of the MULTIVOX text-to-speech system to Italian", *Eurospeech 1991*,
    pp. 1247–1250. <https://www.isca-archive.org/eurospeech_1991/olaszy91_eurospeech.html>
12. M. A. Sabah, G. Gordos, G. Olaszy, "Acoustic building units for formant synthesis text-to-speech
    converter system for Modern Standard Arabic", *Periodica Polytechnica Electrical Engineering*
    36/1 (1992), pp. 39–52, <https://pp.bme.hu/ee/article/download/4507/3612/8265>; and "Data-base
    rule-system for the MULTIVOX text-to-speech converter application for Arabic language", 36/2
    (1992), pp. 93–105, <https://pp.bme.hu/ee/article/download/4512/3617/8270>
13. G. Olaszy, G. Gordos, "Automatic text-to-speech system applied in a reading machine", European
    Conference on Speech Technology, Edinburgh, 1987, pp. 25–29. Cited from [14c]; not read by us.
14. *A magyar beszédtechnológia múzeuma* (Olaszy Gábor and Abari Kálmán), pages last updated
    11 September 2026:
    - a. HungaroVox: <https://www.magyarbeszed.hu/tts-kezdetek/hungarovox_03/>
    - b. Brailab PC: <https://www.magyarbeszed.hu/tts-kezdetek/brailab_06/>
    - c. Scriptovox C-64: <https://www.magyarbeszed.hu/tts-kezdetek/scriptvox_05/>
    - d. The Multivox family: <https://www.magyarbeszed.hu/tts-multivox/>
    - e. MULTIVOX: <https://www.magyarbeszed.hu/tts-multivox/multivox_01/>
    - f. PC-robot: <https://www.magyarbeszed.hu/tts-multivox/pcrobot_02/>
    - g. MULTIVOX 4: <https://www.magyarbeszed.hu/tts-multivox/multivox_03/>
15. Vaspöri Teréz, Arató András, "Ten Years of Computer Use by Visually Impaired People in Hungary",
    *Information Technology and Disabilities*, vol. 1, no. 3, July 1994. The journal's own address now
    leads to its front page; an archived copy:
    <https://web.archive.org/web/20241004235239/https://easi.cc/itd/volume1/number3/arato.html>
16. `stargame.cpp` and `bus/thomson/speech.cpp`, the MAME project.
    <https://github.com/mamedev/mame/blob/master/src/mame/pinball/stargame.cpp>,
    <https://github.com/mamedev/mame/blob/master/src/devices/bus/thomson/speech.cpp>
17. J. Llisterri, N. Fernández, F. Gudayol, J. J. Poyatos, J. Martí, "Testing user's acceptance of
    Ciber232, a text-to-speech system used by blind persons", in *Speech and Language Technology for
    Disabled Persons*, ESCA workshop, Stockholm, 1993, pp. 203–206.
    <https://joaquimllisterri.cat/publicacions/Stockholm_93/>
18. Xavier Doménech Riera, "Historia de la Tiflotecnología en España", *No Solo Usabilidad*, no. 9,
    2010. <https://www.nosolousabilidad.com/articulos/tiflotecnologia.htm>
19. The "Tallózó" (Browser) program's own page. <https://legeza.oszk.hu/histeng2.htm>
20. *BraiLab PC: Hungarian talking screen access system for blind users (KFKI, 1991–2003)*, Internet
    Archive. <https://archive.org/details/brailab-pc-archive>
21. *PC-ROBOT / RobotVOX Multimedia 2.0*, Internet Archive. <https://archive.org/details/pcrobot-archive>
22. "History of our solutions developed for the blind and autistic people", Wigner Research Centre for
    Physics. The page is no longer served; an archived copy:
    <https://web.archive.org/web/20231203004727/https://rehab.wigner.hu/en/node/36>
23. *Multivox 4*, Internet Archive. <https://archive.org/details/multivox-4>
24. H. E. van Brück, D. J. A. Teuling, "Integrated voice synthesiser", *Electronic Components and
    Applications*, vol. 4, no. 2, February 1982, pp. 72–79. Philips.
    <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-4-No-2.pdf>
25. Johannes N. Kroon, "Device for generating the audio information of a set of characters", US
    patent 4,783,810, U.S. Philips Corp., priority 24 February 1982, granted 8 November 1988.
    <https://patents.google.com/patent/US4783810A/en>
26. Gábor Olaszy, Géza Gordos, Géza Németh, "Phonetic aspects of the MULTIVOX text-to-speech system",
    First ESCA Workshop on Speech Synthesis, 1990, pp. 277–280.
    <https://www.isca-archive.org/ssw_1990/olaszy90_ssw.html>
27. R. W. King, "Tools and processes for developing low-cost and high-quality text-to-speech synthesis
    for communication aids", *Eurospeech 1991*, pp. 325–329.
    <https://www.isca-archive.org/eurospeech_1991/king91_eurospeech.html>
28. SpeechChips.com (Scott Savage), "Philips PCF8200" and "BMW E38 Navigation System unit".
    <https://speechchips.com/chips/pcf8200.html>,
    <https://speechchips.com/devices/bmw-navigation.html>
29. *pctalker-nvda*: Király József's PC-TALKER as NVDA speech synthesizers, with its history in the
    README. <https://github.com/tgeczy/pctalker-nvda>
30. Sieb Nooteboom, "A brief history of speech synthesis in the former Institute for Perception
    Research (IPO), Eindhoven". <https://www.siebnooteboom.nl/index.php/history>
31. M. ten Have, J. den Ouden, "Stand-alone speech development system using a personal computer",
    *Electronic Components and Applications*, vol. 7, no. 1, 1985, pp. 2–6. Philips.
    <https://www.worldradiohistory.com/Archive-Company-Publications/Philips-Technical-Review/Electronic-Compoinents/Electronic-Components-&-Apps-Vol-7-No-1.pdf>
32. *RESNA '90: Proceedings of the 13th Annual Conference*, Washington, D.C., 15–20 June 1990 (ERIC
    document ED 385 996): C. Gruber, R. Cecil, J. L. Hoffman, "The PCF8200 Formant Speech
    Synthesizer: A Primer", pp. 335–336; D. Burger, E. Beltrando, C. Liard, J. Sagot, "A sound-based
    computer system for teaching both blind and sighted children", from p. 135.
    <https://files.eric.ed.gov/fulltext/ED385996.pdf>
33. Dale Grover, in the thread "Speech Synthesizer module under development - help needed!",
    comp.robotics.misc, 4 March 2000. <https://groups.google.com/g/comp.robotics.misc/c/Yai2gU_Ti74>
34. BMW, "On Board Monitor and Navigation Systems: Overview" (service training text), as reproduced
    at DiagnostData.
    <https://diagnostdata.com/bmw/7-series/e38-1994-1998/remont/gauges-instrument-panels/on-board-monitor-and-navigation-systems-overview-e38-ee39-e46-e52-e65-e85/overview/>
35. H. E. M. Melotte, "Developments" (working group Communication Aids for the Handicapped), and the
    report's introduction, in *IPO Annual Progress Report* 22, 1987, pp. 124–125. Institute for
    Perception Research, Eindhoven. The university's server did not answer when this was written;
    an archived copy:
    <https://web.archive.org/web/20240417191115/http://alexandria.tue.nl/tijdschrift/IPO%2022.pdf>
36. Beth Mineo, *Augmentative and Alternative Communication. Tech Use Guide: Using Computer
    Technology*, Council for Exceptional Children, July 1990 (ERIC document ED 339 152).
    <https://files.eric.ed.gov/fulltext/ED339152.pdf>
37. Molnár Árpád, Csizmazia Rafael, Vaspöri Teréz, Arató András, "Nyílt architektúrájú mobil
    kommunikációs rendszer vakoknak" ("An open-architecture mobile communication system for the
    blind"), Networkshop 2000, Gödöllő, talk 51 on the conference CD, which lists it as "Nyílt
    rendszer - mobil, kommunikációs eszköz a vakoknak". The conference's site no longer serves it;
    archived copies: the paper,
    <http://web.archive.org/web/20060825043656/http://nws.iif.hu:80/ncd2000/docs/eloadas/51/index.htm>;
    the authors' card,
    <http://web.archive.org/web/20060823150321/http://nws.iif.hu/ncd2000/docs/nevjegy/nj51.htm>;
    the English abstract,
    <http://web.archive.org/web/20060825043631/http://nws.iif.hu/ncd2000/docs/kivonat/aen-51.htm>
38. *Vakok Világa* (the monthly of the Hungarian federation of the blind and partially sighted),
    1988, no. 3: Kovács Győző, "Egy diákversenyről, nagyon komolyan", pp. 3–5, reprinted from *Mikro
    Magazin*, 1988, no. 2; Vaspöri Teréz, "Kedves olvasó", p. 10; Arató András, "Számítástechnikai
    segédeszközök...", pp. 11–13, reprinted from *Magyar Elektronika*, 1987, no. 8. Electronic
    Periodicals Archive, National Széchényi Library.
    <https://epa.oszk.hu/01400/01434/00232/pdf/EPA01434_vakok_vilaga_1988_03.pdf>; an archived copy:
    <https://web.archive.org/web/20261128164242/https://epa.oszk.hu/01400/01434/00232/pdf/EPA01434_vakok_vilaga_1988_03.pdf>
39. Magyar Vakok és Gyengénlátók Országos Szövetsége (MVGYOSZ), minutes of the national board's
    meeting of 15 July 2013 (reference OE 324/2013), item 5.
    <https://mvgyosz.hu/wp-content/uploads/2018/10/Eln%C3%B6ks%C3%A9gi-%C3%BCl%C3%A9s-jegyz%C5%91k%C3%B6nyve-2013-07-15-ei.pdf>;
    an archived copy:
    <http://web.archive.org/web/20260106081510/https://mvgyosz.hu/wp-content/uploads/2018/10/Eln%C3%B6ks%C3%A9gi-%C3%BCl%C3%A9s-jegyz%C5%91k%C3%B6nyve-2013-07-15-ei.pdf>
40. Philips, *Data handbook: Integrated circuits, Book IC01, 1986. Radio, audio and associated
    systems; Bipolar, MOS*: MEA8000 (October 1984), pp. 35–47; OM8200, OM8201 and OM8210 (March
    1985), pp. 55–63; PCF8200 (March 1985, "Development data"), pp. 79–91. A scan is kept at
    Bitsavers:
    <https://bitsavers.org/components/philips/_dataBooks/1986_IC01_Philips_Radio_Audio_and_Associated_Systems.pdf>
41. "Une synthèse vocale sur PC", *Micro-Systèmes*, no. 91, November 1988, from p. 105. We have read
    it in the scans posted, with its author's own account, in the thread "Spécification PCF 8200",
    Forum Retrotechnique, December 2023.
    <https://forum.retrotechnique.org/t/specification-pcf-8200/110515>
42. Fejős László, "Megszólal a számítógép, hogy a látássérültek is használhassák", *Könyvtári
    Levelező/lap*, October 2002, pp. 26–28. Electronic Periodicals Archive, National Széchényi
    Library. <https://epa.oszk.hu/00300/00365/00011/pdf/KLL_EPA00365_2002-10_026-028.pdf>; an
    archived copy:
    <https://web.archive.org/web/20261128172654/https://epa.oszk.hu/00300/00365/00011/pdf/KLL_EPA00365_2002-10_026-028.pdf>
43. "Homelab-4 Brailab", HCM, the home computer museum at HomeComputer.de, with a photograph by
    S. Walgenbach. <http://www.homecomputer.de/pages/f_info.html?Homelab-4_Brailab.html>; the
    entry's text, archived in 2021:
    <http://web.archive.org/web/20210401181107/http://www.homecomputer.de/pages/MachineInfo/Homelab-4_Brailab.html>
44. "Hardver", *HOMELAB: a Homelab / Aircomp számítógépek honlapja* (homelab.8bit.hu). The site has
    since moved to homelab.homeserver.hu and no longer serves this page; an archived copy of 2019:
    <http://web.archive.org/web/20190719020322/http://homelab.8bit.hu/?q=node/3>
45. "Gépismertető - A keleti blokk - Magyarország III.", *RetEmu* (a retro-computing blog), 15 July
    2014. <https://retemu.blog.hu/2014/07/15/gepismerteto-_a_keleti_blokk-_magyarorszag_iii>; an
    archived copy of August 2014:
    <http://web.archive.org/web/20140811043301/http://retemu.blog.hu:80/2014/07/15/gepismerteto-_a_keleti_blokk-_magyarorszag_iii>
46. "HomeLab és Aircomp16 számítógépek", an information sheet of the HoldComputers collection; the
    file is dated November 2017 and names Vidovenyecz Zsolt as its author.
    <https://www.holdcomputers.com/holdcomputers_elemei/doc/info/homelab.pdf>; an archived copy of
    2024:
    <http://web.archive.org/web/20240722110012/https://www.holdcomputers.com/holdcomputers_elemei/doc/info/homelab.pdf>
47. "BraiLab plus, beszélő számítógép", *A jövő múltja: Informatika Történeti Kiállítás* (the
    Hungarian exhibition of computing history), with a photograph of a BraiLab Plus.
    <https://ajovomultja.hu/brailab-beszelogep>; archived copies: the page,
    <http://web.archive.org/web/20260714163918/https://ajovomultja.hu/brailab-beszelogep>; the
    photograph,
    <https://web.archive.org/web/20261128201828/https://ajovomultja.hu/sites/default/files/content_images/94_brailab.jpg>
48. "Brailab háziszámítógép", Informatikatörténeti Fórum, Neumann János Számítógép-tudományi
    Társaság (entry 7115, created 2016, last changed 3 August 2026).
    <https://itf.njszt.hu/termek_hardware/brailab-hazi-szamitogep/>; an archived copy:
    <https://web.archive.org/web/20261128201933/https://itf.njszt.hu/termek_hardware/brailab-hazi-szamitogep/>
49. "Spraak-synthesizer niet meer leverbaar", *Componenten Kompas* no. 15, May 1991, p. 5. Philips
    Nederland B.V., Marktgroep Components, Eindhoven; ISSN 0924-1787. The run of the bulletin on the
    Internet Archive: <https://archive.org/details/componenten-kompas>; this issue:
    <https://archive.org/download/componenten-kompas/Componenten_Kompas_15_1991_05.pdf>
50. F. L. C. Winthagen, *Uitbreiding van de pocketstem en ondersteuningsprogrammatuur* (Extending
    the Pocketstem and its supporting programs), IPO-Rapport 679, Instituut voor Perceptie Onderzoek,
    Eindhoven, 1 December 1988; a placement report for the Faculty of Electrical Engineering of the
    Technical University of Eindhoven. <https://pure.tue.nl/ws/files/182955483/IPO_679.pdf>
51. BMW navigation software update disc "SW 4-1/00 (V32)", VDO Car Communication Germany GmbH
    (copyright notice 1999): the voice files in its folder LANGUAGES/0200, and its files
    MMIRelease.table and ccsysid.lst. The disc is described, and offered, in "BMW E39: Navigation
    System Upgrades: (Computer, Display, Software, Maps)", E39Source, which is also the guide quoted
    on the computers' voices. <https://www.e39source.com/blog/nav-guide/>
