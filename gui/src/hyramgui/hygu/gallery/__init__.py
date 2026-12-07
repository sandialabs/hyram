"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Component gallery: a standalone window showing every hygu component in its states
(normal / error / disabled / null / long-label / long-value).

Run standalone (any env with PySide6, hygu importable as a top-level package):

    python -m hygu.gallery

or from a host app checkout:

    python -m helprgui.hygu.gallery
    python -m hyramgui.hygu.gallery

The gallery is the review artifact for hygu changes: MRs that change rendering
include before/after screenshots of the relevant gallery section.
"""
