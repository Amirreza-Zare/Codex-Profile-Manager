"""Entry point for isolated Python (-I -B), no third-party packages required."""
from pathlib import Path
import sys

if sys.version_info < (3, 13):
    print('{"ok":false,"error":"Python 3.13 or newer is required."}')
    raise SystemExit(1)

# Python isolated mode omits the script directory; explicitly allow this reviewed tree.
sys.path.insert(0,str(Path(__file__).resolve().parent))
if sys.argv[1:] == ['auto-watch']:
    from engine.supervisor import main
    raise SystemExit(main())
if len(sys.argv)>1 and sys.argv[1]=='watch':
    del sys.argv[1]
    from engine.memory_watch import main
    raise SystemExit(main())
from engine.cli import main
raise SystemExit(main())
