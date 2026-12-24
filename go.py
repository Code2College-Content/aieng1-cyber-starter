"""The one command for this course. Run python go.py to see every verb."""
import sys

# Written so that even a very old Python gets this far and says what to do.
if sys.version_info < (3, 9):
    if sys.argv[1:2] == ["ready"]:
        print("Python %d.%d: too old" % tuple(sys.version_info[:2]))
        print("Almost ready: 1 thing to fix.")
    print("This is Python %d.%d, and the course needs Python 3.9 or newer: install the newest Python "
          "from python.org, then type the same command again." % tuple(sys.version_info[:2]))
    sys.exit(1)

from check.start import start  # noqa: E402

sys.exit(start(sys.argv[1:]))
