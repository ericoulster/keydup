"""Track table: QAbstractTableModel over the in-memory track list, with
a QSortFilterProxyModel composing text / key / BPM / tag filters."""

from __future__ import annotations

import re

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QRegularExpression,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QRegularExpressionValidator
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLineEdit,
    QStyledItemDelegate,
    QTableView,
)

from keydup.domain import KEY_CONF_THRESHOLD, Track
from keydup.notation import get_formatter, saved_notation

LOW_CONF_COLOR = QColor("#e0a030")  # amber: low-confidence / likely modulating

STATUS_GLYPHS = {
    "pending": "…",     # …
    "analyzing": "◔",   # ◔
    "done": "",
    "error": "⚠",       # ⚠
    "missing": "✗",     # ✗
}

COLUMNS = ("", "#", "Artist", "Title", "Key", "BPM", "Length", "Tags", "Filename")
(
    COL_STATUS,
    COL_POS,
    COL_ARTIST,
    COL_TITLE,
    COL_KEY,
    COL_BPM,
    COL_LENGTH,
    COL_TAGS,
    COL_FILENAME,
) = range(9)


# What the set-position editor accepts: plain ASCII digits (leading zeros
# allowed, so "07" from an exported "07 filename" works), optionally padded
# with spaces. No signs, decimals or letters. The editor's validator and
# parse_set_position share this pattern.
SET_POSITION_PATTERN = r"\s*[0-9]{1,6}\s*"


def parse_set_position(text: str) -> int | None:
    """Typed set position -> int >= 1, or None if it is not a number.
    0 means the first spot; numbers past the set's end are clamped later."""
    match = re.fullmatch(SET_POSITION_PATTERN, text)
    if match is None:
        return None
    return max(1, int(text.strip()))


def _fmt_duration(seconds: float | None) -> str:
    if not seconds:
        return ""
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


class TrackTableModel(QAbstractTableModel):
    # (track id, requested 1-based position) typed into the # column of a set
    position_entered = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tracks: list[Track] = []
        self._row_by_id: dict[int, int] = {}
        # when viewing a single 'set' tag, the # column shows the track's
        # position within that set
        self.active_set_id: int | None = None
        self.key_formatter = get_formatter(saved_notation())
        # shared reference to LibraryService.session_new_ids (tracks added
        # this run); shown as a "New" label and filterable
        self.session_new_ids: set[int] = set()

    def set_key_formatter(self, formatter) -> None:
        self.key_formatter = formatter
        if self.tracks:
            self.dataChanged.emit(
                self.index(0, COL_KEY), self.index(len(self.tracks) - 1, COL_KEY)
            )

    def set_active_set(self, tag_id: int | None) -> None:
        if tag_id != self.active_set_id:
            self.active_set_id = tag_id
            if self.tracks:
                self.dataChanged.emit(
                    self.index(0, COL_POS),
                    self.index(len(self.tracks) - 1, COL_POS),
                )

    # -- Qt model API ------------------------------------------------------

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.tracks)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return COLUMNS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        track = self.tracks[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:
            return self._display(track, col)
        if role == Qt.UserRole:
            return self._sort_value(track, col)
        if role == Qt.ToolTipRole:
            if col == COL_STATUS and track.status == "error":
                # legacy rows analyzed before decode errors carried a message
                return track.error or "analysis failed (no details recorded)"
            if col == COL_KEY and track.key_camelot and track.key_confidence is not None:
                return self._key_tooltip(track)
            return track.path
        if role == Qt.ForegroundRole and col == COL_KEY and self._key_is_low_conf(track):
            return LOW_CONF_COLOR
        if role == Qt.TextAlignmentRole and col in (COL_POS, COL_KEY, COL_BPM, COL_LENGTH):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        return None

    @staticmethod
    def _key_is_low_conf(track: Track) -> bool:
        return (
            track.key_camelot is not None
            and track.key_confidence is not None
            and track.key_confidence < KEY_CONF_THRESHOLD
        )

    def _key_tooltip(self, track: Track) -> str:
        bits = [f"{track.key_confidence:.0%} confidence"]
        if track.key_secondary:
            bits.append(f"also detected {self.key_formatter(track.key_secondary)}")
        if self._key_is_low_conf(track):
            bits.append("low confidence - may modulate")
        return " · ".join(bits)

    def _display(self, track: Track, col: int):
        if col == COL_STATUS:
            return STATUS_GLYPHS.get(track.status, "")
        if col == COL_POS:
            if self.active_set_id is None:
                return ""
            position = track.tag_positions.get(self.active_set_id)
            return str(position) if position else ""
        if col == COL_ARTIST:
            return track.artist or ""
        if col == COL_TITLE:
            return track.title or ""
        if col == COL_KEY:
            if not track.key_camelot:
                return ""
            text = self.key_formatter(track.key_camelot)
            if track.key_secondary:
                text += f" (+{self.key_formatter(track.key_secondary)})"
            return text
        if col == COL_BPM:
            return str(track.bpm) if track.bpm else ""
        if col == COL_LENGTH:
            return _fmt_duration(track.duration_s)
        if col == COL_TAGS:
            names = track.tag_names
            if track.id in self.session_new_ids:
                names = ("New",) + names
            return ", ".join(names)
        if col == COL_FILENAME:
            return track.filename
        return ""

    def _sort_value(self, track: Track, col: int):
        if col == COL_POS:
            if self.active_set_id is None:
                return 0
            return track.tag_positions.get(self.active_set_id) or 10**9
        if col == COL_KEY and track.key_camelot:
            # sort 1A,1B,2A... numerically around the wheel
            return int(track.key_camelot[:-1]) * 2 + (track.key_camelot[-1] == "B")
        if col == COL_BPM:
            return track.bpm or 0
        if col == COL_LENGTH:
            return track.duration_s or 0.0
        if col == COL_STATUS:
            return track.status
        return self._display(track, col).lower()

    # -- mutation ----------------------------------------------------------

    def set_tracks(self, tracks: list[Track]) -> None:
        self.beginResetModel()
        self.tracks = list(tracks)
        self._row_by_id = {t.id: i for i, t in enumerate(self.tracks)}
        self.endResetModel()

    def upsert_tracks(self, tracks: list[Track]) -> None:
        new = [t for t in tracks if t.id not in self._row_by_id]
        for track in tracks:
            row = self._row_by_id.get(track.id)
            if row is not None:
                self.tracks[row] = track
                self.dataChanged.emit(
                    self.index(row, 0), self.index(row, len(COLUMNS) - 1)
                )
        if new:
            start = len(self.tracks)
            self.beginInsertRows(QModelIndex(), start, start + len(new) - 1)
            for track in new:
                self._row_by_id[track.id] = len(self.tracks)
                self.tracks.append(track)
            self.endInsertRows()

    def remove_tracks(self, ids) -> None:
        id_set = set(ids)
        # delete highest row first so lower indices stay valid mid-loop
        rows = sorted(
            (i for i, t in enumerate(self.tracks) if t.id in id_set), reverse=True
        )
        for row in rows:
            self.beginRemoveRows(QModelIndex(), row, row)
            del self.tracks[row]
            self.endRemoveRows()
        if rows:
            self._row_by_id = {t.id: i for i, t in enumerate(self.tracks)}

    def track_at(self, row: int) -> Track:
        return self.tracks[row]

    def _in_active_set(self, track: Track) -> bool:
        return (
            self.active_set_id is not None
            and bool(track.tag_positions.get(self.active_set_id))
        )

    def flags(self, index):
        base = super().flags(index)
        if self.active_set_id is None:
            return base
        base |= Qt.ItemIsDragEnabled
        if (
            index.isValid()
            and index.column() == COL_POS
            and self._in_active_set(self.tracks[index.row()])
        ):
            base |= Qt.ItemIsEditable
        return base

    def setData(self, index, value, role=Qt.EditRole) -> bool:
        """A position typed into a set's # column. The model doesn't reorder
        anything itself: it reports the request, and the set's new order
        comes back through upsert_tracks."""
        if role != Qt.EditRole or not index.isValid() or index.column() != COL_POS:
            return False
        track = self.tracks[index.row()]
        if not self._in_active_set(track):
            return False
        position = parse_set_position(str(value))
        if position is None:
            return False
        self.position_entered.emit(track.id, position)
        return True


class PositionDelegate(QStyledItemDelegate):
    """Editor for a set's # column: a small line edit that only takes digits."""

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setValidator(
            QRegularExpressionValidator(QRegularExpression(SET_POSITION_PATTERN), editor)
        )
        editor.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        editor.setToolTip(
            "Type a position in the set. 0 means first; "
            "a number past the end moves the track to the end."
        )
        return editor

    def setEditorData(self, editor, index) -> None:
        editor.setText(index.data(Qt.DisplayRole) or "")
        editor.selectAll()

    def setModelData(self, editor, model, index) -> None:
        # empty or partial input (e.g. the editor was cleared) changes nothing
        if editor.hasAcceptableInput():
            model.setData(index, editor.text(), Qt.EditRole)


class TrackTableView(QTableView):
    """Table view that supports dragging rows to reorder the active set.
    Emits the dragged proxy rows and the proxy row dropped onto (-1 for
    'after the last row'); the window maps them back to set order."""

    rows_dropped = Signal(list, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._reorder_enabled = False
        # in a set, a single click on the # cell opens its position editor;
        # elsewhere editing only starts from F2, so double-click still plays
        self.setEditTriggers(QAbstractItemView.EditKeyPressed)
        self.setItemDelegateForColumn(COL_POS, PositionDelegate(self))
        self.clicked.connect(self._edit_position_on_click)

    def _edit_position_on_click(self, index) -> None:
        if (
            self._reorder_enabled
            and index.column() == COL_POS
            and index.flags() & Qt.ItemIsEditable
        ):
            self.edit(index)

    def set_reorder_enabled(self, enabled: bool) -> None:
        self._reorder_enabled = enabled
        self.setDragEnabled(enabled)
        self.setAcceptDrops(enabled)
        self.setDropIndicatorShown(enabled)
        self.setDragDropMode(
            QAbstractItemView.InternalMove if enabled else QAbstractItemView.NoDragDrop
        )
        self.setDragDropOverwriteMode(False)

    def dragEnterEvent(self, event) -> None:
        # external file/folder drops (import) are the window's job; ignore
        # them so they propagate up, even when reorder mode owns the table
        if event.mimeData().hasUrls():
            event.ignore()
            return
        if self._reorder_enabled:
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.ignore()
            return
        if self._reorder_enabled:
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.ignore()
            return
        if not self._reorder_enabled:
            return
        rows = sorted({i.row() for i in self.selectionModel().selectedRows()})
        target = self.indexAt(event.position().toPoint()).row()
        if rows:
            self.rows_dropped.emit(rows, target)
        event.acceptProposedAction()


class TrackFilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSortRole(Qt.UserRole)
        self.setDynamicSortFilter(True)
        self._text = ""
        self._keys: frozenset[str] = frozenset()
        self._bpm_range: tuple[int, int] | None = None
        self._tag_ids: frozenset[int] = frozenset()
        self._session_new_only = False

    # Qt 6.10 replaces invalidateFilter() with begin/endFilterChange()
    def _begin(self) -> None:
        if hasattr(self, "beginFilterChange"):
            self.beginFilterChange()

    def _end(self) -> None:
        if hasattr(self, "endFilterChange"):
            self.endFilterChange()
        else:
            self.invalidateFilter()

    def set_text(self, text: str) -> None:
        self._begin()
        self._text = text.strip().lower()
        self._end()

    def set_keys(self, keys: frozenset[str]) -> None:
        self._begin()
        self._keys = keys
        self._end()

    def set_bpm_range(self, lo: int | None, hi: int | None) -> None:
        self._begin()
        self._bpm_range = (lo, hi) if lo is not None else None
        self._end()

    def set_tag_ids(self, tag_ids: frozenset[int]) -> None:
        self._begin()
        self._tag_ids = tag_ids
        self._end()

    def set_session_new_only(self, enabled: bool) -> None:
        self._begin()
        self._session_new_only = enabled
        self._end()

    def filterAcceptsRow(self, source_row: int, source_parent) -> bool:
        track: Track = self.sourceModel().tracks[source_row]
        if self._text:
            haystack = " ".join(
                filter(None, (track.artist, track.title, track.filename))
            ).lower()
            if self._text not in haystack:
                return False
        if self._keys and (track.key_camelot or "") not in self._keys:
            return False
        if self._bpm_range is not None:
            lo, hi = self._bpm_range
            if track.bpm is None or not (lo <= track.bpm <= hi):
                return False
        if self._tag_ids and not (self._tag_ids & track.tag_ids):
            return False
        if self._session_new_only and track.id not in self.sourceModel().session_new_ids:
            return False
        return True
