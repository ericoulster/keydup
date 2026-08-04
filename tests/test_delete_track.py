"""Removing a track from the library (not from disk).

Covers the DB cascade (tag links, waveform, key segments go with it), the
in-memory session-new set, the model row removal, and that the file on
disk is left untouched."""

import numpy as np
import soundfile as sf

from keydup.db import Database
from keydup.domain import Track
from keydup.library import LibraryService
from keydup.ui.main_window import MainWindow
from keydup.ui.track_table import TrackTableModel


def _wavs(dir_path, names):
    sr = 22050
    for n in names:
        sf.write(dir_path / n,
                 (0.2 * np.sin(2 * np.pi * 330 * np.linspace(0, 1.5, int(sr * 1.5)))).astype("float32"),
                 sr)


def test_delete_cascades_and_keeps_file(qtbot, tmp_path):
    _wavs(tmp_path, ("a.wav", "b.wav"))
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    with qtbot.waitSignal(library.scan_finished, timeout=15000):
        library.add_folder(str(tmp_path))

    tracks = {t.filename: t for t in db.all_tracks()}
    victim = tracks["a.wav"]
    tag = library.create_tag("techno", "genre")
    db.assign_tag(victim.id, tag.id)
    db.save_waveform(victim.id, np.zeros(4, dtype=np.float32).tobytes())

    with qtbot.waitSignal(library.tracks_deleted, timeout=2000) as sig:
        library.delete_tracks([victim.id])
    assert sig.args[0] == [victim.id]

    remaining = {t.filename for t in db.all_tracks()}
    assert remaining == {"b.wav"}                       # row gone
    assert db.load_waveform(victim.id) is None          # waveform cascaded
    assert not db.conn.execute(                          # tag link cascaded
        "SELECT 1 FROM track_tags WHERE track_id=?", (victim.id,)
    ).fetchone()
    assert (tmp_path / "a.wav").exists()                # file untouched on disk
    db.close()


def test_delete_clears_session_new_mark(qtbot, tmp_path):
    _wavs(tmp_path, ("a.wav",))
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    with qtbot.waitSignal(library.scan_finished, timeout=15000):
        library.add_folder(str(tmp_path))
    tid = db.all_tracks()[0].id
    assert tid in library.session_new_ids

    library.delete_tracks([tid])
    assert tid not in library.session_new_ids
    db.close()


def test_delete_emits_resequenced_set_members(qtbot, tmp_path):
    """The library re-emits a set's survivors (with fresh positions) so the
    on-screen track numbers update without a manual reorder."""
    _wavs(tmp_path, ("a.wav", "b.wav", "c.wav"))
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    with qtbot.waitSignal(library.scan_finished, timeout=15000):
        library.add_folder(str(tmp_path))
    tag = library.create_tag("gig", "set")
    ordered = sorted(db.all_tracks(), key=lambda t: t.filename)  # a,b,c
    for t in ordered:
        library.set_track_tag(t.id, tag.id, True)

    upserts = []
    library.tracks_upserted.connect(lambda ts: upserts.extend(ts))
    library.delete_tracks([ordered[0].id])  # remove position 1 (a.wav)

    refreshed = {t.id: t for t in upserts}
    assert ordered[1].id in refreshed and ordered[2].id in refreshed
    assert refreshed[ordered[1].id].tag_positions[tag.id] == 1  # b -> 1
    assert refreshed[ordered[2].id].tag_positions[tag.id] == 2  # c -> 2
    db.close()


def test_model_remove_tracks_reindexes():
    model = TrackTableModel()
    model.set_tracks([
        Track(id=i, folder_id=1, path=f"/m/{i}.mp3", filename=f"{i}.mp3", status="done")
        for i in (10, 20, 30)
    ])
    model.remove_tracks([20])
    assert [t.id for t in model.tracks] == [10, 30]
    # the id->row index must be rebuilt so track_at still lines up
    assert model.track_at(1).id == 30
    assert model.rowCount() == 2


def test_delete_via_window_updates_view(qtbot, tmp_path):
    _wavs(tmp_path, ("a.wav", "b.wav"))
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    window = MainWindow(library)
    qtbot.addWidget(window)
    with qtbot.waitSignal(library.scan_finished, timeout=15000):
        library.add_folder(str(tmp_path))
    window.model.set_tracks(library.all_tracks())
    assert window.model.rowCount() == 2

    victim = next(t for t in library.all_tracks() if t.filename == "a.wav")
    library.delete_tracks([victim.id])
    assert window.model.rowCount() == 1
    assert {t.filename for t in window.model.tracks} == {"b.wav"}
    db.close()
