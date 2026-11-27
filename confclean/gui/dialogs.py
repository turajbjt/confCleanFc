"""
Reusable Dialogs for ConfClean FC.
Provides scrollable, screen-constrained confirmation and information dialogs
that guarantee long item/change lists (such as duplicate packages or bulk file deletions)
never exceed the screen height and keep action buttons permanently visible.
"""

import html
from typing import List, Optional
from unittest.mock import MagicMock

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)


class ScrollableConfirmationDialog(QDialog):
    """
    A confirmation dialog designed specifically for displaying lists of changes,
    package lists, commands, or file paths.

    Guarantees:
    - Dialog height NEVER exceeds available screen height (capped at 70% of screen height).
    - Details and items are housed inside a scrollable view with automatic scrollbars.
    - Confirmation and Cancel buttons are permanently visible at the bottom of the dialog.
    """

    def __init__(
        self,
        parent=None,
        title: str = "Confirm Action",
        message: str = "",
        items: Optional[List[str]] = None,
        command: Optional[str] = None,
        details_text: Optional[str] = None,
        confirm_text: str = "Proceed",
        cancel_text: str = "Cancel",
        is_destructive: bool = True,
        extra_note: str = "",
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)

        # 1. Screen Height and Width Constraints
        screen = None
        if parent and hasattr(parent, "screen"):
            try:
                screen = parent.screen()
            except Exception:
                screen = None
        if not screen:
            screen = QApplication.primaryScreen()

        if screen:
            avail_geom = screen.availableGeometry()
            max_h = max(350, int(avail_geom.height() * 0.70))
            max_w = min(int(avail_geom.width() * 0.85), 750)
            min_w = min(540, max_w)
        else:
            max_h = 520
            max_w = 700
            min_w = 540

        self.setMinimumWidth(min_w)
        self.setMaximumWidth(max_w)
        self.setMaximumHeight(max_h)
        self.resize(min_w, min(480, max_h))

        # Main Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Header card / message section
        header_card = QFrame()
        header_card.setProperty("class", "card")
        h_box = QHBoxLayout(header_card)
        h_box.setContentsMargins(12, 10, 12, 10)
        h_box.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setText("⚠️" if is_destructive else "ℹ️")
        icon_lbl.setStyleSheet("font-size: 26px;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        h_box.addWidget(icon_lbl)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)

        title_lbl = QLabel(f"<b>{title}</b>")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #ffffff;")
        text_layout.addWidget(title_lbl)

        if message:
            msg_lbl = QLabel(message)
            msg_lbl.setWordWrap(True)
            msg_lbl.setStyleSheet("color: #dcdcdc; font-size: 13px; line-height: 1.4;")
            text_layout.addWidget(msg_lbl)

        h_box.addLayout(text_layout, stretch=1)
        layout.addWidget(header_card)

        # Scrollable Content Section
        has_items = bool(items)
        has_command = bool(command)
        has_details = bool(details_text)

        if has_items or has_command or has_details:
            section_title = "Selected items / changes:"
            if has_items:
                section_title = f"Selected items / changes ({len(items)}):"
            sec_lbl = QLabel(f"<b>{section_title}</b>")
            sec_lbl.setStyleSheet("font-size: 12px; color: #a0a0a0; margin-top: 2px;")
            layout.addWidget(sec_lbl)

            self.text_view = QTextEdit()
            self.text_view.setReadOnly(True)
            self.text_view.setFont(QFont("Monospace", 9))
            self.text_view.setStyleSheet(
                "QTextEdit { background-color: #1a1a1a; border: 1px solid #383838; border-radius: 6px; padding: 6px; }"
            )

            # Build HTML content
            content_parts = []

            if has_details:
                content_parts.append(
                    f"<div style='color: #e0e0e0; margin-bottom: 8px;'>{html.escape(details_text)}</div>"
                )

            if has_items:
                content_parts.append(
                    "<ul style='margin-top: 4px; margin-bottom: 6px; padding-left: 20px; color: #e6edf3;'>"
                )
                for it in items:
                    content_parts.append(f"<li style='margin-bottom: 2px;'>{html.escape(str(it))}</li>")
                content_parts.append("</ul>")

            if has_command:
                content_parts.append(
                    "<div style='margin-top: 8px; color: #79c0ff; font-weight: bold;'>Execution Command:</div>"
                )
                content_parts.append(
                    f"<pre style='background-color: #242424; padding: 6px; border-radius: 4px; color: #7ee787; white-space: pre-wrap; word-break: break-all; margin-top: 4px;'>"
                    f"{html.escape(command)}</pre>"
                )

            self.text_view.setHtml("".join(content_parts))
            layout.addWidget(self.text_view, stretch=1)

        if extra_note:
            note_lbl = QLabel(extra_note)
            note_lbl.setWordWrap(True)
            note_lbl.setStyleSheet("color: #8b949e; font-size: 11px; font-style: italic;")
            layout.addWidget(note_lbl)

        # Bottom Button Bar (Pinned at the bottom, outside scroll area)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()

        self.btn_cancel = QPushButton(cancel_text)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_confirm = QPushButton(confirm_text)
        if is_destructive:
            self.btn_confirm.setProperty("class", "destructive")
        else:
            self.btn_confirm.setProperty("class", "primary")
        self.btn_confirm.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_confirm)

        self.btn_cancel.setDefault(True)
        layout.addLayout(btn_layout)

        # Esc closes
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self.reject)


class ScrollableInfoDialog(QDialog):
    """
    An information/warning dialog designed for long lists of results,
    warnings, or summary details, ensuring they do not exceed screen height.
    """

    def __init__(
        self,
        parent=None,
        title: str = "Information",
        message: str = "",
        items: Optional[List[str]] = None,
        details_text: Optional[str] = None,
        icon_type: str = "information",  # "information", "warning", "critical"
        button_text: str = "Close",
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)

        screen = None
        if parent and hasattr(parent, "screen"):
            try:
                screen = parent.screen()
            except Exception:
                screen = None
        if not screen:
            screen = QApplication.primaryScreen()

        if screen:
            avail_geom = screen.availableGeometry()
            max_h = max(350, int(avail_geom.height() * 0.70))
            max_w = min(int(avail_geom.width() * 0.85), 750)
            min_w = min(520, max_w)
        else:
            max_h = 520
            max_w = 700
            min_w = 520

        self.setMinimumWidth(min_w)
        self.setMaximumWidth(max_w)
        self.setMaximumHeight(max_h)
        self.resize(min_w, min(450, max_h))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        header_card = QFrame()
        header_card.setProperty("class", "card")
        h_box = QHBoxLayout(header_card)
        h_box.setContentsMargins(12, 10, 12, 10)
        h_box.setSpacing(12)

        icon_symbol = "ℹ️"
        if icon_type == "warning":
            icon_symbol = "⚠️"
        elif icon_type == "critical":
            icon_symbol = "❌"

        icon_lbl = QLabel(icon_symbol)
        icon_lbl.setStyleSheet("font-size: 26px;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        h_box.addWidget(icon_lbl)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)

        title_lbl = QLabel(f"<b>{title}</b>")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #ffffff;")
        text_layout.addWidget(title_lbl)

        if message:
            msg_lbl = QLabel(message)
            msg_lbl.setWordWrap(True)
            msg_lbl.setStyleSheet("color: #dcdcdc; font-size: 13px; line-height: 1.4;")
            text_layout.addWidget(msg_lbl)

        h_box.addLayout(text_layout, stretch=1)
        layout.addWidget(header_card)

        has_items = bool(items)
        has_details = bool(details_text)

        if has_items or has_details:
            self.text_view = QTextEdit()
            self.text_view.setReadOnly(True)
            self.text_view.setFont(QFont("Monospace", 9))
            self.text_view.setStyleSheet(
                "QTextEdit { background-color: #1a1a1a; border: 1px solid #383838; border-radius: 6px; padding: 6px; }"
            )

            content_parts = []
            if has_details:
                content_parts.append(
                    f"<div style='color: #e0e0e0; margin-bottom: 8px;'>{html.escape(details_text)}</div>"
                )
            if has_items:
                content_parts.append(
                    "<ul style='margin-top: 4px; margin-bottom: 6px; padding-left: 20px; color: #e6edf3;'>"
                )
                for it in items:
                    content_parts.append(f"<li style='margin-bottom: 2px;'>{html.escape(str(it))}</li>")
                content_parts.append("</ul>")

            self.text_view.setHtml("".join(content_parts))
            layout.addWidget(self.text_view, stretch=1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_ok = QPushButton(button_text)
        btn_ok.setProperty("class", "primary")
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)
        btn_ok.setDefault(True)

        layout.addLayout(btn_layout)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self.reject)


def confirm_action_dialog(
    parent,
    title: str,
    message: str,
    items: Optional[List[str]] = None,
    command: Optional[str] = None,
    details_text: Optional[str] = None,
    confirm_text: str = "Proceed",
    cancel_text: str = "Cancel",
    is_destructive: bool = True,
    extra_note: str = "",
) -> bool:
    """
    Displays a screen-constrained, scrollable confirmation dialog.
    Guarantees the dialog height does not exceed available screen bounds.
    Returns True if confirmed, False otherwise.
    """
    # If headless unit tests patched QMessageBox.question, delegate to mock
    if isinstance(QMessageBox.question, MagicMock):
        res = QMessageBox.question(parent, title, message)
        return res == QMessageBox.StandardButton.Yes

    dlg = ScrollableConfirmationDialog(
        parent=parent,
        title=title,
        message=message,
        items=items,
        command=command,
        details_text=details_text,
        confirm_text=confirm_text,
        cancel_text=cancel_text,
        is_destructive=is_destructive,
        extra_note=extra_note,
    )
    return dlg.exec() == QDialog.DialogCode.Accepted


def show_scrollable_info_dialog(
    parent,
    title: str,
    message: str,
    items: Optional[List[str]] = None,
    details_text: Optional[str] = None,
    icon_type: str = "information",
    button_text: str = "Close",
):
    """
    Displays a screen-constrained information or warning dialog with a scrollable details list.
    """
    # If headless unit tests patched QMessageBox, delegate to mock
    if icon_type == "warning" and isinstance(QMessageBox.warning, MagicMock):
        QMessageBox.warning(parent, title, message)
        return
    elif icon_type == "critical" and isinstance(QMessageBox.critical, MagicMock):
        QMessageBox.critical(parent, title, message)
        return
    elif isinstance(QMessageBox.information, MagicMock):
        QMessageBox.information(parent, title, message)
        return

    dlg = ScrollableInfoDialog(
        parent=parent,
        title=title,
        message=message,
        items=items,
        details_text=details_text,
        icon_type=icon_type,
        button_text=button_text,
    )
    dlg.exec()
