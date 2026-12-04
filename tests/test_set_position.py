"""Typing a position into a set's # column moves the track there."""

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QLineEdit

from keydup.db import Database
from keydup.domain import TrackStub
from keydup.library import LibraryService, move_to_position
from keydup.ui.main_window import MainWindow
from keydup.ui.track_table import COL_POS, COL_TITLE, parse_set_position

A, B, C, D, E = 1, 2, 3, 4, 5


# -- the ordering rule ---------------------------------------------------------

@pytest.mark.parametrize("track, position, expected", [
    (E, 2, [A, E, B, C, D]),   # earlier: #2.. shift back one, #1 keeps its number
    (E, 1, [E, A, B, C, D]),
    (B, 4, [A, C, D, B, E]),   # later: C, D close the gap, E keeps #5
    (B, 5, [A, C, D, E, B]),
    (C, 3, [A, B, C, D, E]),   # same spot: unchanged
    (B, 99, [A, C, D, E, B]),  # past the end -> last
    (D, 0, [D, A, B, C, E]),   # below 1 -> first
])
def test_move_to_position(track, position, expected):
    assert move_to_position([A, B, C, D, E], track, position) == expected


def test_move_to_position_rejects_a_track_outside_the_set():
    with pytest.raises(ValueError):
        move_to_position([A, B], C, 1)


# -- what the # editor accepts -------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("3", 3), ("12", 12), (" 7 ", 7), ("07", 7),   # spaces, export-style zero padding
    ("0", 1), ("000", 1),                         # 0 means the first spot
    ("999999", 999999),                           # big numbers clamp later, not here
])
def test_parse_set_position_accepts_whole_numbers(text, expected):
    assert parse_set_position(text) == expected


@pytest.mark.parametrize("text", [
    "", "   ", "abc", "3a", "-2", "+3", "2.5", "1e3", "3,4", "1 2",
    "１２",        # full-width digits
    "1234567",     # more than six digits
])
def test_parse_set_position_rejects_everything_else(text):
    assert parse_set_position(text) is None


# -- library + window ------------------------------------------------------------

def _stub(i):
    return TrackStub(path=f"/music/{i}.mp3", filename=f"{i}.mp3", artist="A",
                     title=f"Track {i}", album=None, duration_s=180.0,
                     file_size=1000 + i, file_mtime=1.0)


@pytest.fixture
def set_library(tmp_path):
    db = Database(tmp_path / "t.db")
    folder = db.add_folder("/music")
    ids = [db.upsert_scanned(folder.id, _stub(i))[0].id for i in range(5)]
    tag = db.create_tag("gig", "set")
    for tid in ids:
        db.assign_tag(tid, tag.id)
    yield db, tag, ids
    db.close()


def test_library_move_to_position_renumbers_and_reports(qtbot, set_library):
    db, tag, ids = set_library
    library = LibraryService(db, auto_analyze=False)
    with qtbot.waitSignal(library.tracks_upserted) as sig:
        assert library.move_to_position(tag.id, ids[4], 2) == 2
    assert db.set_track_ids_ordered(tag.id) == [ids[0], ids[4], ids[1], ids[2], ids[3]]
    assert sorted(t.tag_positions[tag.id] for t in sig.args[0]) == [1, 2, 3, 4, 5]
    assert library.move_to_position(tag.id, ids[1], 50) == 5
    assert library.move_to_position(tag.id, 9999, 1) is None


def _open_set_window(qtbot, db, tag):
    window = MainWindow(LibraryService(db, auto_analyze=False))
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    window.proxy.set_tag_ids(frozenset({tag.id}))
    window._on_active_set(tag.id)
    return window


def _row_of(window, track_id):
    for row in range(window.proxy.rowCount()):
        if window._track_for_proxy_row(window.proxy.index(row, 0)).id == track_id:
            return row
    raise AssertionError(f"track {track_id} not shown")


def _click_cell(qtbot, window, row, col):
    rect = window.table.visualRect(window.proxy.index(row, col))
    qtbot.mouseClick(window.table.viewport(), Qt.LeftButton, pos=rect.center())


def _editor(window):
    editors = [e for e in window.table.viewport().findChildren(QLineEdit) if e.isVisible()]
    assert len(editors) == 1, "expected the # editor to be open"
    return editors[0]


def _type_position(qtbot, window, track_id, text):
    _click_cell(qtbot, window, _row_of(window, track_id), COL_POS)
    editor = _editor(window)
    editor.selectAll()
    qtbot.keyClicks(editor, text)
    qtbot.keyClick(editor, Qt.Key_Return)


def test_click_hash_and_type_moves_track(qtbot, set_library):
    db, tag, ids = set_library
    window = _open_set_window(qtbot, db, tag)

    _type_position(qtbot, window, ids[4], "2")
    expected = [ids[0], ids[4], ids[1], ids[2], ids[3]]
    qtbot.waitUntil(lambda: db.set_track_ids_ordered(tag.id) == expected)
    # the table shows the new numbers, in order
    qtbot.waitUntil(lambda: [
        window.proxy.index(r, COL_POS).data() for r in range(5)] == ["1", "2", "3", "4", "5"])
    assert _row_of(window, ids[4]) == 1

    _type_position(qtbot, window, ids[1], "0")       # 0 -> first
    qtbot.waitUntil(lambda: db.set_track_ids_ordered(tag.id)[0] == ids[1])

    _type_position(qtbot, window, ids[0], "40")      # past the end -> last
    qtbot.waitUntil(lambda: db.set_track_ids_ordered(tag.id)[-1] == ids[0])
    assert "moved to the end (#5)" in window.statusBar().currentMessage()


def test_hash_editor_only_takes_digits(qtbot, set_library):
    db, tag, ids = set_library
    window = _open_set_window(qtbot, db, tag)
    before = db.set_track_ids_ordered(tag.id)

    _click_cell(qtbot, window, _row_of(window, ids[2]), COL_POS)
    editor = _editor(window)
    editor.clear()
    qtbot.keyClicks(editor, "a-4.x+2")
    assert editor.text() == "42"                     # letters, signs, '.' never get in

    editor.clear()                                   # empty: Enter does nothing
    qtbot.keyClick(editor, Qt.Key_Return)
    qtbot.keyClick(editor, Qt.Key_Escape)
    qtbot.wait(50)
    assert db.set_track_ids_ordered(tag.id) == before


def test_hash_is_not_editable_outside_a_set(qtbot, set_library):
    db, tag, ids = set_library
    window = MainWindow(LibraryService(db, auto_analyze=False))
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    _click_cell(qtbot, window, 0, COL_POS)
    assert window.table.state() != QAbstractItemView.EditingState
    # inside a set, other columns don't open an editor on click either
    window.proxy.set_tag_ids(frozenset({tag.id}))
    window._on_active_set(tag.id)
    _click_cell(qtbot, window, 0, COL_TITLE)
    assert window.table.state() != QAbstractItemView.EditingState
