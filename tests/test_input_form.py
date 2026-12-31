"""Tests for the Klippel LPM import into the form and for reverting changed inputs.

Run from the repository root:
    python -m unittest tests.test_input_form
"""

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore as qtc
from PySide6 import QtWidgets as qtw

import utils.file_io as fio
from config.app_config import singleton_settings
from gui.main_window import MainWindow
from tests.test_klippel_lpm import FREE_AIR_LE, FREE_AIR_LEACH, IN_BOX_LE
from utils.paths import get_main_dir


class SilentSoundEngine(qtc.QObject):
    def good_beep(self):
        pass

    def bad_beep(self):
        pass


class TestInputForm(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qtw.QApplication.instance() or qtw.QApplication([])
        cls.wires = fio.read_wire_table(get_main_dir().joinpath(singleton_settings().get_value("vc_table_file")))

    def setUp(self):
        # a coil choice opens the drop-down list, which needs no answer here
        popup = mock.patch.object(qtw.QComboBox, "showPopup")
        popup.start()
        self.addCleanup(popup.stop)
        self.sound_engine = SilentSoundEngine()
        self.window = MainWindow(self.sound_engine, self.wires,
                                 open_user_file=get_main_dir().joinpath("data", "startup.sscf"))
        self.addCleanup(self.window.deleteLater)
        self.form = self.window.input_form
        self.widgets = self.form.interactable_widgets
        self.app.processEvents()

    def import_lpm(self, text: str):
        with mock.patch.object(qtw.QApplication, "clipboard") as clipboard:
            clipboard.return_value.text.return_value = text
            self.window.import_klippel_lpm_from_clipboard()
        self.app.processEvents()

    def revert(self):
        self.assertTrue(self.window.revert_action.isEnabled())
        self.window.revert_action.trigger()
        self.app.processEvents()

    def assert_unchanged(self, state: dict):
        self.assertEqual(repr(self.window.get_state()), repr(state))
        self.assertEqual(self.form._changed_keys, set())
        self.assertEqual(self.window.update_button.styleSheet(), "")
        self.assertFalse(self.window.revert_action.isEnabled())

    def test_import_fills_form(self):
        self.import_lpm(IN_BOX_LE)
        state = self.window.get_state()
        expected = dict(fs=100, Qms=4.26, Sd=50e-4, Bl_p2=5.13, Bl_p3=5.13, Re_p2=4.4, Re_p3=4.4,
                        Le=0.25e-3, Mmd_p2=5.5e-3, Mms_p3=6e-3, Vb=3e-3)
        for key, value in expected.items():
            self.assertAlmostEqual(state[key], value, places=9, msg=key)
        self.assertEqual(state["motor_spec_type"]["current_data"], "define_Bl_Re_Mms")
        self.assertEqual(state["enclosure_type"], 1)

    def test_import_with_inductance(self):
        self.import_lpm(FREE_AIR_LE)
        self.assertAlmostEqual(self.window.get_state()["Le"], 0.25e-3, places=9)
        self.assertIn("Le", self.form._changed_keys)
        self.assertTrue(self.window._update_model_button_clicked())
        self.assertAlmostEqual(self.window.speaker_model_state["system"].combined.Le, 0.25e-3, places=9)

    def test_import_without_inductance_keeps_le(self):
        "Leach's K and n are not converted to an Le."
        self.widgets["Le"].setValue(0.5)
        self.import_lpm(FREE_AIR_LEACH)
        self.assertAlmostEqual(self.window.get_state()["Le"], 0.5e-3, places=9)

    def test_import_without_lpm_data_leaves_form(self):
        state = self.window.get_state()
        with mock.patch.object(qtw.QMessageBox, "exec") as message:
            self.import_lpm("not LPM data")
        message.assert_called_once()
        self.assert_unchanged(state)

    def test_revert_import(self):
        state = self.window.get_state()
        self.import_lpm(IN_BOX_LE)
        self.revert()
        self.assert_unchanged(state)

    def test_revert_keeps_title_and_notes(self):
        self.widgets["fs"].setValue(77)
        self.window.title_textbox.setText("new title")
        self.window.notes_textbox.setPlainText("new notes")
        self.app.processEvents()
        self.revert()
        state = self.window.get_state()
        self.assertEqual((state["user_title"], state["user_notes"]), ("new title", "new notes"))

    def test_revert_goes_back_to_last_update(self):
        self.import_lpm(IN_BOX_LE)
        self.assertTrue(self.window._update_model_button_clicked())
        self.app.processEvents()
        state = self.window.get_state()
        self.assert_unchanged(state)
        self.widgets["fs"].setValue(77)
        self.app.processEvents()
        self.revert()
        self.assert_unchanged(state)

    def test_revert_after_failed_coil_calculation(self):
        "The coil options and the results text come back as well."
        motor = self.widgets["motor_spec_type"]
        motor.setCurrentIndex(motor.findData("define_coil"))
        self.window.update_coil_choices_button_clicked()
        self.widgets["coil_options"].setCurrentIndex(0)
        self.assertTrue(self.window._update_model_button_clicked())
        self.app.processEvents()
        state = self.window.get_state()
        results = self.window.results_textbox.toPlainText()

        self.widgets["target_Re"].setValue(9999)
        self.assertFalse(self.window._update_model_button_clicked())
        self.app.processEvents()
        self.assertNotEqual(self.window.results_textbox.toPlainText(), results)

        self.revert()
        self.assert_unchanged(state)
        self.assertEqual(self.window.results_textbox.toPlainText(), results)


if __name__ == "__main__":
    unittest.main()
