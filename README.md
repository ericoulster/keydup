# Key'd Up

Key'd Up helps you find the musical key of every song in your library and
organize them for a DJ set. It scans your music, assigns a BPM and a
dominant key to each song, and lets you sort and filter by key, BPM, or your
own Genre and Set tags.

It is free, has no ads, and does everything on your own device, so it works
without an internet connection. If your device has a modern graphics card,
Key'd Up uses it to scan songs faster.

![Key'd Up main window](docs/images/main-window.png)

**[Download the latest release](https://github.com/ericoulster/keydup/releases/latest)** for Linux, macOS, or Windows.

## Install

Every release is a ready-to-run download for your device, with the models
included. There is nothing to install and nothing to configure, and the
software works offline. Download the version for your system from the
[latest release](https://github.com/ericoulster/keydup/releases/latest) and
follow the steps.

### Linux (x86_64)

1. Download `keydup-linux-x86_64.tar.gz`.
2. Extract it: `tar xzf keydup-linux-x86_64.tar.gz`.
3. Run `./keydup/keydup`.

### macOS (Apple Silicon, macOS 15+)

1. Download `keydup-macos-arm64.zip` and double-click it to unzip.
2. The build is not signed, so macOS blocks the first launch. Right-click
   `key'd up.app`, choose Open, and confirm.
3. To clear the quarantine flag from a terminal instead, run
   `xattr -dr com.apple.quarantine "key'd up.app"`.

### Windows (x86_64)

1. Download `keydup-windows-x86_64.zip` and extract it.
2. Run `keydup.exe`.
3. SmartScreen may warn about an unsigned app. Click More info, then Run
   anyway.

## Why organize a library by key

If you have not used key-tracking software for DJing before, it helps to
understand why organizing a library by key leads to quicker planning and
better-sounding sets. If you already know this, skip ahead to
[Getting started](#getting-started).

DJing means playing songs on top of one another and transitioning from one
to the next. Songs have to be at roughly the same tempo for their drums and
other elements to line up - that is beatmatching - but tempo is not the only
thing to match. The melodies and harmonies bleeding across a transition
should sound complementary, and a song's musical key is a good way to
estimate whether two songs will sit well together.

A key tells you which notes anchor a song. Songs in the same key draw on the
same set of notes, so they tend to layer cleanly. Most modern DJ software
can change tempo without changing pitch (often called keylock), which means
you can beatmatch and still trust the key of what you are playing.

Electronic dance music makes this easy. The overwhelming majority of it is
written in one or two keys, follows the twelve-tone equal-temperament
system, and sits in a major or minor key. Certain keys sound better layered
over certain others. DJs differ on the exact rules, and you are encouraged
to work out your own, but Key'd Up ships a sensible default for the
"harmonic matches" near any given key, and lets you configure it.

Dance music also tends to hold one tempo throughout, so a single BPM
describes a whole song. Key'd Up indexes your library by BPM as well, so you
can find songs that match both by key and by tempo.

## Getting started

Key'd Up runs on Windows, macOS, and Linux. Launch it and it opens to the
main window, with an empty library the first time.

To fill it, drag songs straight from your file explorer onto the window, or
use the **Add Folder** button at the top. Each song runs through a neural
network that reads its key and an algorithm that finds its BPM. This can
take a while, depending on whether your device has a GPU. A counter at the
bottom of the screen tracks progress, and if you close Key'd Up mid-scan, it
remembers the songs it already finished.

![Add Folder button](docs/images/add-folder.png)

## Filters

Once your songs are in the library, you can narrow down to what you want with
several filters. They all work on top of one another, so you can combine them
to target a selection precisely.

![Search box](docs/images/search.png)

- **Search box.** Near the top of the screen, this matches title, artist, or
  filename as you type.
- **Key wheel.** Click one or more keys to show the songs in them. The
  selected keys are highlighted. Check *Include harmonic matches* to also
  bring in the keys you have defined as good transitions from your selection.
- **BPM range.** The slider below the wheel narrows the selection to a tempo
  window.
- **Clear filters.** Resets everything above to its default.

The gear icon next to *Include harmonic matches* sets the rules for what
counts as a match, so you can set your own idea of a clean transition. If you
are new to the software, it is best to leave it on *Standard*.

### Tags: Genres and Sets

Tags are searchable groups of songs, and they come in two kinds, Genres and
Sets. Songs you add during the current session carry a *New this session*
tag automatically. That tag clears once you close the program.

Create a tag from the **+ Genre** or **+ Set** button at the bottom of the
Tags panel, or by right-clicking a song and choosing New Genre or New Set
under Tags. There are two ways to put songs in a tag: select the tag before
you drag files in, or right-click a song (or a group of songs) and pick the
Genre or Set under Tags.

A song can belong to any number of tags at once, and adding it to one never
removes it from another. That lets you keep broad Genre tags (Drum and Bass)
alongside narrower ones (Neurofunk) or mood tags (High Energy & Dark) on the
same songs.

Genres and Sets behave almost identically, with two differences. When you
select a single Set, its songs are numbered; a Genre's are not. And a Set
can be exported straight to a folder, while a Genre cannot. That mirrors how
you use them: a Genre is a large library around one sound, and a Set is a
space for songs you are auditioning for a specific DJ set.

Once a Set is in the order you want, drop the songs that did not make the cut
and export the rest. Right-click the Set and choose *Export set to folder*,
pick a destination, and Key'd Up copies the songs there in set order, named
`01 Track.mp3`, `02 ...`, so the order survives on a USB stick or CDJ. Your
original files are never touched.

To delete a tag, right-click it and choose *Delete tag*. That removes the tag
from every song carrying it, but it does not delete any songs from your
library.

## The song table

The filters narrow things down; the table is where you work with the result.

![Song context menu](docs/images/context-menu.png)

Double-click a song to audition it. Key'd Up shows its waveform and plays it
through your system's default audio device, which is a quick way to
re-familiarize yourself with a song. Click or drag the waveform to seek.

Right-click a song for more actions: play it, tag it, re-analyze it, scan it
for key changes (by default Key'd Up shows a single key per song), remove it
from your library, or reveal it in your file manager. Revealing a song lets
you drag it straight into your DJ software to try it in a mix.

You can work with several songs at once. Ctrl-click adds or removes a single
song from the selection. Click one song, then Shift-click another, to select
every song between them.

Drag the column headers to reorder them. When a single Set is selected, drag
a song up or down to change its place in the set order. Removing a song from
a Set renumbers the rest so the order stays gapless.

## Menu bar

Four controls sit at the top of the screen: **View** and **Help** on the
first row, then **Add Folder** and **Rescan** below.

- **View** changes the notation the wheel uses, or loads your own from a
  file. This renames the intervals; it does not change them. View also opens
  the debug log, which is where to look if you hit an error worth reporting.
- **Help** opens the About screen, with details about Key'd Up and a link to
  donate if you want to support it. The app is otherwise unmonetized.
- **Add Folder** adds a folder of music, as described above.
- **Rescan** checks your folders for songs that were added, changed, or
  removed since the last scan, and queues any new or changed ones for
  analysis.

## For developers

Run from source with Python 3.12+ and [uv](https://docs.astral.sh/uv/):

```
git clone https://github.com/ericoulster/keydup
cd keydup
uv sync          # fetches keypipe from GitHub automatically
uv run keydup
```

The detection engine, [keypipe](https://github.com/ericoulster/keypipe), is
not on PyPI, so `uv sync` pulls it straight from its repo and pins the commit
in `uv.lock`. Run `uv lock --upgrade-package keypipe` to move to a newer one.
To work on keypipe alongside keydup, clone it next door and switch the source
in `pyproject.toml` to the editable path line (it is there, commented):

```
git clone https://github.com/ericoulster/keypipe ../keypipe
# in [tool.uv.sources], swap to:  keypipe = { path = "../keypipe", editable = true }
uv sync
```

Key detection uses your GPU (CUDA) automatically when there is one, and
falls back to CPU otherwise. To run the tests and build a bundle:

```
QT_QPA_PLATFORM=offscreen uv run pytest tests -q   # full suite, headless
uv run pyinstaller packaging/keydup.spec --noconfirm
./dist/keydup/keydup --self-test
```

CI (`.github/workflows/build.yml`) builds the three platform bundles on a tag
push (`v*`) and attaches them to the release. The detection engine is
[keypipe](https://github.com/ericoulster/keypipe): a KeyNet CNN over a CQT
spectrogram for key, and TempoCNN plus onset-assisted correction for BPM.
Results and confidences are stored per song, and re-analysis is queued when a
file changes on disk.

Your library lives in `~/.local/share/keydup/library.db` on Linux,
`~/Library/Application Support/keydup/` on macOS, and `%LOCALAPPDATA%\keydup\`
on Windows. Delete it to start over. Your audio files are never modified.

## Built with

Key'd Up is built on a number of open-source projects:

- **[keypipe](https://github.com/ericoulster/keypipe)** - the detection
  engine built for this project (KeyNet for key, TempoCNN plus onset correction for BPM).
- **[PySide6 / Qt](https://www.qt.io/qt-for-python)** - the desktop interface.
- **[PyTorch](https://pytorch.org/)** - runs the KeyNet model.
- **[ONNX Runtime](https://onnxruntime.ai/)** - runs TempoCNN on Windows and
  macOS.
- **[Essentia](https://essentia.upf.edu/)** (MTG-UPF) - runs TempoCNN on
  Linux.
- **[librosa](https://librosa.org/)** - audio decoding and the CQT
  spectrogram.
- **[mutagen](https://mutagen.readthedocs.io/)** - reads song tags and
  duration.
- **[superqt](https://pyapp-kit.github.io/superqt/)** and
  **[platformdirs](https://platformdirs.readthedocs.io/)** - the range slider
  and per-OS data paths.

The TempoCNN weights (deepsquare-k16, Schreiber & Mueller) come from the
[Essentia models](https://essentia.upf.edu/models.html) collection and are
licensed CC BY-NC-SA 4.0. Key'd Up is free and non-commercial to match.
Commercial use of those weights would need a separate license from MTG-UPF.

Made by [Eric Oulster](https://github.com/ericoulster). If Key'd Up is useful
to you, you can [support development](https://buy.stripe.com/eVq28l6xK6AddFi3fM8EM00).
