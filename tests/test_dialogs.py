"""
Unit tests for ScrollableConfirmationDialog and ScrollableInfoDialog in ConfClean FC.
Verifies that confirmation and result dialogs strictly enforce screen height boundaries,
provide scrollable detail views, and keep action buttons accessible.
"""

import os
import unittest
from unittest.mock import MagicMock, patch

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from confclean.gui.dialogs import (
    ScrollableConfirmationDialog,
    ScrollableInfoDialog,
    confirm_action_dialog,
    show_scrollable_info_dialog,
)

# Ensure offscreen Qt platform for headless testing
os.environ["QT_QPA_PLATFORM"] = "offscreen"


class TestScrollableDialogs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance()
        if not cls.app:
            cls.app = QApplication([])

    def test_confirmation_dialog_height_constraint(self):
        # Create dialog with a very large list of items (simulating 100+ duplicate packages)
        long_items = [f"duplicate-package-item-{i}-1.0-1.fc42.x86_64" for i in range(200)]
        long_cmd = "sudo dnf remove -y " + " ".join(long_items)

        dlg = ScrollableConfirmationDialog(
            title="Confirm Package Removal",
            message="You have selected 200 duplicate packages for removal.",
            items=long_items,
            command=long_cmd,
            confirm_text="Remove Packages",
            is_destructive=True,
        )

        screen = QApplication.primaryScreen()
        avail_height = screen.availableGeometry().height() if screen else 800

        # Maximum dialog height must NOT exceed 70% of available screen height
        self.assertLessEqual(dlg.maximumHeight(), int(avail_height * 0.70) + 10)
        self.assertLessEqual(dlg.height(), dlg.maximumHeight())

        # Verify buttons exist and are accessible
        self.assertTrue(hasattr(dlg, "btn_confirm"))
        self.assertTrue(hasattr(dlg, "btn_cancel"))
        self.assertEqual(dlg.btn_confirm.text(), "Remove Packages")
        self.assertEqual(dlg.btn_cancel.text(), "Cancel")
        self.assertEqual(dlg.btn_confirm.property("class"), "destructive")

        # Verify text view contains items and command
        self.assertTrue(hasattr(dlg, "text_view"))
        self.assertTrue(dlg.text_view.isReadOnly())
        html_content = dlg.text_view.toHtml()
        self.assertIn("duplicate-package-item-0", html_content)
        self.assertIn("duplicate-package-item-199", html_content)
        self.assertIn("sudo dnf remove", html_content)

    def test_confirmation_dialog_non_destructive_style(self):
        dlg = ScrollableConfirmationDialog(
            title="Confirm Restore",
            message="Restore files to original locations.",
            items=["/path/to/config1", "/path/to/config2"],
            confirm_text="Restore",
            is_destructive=False,
        )
        self.assertEqual(dlg.btn_confirm.property("class"), "primary")

    def test_confirmation_dialog_accept_reject(self):
        dlg = ScrollableConfirmationDialog(
            title="Confirm",
            message="Proceed?",
            items=["item1"],
        )
        # Calling accept should set result Accepted
        dlg.btn_confirm.click()
        self.assertEqual(dlg.result(), ScrollableConfirmationDialog.DialogCode.Accepted)

        dlg2 = ScrollableConfirmationDialog(
            title="Confirm",
            message="Proceed?",
            items=["item1"],
        )
        # Calling cancel should set result Rejected
        dlg2.btn_cancel.click()
        self.assertEqual(dlg2.result(), ScrollableConfirmationDialog.DialogCode.Rejected)

    def test_info_dialog_height_constraint(self):
        long_warnings = [f"Warning regarding item {i}: locked file" for i in range(150)]
        dlg = ScrollableInfoDialog(
            title="Cleanup Warnings",
            message="Cleanup finished with warnings.",
            items=long_warnings,
            icon_type="warning",
            button_text="Acknowledge",
        )

        screen = QApplication.primaryScreen()
        avail_height = screen.availableGeometry().height() if screen else 800

        self.assertLessEqual(dlg.maximumHeight(), int(avail_height * 0.70) + 10)
        self.assertLessEqual(dlg.height(), dlg.maximumHeight())
        self.assertTrue(hasattr(dlg, "text_view"))
        self.assertTrue(dlg.text_view.isReadOnly())
        self.assertIn("Warning regarding item 0", dlg.text_view.toHtml())

    @patch.object(ScrollableConfirmationDialog, "exec")
    def test_confirm_action_dialog_helper(self, mock_exec):
        mock_exec.return_value = ScrollableConfirmationDialog.DialogCode.Accepted
        res = confirm_action_dialog(
            None,
            title="Test Title",
            message="Test message",
            items=["pkg1", "pkg2"],
        )
        self.assertTrue(res)
        mock_exec.assert_called_once()

        mock_exec.return_value = ScrollableConfirmationDialog.DialogCode.Rejected
        res = confirm_action_dialog(
            None,
            title="Test Title",
            message="Test message",
            items=["pkg1"],
        )
        self.assertFalse(res)

    @patch.object(ScrollableInfoDialog, "exec")
    def test_show_scrollable_info_dialog_helper(self, mock_exec):
        show_scrollable_info_dialog(
            None,
            title="Info Title",
            message="Info message",
            items=["item1", "item2"],
            icon_type="information",
        )
        mock_exec.assert_called_once()


if __name__ == "__main__":
    unittest.main()
