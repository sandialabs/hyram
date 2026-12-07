"""
Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

QML number validators that preserve rejected text until the input reverts it.
"""
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtQml import QmlElement

QML_IMPORT_NAME = "hygu.classes"
QML_IMPORT_MAJOR_VERSION = 1


@QmlElement
class StrictDoubleValidator(QDoubleValidator):
    def fixup(self, text):
        return text


@QmlElement
class StrictIntValidator(QIntValidator):
    def fixup(self, text):
        return text
