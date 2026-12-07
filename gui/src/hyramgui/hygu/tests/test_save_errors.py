"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
You should have received a copy of the BSD License along with HELPR.

A save that fails must say so in the user's terms and leave the app telling the truth about
where its data is. Both are reachable in ordinary use -- the folder was renamed since the
dialog opened, the location is read-only -- and neither was covered: an OSError escaped the
slot, reached the user as a raw errno string, and left the app believing it had saved.
"""
import unittest
from pathlib import Path
import tempfile

from ..config import get_config
from ..models import models
from ..utils.messages import save_error_message, load_error_message


class TestSaveFailure(unittest.TestCase):

    def setUp(self):
        cfg = get_config()
        self._original_session_dir = cfg.session_dir
        cfg.session_dir = None
        self.model = models.ModelBase()

    def tearDown(self):
        get_config().session_dir = self._original_session_dir

    def test_save_to_missing_folder_raises(self):
        """A folder that is not there is an OSError the form can catch, not a crash."""
        target = Path(tempfile.gettempdir()) / 'hygu_no_such_folder_xyz' / 'state.hrm'
        with self.assertRaises(FileNotFoundError):
            self.model.save_to_file(target)

    def test_failed_save_does_not_claim_the_filepath(self):
        """The app must not believe it saved to a file it never wrote.

        The path used to be claimed before the write, so a failed "Save As" left the next
        plain Save aimed at the same bad path.
        """
        target = Path(tempfile.gettempdir()) / 'hygu_no_such_folder_xyz' / 'state.hrm'
        with self.assertRaises(FileNotFoundError):
            self.model.save_to_file(target)
        self.assertIsNone(self.model.save_filepath)

    def test_successful_save_claims_the_filepath(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'state.hrm'
            self.model.save_to_file(target)
            self.assertTrue(target.exists())
            self.assertEqual(self.model.save_filepath, target)


class TestErrorMessages(unittest.TestCase):
    """The message names the thing the user can act on: the folder, or the file."""

    def test_missing_folder_names_the_folder(self):
        folder = Path('/root/Downloads')
        msg = save_error_message(folder / 'test1.hrm',
                                  FileNotFoundError(2, 'No such file or directory'))
        self.assertIn('test1.hrm', msg)
        # The message renders the folder the way the platform writes it, so
        # compare against that rather than a POSIX literal (Windows separates
        # with backslashes).
        self.assertIn(str(folder), msg)
        self.assertIn('does not exist', msg)
        self.assertNotIn('Errno', msg)

    def test_read_only_location_says_permission(self):
        msg = save_error_message(Path('/etc/x.hrm'), PermissionError(13, 'Permission denied'))
        self.assertIn('no permission', msg)
        self.assertNotIn('Errno', msg)

    def test_unreadable_save_file_says_it_is_not_valid(self):
        msg = load_error_message(Path('notes.txt'), ValueError('Expecting value'))
        self.assertIn('not a valid save file', msg)


if __name__ == '__main__':
    unittest.main()
