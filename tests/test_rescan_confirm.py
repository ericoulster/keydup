"""The Rescan toolbar button confirms before re-walking the library."""

import numpy as np
import soundfile as sf
from PySide6.QtWidgets import QMessageBox

from keydup.db import Database
from keydup.library import LibraryService
from keydup.ui.main_window import MainWindow


def _wavs(dir_path, names):
    sr = 22050
    for n in names:
        sf.write(dir_path / n,
                 (0.2 * np.sin(2 * np.pi * 330 * np.linspace(0, 1.5, int(sr * 1.5)))).astype("float32"),
                 sr)


def _window_with_tracks(qtbot, tmp_path):
    _wavs(tmp_path, ("a.wav", "b.wav", "c.wav"))
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    window = MainWindow(library)
    qtbot.addWidget(window)
    with qtbot.waitSignal(library.scan_finished, timeout=15000):
        library.add_folder(str(tmp_path))
    return window, db


def test_rescan_runs_only_when_confirmed(qtbot, tmp_path, monkeypatch):
    window, db = _window_with_tracks(qtbot, tmp_path)
    assert window.model.rowCount() == 3

    calls = []
    monkeypatch.setattr(window.library, "rescan_all", lambda: calls.append(1))

    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.Cancel)
    window._rescan()
    assert calls == []                      # cancelled -> no rescan

    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.Yes)
    window._rescan()
    assert calls == [1]                     # confirmed -> rescans once
    db.close()


def test_rescan_no_folders_shows_message_and_skips(qtbot, tmp_path, monkeypatch):
    db = Database(tmp_path / "lib.db")
    library = LibraryService(db, auto_analyze=False)
    window = MainWindow(library)
    qtbot.addWidget(window)

    calls = []
    monkeypatch.setattr(window.library, "rescan_all", lambda: calls.append(1))
    # would confirm if asked - but with no folders there is nothing to confirm
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.Yes)
    window._rescan()
    assert calls == []
    db.close()
