"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Lightweight event/listener primitive used by the hygu model layer.

Event Architecture in hygu
==========================

Hygu uses two parallel event systems intentionally:

1. **Custom ``Event`` (this module)** — Used in the model layer
   (``hygu/models/...``). Plain Python objects with no Qt dependency.
   - Subscribe:   ``some_field.changed += listener_fn``
   - Unsubscribe: ``some_field.changed -= listener_fn``
   - Emit:        ``some_field.changed.emit(self)``
   - Clear all:   ``some_field.changed.clear()``

2. **Qt ``Signal``** — Used in the form layer (``hygu/forms/...``) for
   binding to QML. ``FormField`` wrappers subscribe to model ``Event``
   instances and re-emit them as Qt Signals so QML can bind reactively.

This separation lets the model layer be tested without a Qt event loop
and keeps a clear distinction between UI-initiated changes and
programmatic ones:

- ``changed``           — raised when the user edits a value via the UI;
                          used to drive history / undo recording.
- ``changed_by_model``  — raised when a value is set programmatically;
                          used by ``FormField`` to push the new value
                          into QML without re-recording history.

Class-level vs instance-level events
------------------------------------

Most events are *instance-level*: each field instance owns its own
``Event`` so listeners on one field don't fire for another. A small
number of cross-cutting events (e.g. ``distr_changed`` on UncertainField
class) are *class-level* — defined on the class so any field can broadcast
to listeners interested in any instance. Be careful when adding new
events: if you intend instance scope, assign the ``Event()`` in
``__init__``, not at class-definition time.
"""


class Event:
    """Generic event/listener. Subscribe with ``+=``, unsubscribe with
    ``-=``, fire with ``emit()`` — name chosen to match Qt's
    ``Signal.emit()`` so model code reads the same as the form layer."""

    def __init__(self):
        self.listeners = []

    def __iadd__(self, listener):
        self.listeners.append(listener)
        return self

    def __isub__(self, other):
        if other in self.listeners:
            self.listeners.remove(other)
        return self

    def emit(self, *args, **kwargs):
        """Fire all subscribed listeners. Iterates a copy so a listener
        that unsubscribes mid-emission doesn't skip the next one."""
        for listener in list(self.listeners):
            listener(*args, **kwargs)

    def clear(self):
        """Remove all listeners."""
        self.listeners = []
