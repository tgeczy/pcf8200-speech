# The BraiLab voices for Linux

[English](#english) · [Magyarul](#magyarul)

## English

A speech-dispatcher module, `sd_brailab`, for Orca, `spd-say` and anything else that speaks through
speech-dispatcher. One program, nothing else to install.

It needs **speech-dispatcher 0.11 or later**: from that version on the server plays a module's audio, and that is
how these voices speak. The installer checks, and says so on an older system instead of installing a voice that
would stay silent. The module answers the server exactly as speech-dispatcher's own modules do; that was checked
against the sources of 0.11.0, 0.11.1, 0.11.5, 0.12.0 and 0.12.1, and it runs on 0.11.1.

| Voice | What it is |
|---|---|
| BraiLab PC (PCF8200 emulation) | the BraiLab PC itself: its own 1991 program, TALKHUN, on an emulated 8086, speaking through a model of its speech chip, the Philips PCF8200 |
| BraiLab (software reconstruction) | the later software voice; an optional plug-in, see below |

TALKHUN's "furcsa" (weird) voice and a brighter sound are not voices in that list: they are two settings of the
BraiLab PC voice, see [Settings](#settings). A voice chosen under one of the older names ("BraiLab PC",
"BraiLab PC furcsa", "BraiLab TTS") still speaks; "BraiLab PC furcsa" is now the BraiLab PC voice, and it is the
setting that switches furcsa on.

### Install

```sh
tar -xzf brailab-*-linux-*.tar.gz
cd brailab-*-linux-*
sudo ./install.sh
killall speech-dispatcher
spd-say -o brailab "Jó napot kívánok"
```

In Orca: Preferences, Speech, Speech synthesizer: `brailab`, then the voice.

`sudo ./install.sh --default` also makes it the default synthesizer. `sudo ./uninstall.sh` removes everything
the installer added and gives `speechd.conf` back as it was.

### The software reconstruction voice

The package holds the BraiLab PC voice. The software reconstruction voice, "BraiLab (software reconstruction)" in
the list, is a binary plug-in of about 100 KB, kept as a separate download in the same release. The installer
asks whether you want it:

- answer yes, or run `sudo ./install.sh --with-tts`, and it is fetched, checked against its checksum and set up;
- answer no, or run `sudo ./install.sh --without-tts`, and you have the BraiLab PC voice, nothing missing;
- with no network, download `brailab-tts-plugin-linux-<arch>.tar.gz` from the release page on another machine
  and run `sudo ./install.sh --tts-file brailab-tts-plugin-linux-<arch>.tar.gz`.

You can run the installer again at any time to add the voice later. If the download fails, the BraiLab PC
voice is installed all the same.

### Settings

There is no settings window: the settings are lines in a text file.

| Line | What it does |
|---|---|
| `BrailabIntonation 0` | the sentence melody off: each clause is held at the pitch it starts on (default `1`, on) |
| `BrailabFurcsa 1` | TALKHUN's "furcsa" (weird) voice (default `0`, off) |
| `BrailabSound bright` | the sound: `original`, the chip's own at 10 kHz (default); `bright`, the same voice at 48 kHz with its hiss carried on above 5 kHz; `bright-images`, that with the vowels brightened by their mirror images, experimental. `0`, `1` and `2` mean the same three |

`BrailabFurcsa` and `BrailabSound` belong to the BraiLab PC voice; the software reconstruction voice takes no
notice of them.

Two files are read, and a line in the second wins over the same line in the first:

- **For every session on the machine, a login screen's included:** `/etc/speech-dispatcher/modules/brailab.conf`.
  `sudo ./install.sh` writes it (and prints where, as `settings:`), and it explains each setting. A greeter such
  as LightDM runs speech-dispatcher as a user of its own, which has no file of its own, so the login screen's
  voice is set here. Editing it needs root. The installer writes it anew every time it runs, and keeps the
  voice settings made in it (`BrailabIntonation`, `BrailabFurcsa`, `BrailabSound`).
- **For one user:** `~/.config/brailab/sd_brailab.conf` (`$XDG_CONFIG_HOME/brailab/sd_brailab.conf` where that is
  set). You make this file yourself; it needs no root and survives reinstalling.

If the account that runs the installer has a speech-dispatcher configuration of its own
(`~/.config/speech-dispatcher/speechd.conf`), the installer writes its file beside that instead, as
`~/.config/speech-dispatcher/modules/brailab.conf`. That file serves that one account, and a login screen is not
served by it.

After editing either file: `killall speech-dispatcher` (Orca reconnects by itself).

### Building it yourself

```sh
./build_linux.sh                         # build/linux/sd_brailab
tools/package_linux.sh 4.0.0             # build/brailab-4.0.0-linux-<arch>.tar.gz
```

Any C and C++ compiler will do; there is nothing to install first. A build from source is the BraiLab PC
voice; the plug-in is not built from this repository, and the module is complete without it.

TALKHUN is Arató András and Vaspöri Teréz's work and is here with their permission; see `licenses/NOTICE.md`.

## Magyarul

Egy speech-dispatcher modul, az `sd_brailab`: az Orca, az `spd-say` és minden más program számára, amely a
speech-dispatcheren keresztül beszél. Egyetlen program, semmi mást nem kell hozzá telepíteni.

**Legalább 0.11-es speech-dispatcher** kell hozzá: ettől a verziótól kezdve játssza le a kiszolgáló a modulok
hangját, és ezek a hangok így szólalnak meg. A telepítő ezt ellenőrzi, és régebbi rendszeren szól, ahelyett hogy
olyan hangot telepítene, amely néma maradna. A modul pontosan úgy válaszol a kiszolgálónak, ahogy a
speech-dispatcher saját moduljai; ezt a 0.11.0, 0.11.1, 0.11.5, 0.12.0 és 0.12.1 forrásával vetettük össze, és
0.11.1-en fut.

| Hang | Mi ez |
|---|---|
| BraiLab PC (PCF8200 emulation) | maga a BraiLab PC: saját, 1991-es programja, a TALKHUN fut egy emulált 8086-oson, és a beszédchipje, a Philips PCF8200 modelljén keresztül szól |
| BraiLab (software reconstruction) | a későbbi, szoftveres hang; külön letölthető kiegészítő, lásd lent |

A TALKHUN „furcsa” hangja és a fényesebb hangzás nem külön hang ebben a listában, hanem a BraiLab PC hang két
beállítása: lásd a [Beállítások](#beállítások) részt. A korábbi neveken („BraiLab PC”, „BraiLab PC furcsa”,
„BraiLab TTS”) kiválasztott hang továbbra is megszólal; a „BraiLab PC furcsa” most a BraiLab PC hangot jelenti,
a furcsa hangot pedig a beállítás kapcsolja be.

### Telepítés

```sh
tar -xzf brailab-*-linux-*.tar.gz
cd brailab-*-linux-*
sudo ./install.sh
killall speech-dispatcher
spd-say -o brailab "Jó napot kívánok"
```

Az Orcában: Beállítások, Beszéd, Beszédszintetizátor: `brailab`, utána a hang.

A `sudo ./install.sh --default` alapértelmezett szintetizátorrá is teszi. A `sudo ./uninstall.sh` mindent
eltávolít, amit a telepítő hozzáadott, és a `speechd.conf` olyan lesz, amilyen előtte volt.

### A szoftveres rekonstrukciós hang

A csomagban a BraiLab PC hang van. A szoftveres rekonstrukciós hang, a listában „BraiLab (software
reconstruction)”, egy körülbelül 100 KB-os bináris kiegészítő, amely ugyanannak a kiadásnak külön letölthető
része. A telepítő megkérdezi, kéri-e:

- ha igennel válaszol, vagy a `sudo ./install.sh --with-tts` parancsot futtatja, a telepítő letölti,
  ellenőrzi az ellenőrzőösszegét, és beállítja;
- ha nemmel válaszol, vagy a `sudo ./install.sh --without-tts` parancsot futtatja, megvan a BraiLab PC
  hang, és semmi sem hiányzik;
- hálózat nélkül töltse le egy másik gépen a kiadás oldaláról a `brailab-tts-plugin-linux-<arch>.tar.gz`
  fájlt, és futtassa: `sudo ./install.sh --tts-file brailab-tts-plugin-linux-<arch>.tar.gz`.

A telepítőt bármikor újra lefuttathatja, ha később szeretné hozzáadni a hangot. Ha a letöltés nem sikerül,
a BraiLab PC hang akkor is települ.

### Beállítások

Beállítóablak nincs: a beállítások egy szövegfájl sorai.

| Sor | Mit csinál |
|---|---|
| `BrailabIntonation 0` | kikapcsolja a mondatdallamot: minden tagmondat azon a hangmagasságon marad, amelyen kezdődik (alapértelmezés: `1`, bekapcsolva) |
| `BrailabFurcsa 1` | a TALKHUN „furcsa” hangja (alapértelmezés: `0`, kikapcsolva) |
| `BrailabSound bright` | a hangzás: `original`, a chip saját hangzása 10 kHz-en (alapértelmezés); `bright`, ugyanaz a hang 48 kHz-en, a sziszegő hangok zaja 5 kHz fölött is folytatódik; `bright-images`, ugyanez, de a magánhangzókat a saját tükörképeik is fényesítik, kísérleti. A `0`, az `1` és a `2` ugyanezt a hármat jelenti |

A `BrailabFurcsa` és a `BrailabSound` a BraiLab PC hang beállítása; a szoftveres rekonstrukciós hang nem veszi
figyelembe őket.

A modul két fájlt olvas be, és a második sora felülírja az első ugyanilyen sorát:

- **A gép minden munkamenetére, a bejelentkezési képernyőre is:** `/etc/speech-dispatcher/modules/brailab.conf`.
  Ezt a `sudo ./install.sh` írja (a helyét `settings:` felirattal ki is írja), és minden beállítást elmagyaráz.
  Az olyan bejelentkezési képernyő, mint a LightDM, külön felhasználóként futtatja a speech-dispatchert, és
  ennek a felhasználónak nincs saját fájlja, ezért a bejelentkezési képernyő hangját itt lehet beállítani.
  A szerkesztéséhez rendszergazdai jog kell. A telepítő minden futásakor újraírja, de az ebben a fájlban
  megadott hangbeállításokat (`BrailabIntonation`, `BrailabFurcsa`, `BrailabSound`) megtartja.
- **Egy felhasználónak:** `~/.config/brailab/sd_brailab.conf` (ahol az `XDG_CONFIG_HOME` be van állítva:
  `$XDG_CONFIG_HOME/brailab/sd_brailab.conf`). Ezt a fájlt Ön hozza létre; nem kell hozzá rendszergazdai jog,
  és az újratelepítést is túléli.

Ha a telepítőt futtató fióknak saját speech-dispatcher-beállítása van
(`~/.config/speech-dispatcher/speechd.conf`), a telepítő a fájlját amellé írja:
`~/.config/speech-dispatcher/modules/brailab.conf`. Ez a fájl csak azt az egy fiókot szolgálja ki, a
bejelentkezési képernyőt nem.

Bármelyik fájl szerkesztése után: `killall speech-dispatcher` (az Orca magától újracsatlakozik).

### Fordítás forrásból

```sh
./build_linux.sh                         # build/linux/sd_brailab
tools/package_linux.sh 4.0.0             # build/brailab-4.0.0-linux-<arch>.tar.gz
```

Bármilyen C és C++ fordító megfelel, előre semmit sem kell telepíteni. A forrásból fordított változat a
BraiLab PC hangot tartalmazza; a kiegészítő nem ebből a tárolóból készül, a modul nélküle is teljes.

A TALKHUN Arató András és Vaspöri Teréz munkája, az ő engedélyükkel szerepel itt; lásd: `licenses/NOTICE.md`.
