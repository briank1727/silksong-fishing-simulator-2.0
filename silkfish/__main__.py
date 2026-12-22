"""`python -m silkfish` opens the GUI; `python -m silkfish rank Mandara ...` runs the old per-pool ranking."""
import sys

if sys.argv[1:2] == ['rank']:
    from . import gamedata  # noqa: F401  puts tools/ on sys.path
    import fish_time
    sys.argv = [sys.argv[0]] + sys.argv[2:]
    fish_time.main()
else:
    from .gui import main
    main()
