# Retired in v5.6.0 (the SOP canvas has no live link); kept so an old Codex hooks.json entry still exits cleanly. Delete it after v5.7.
import sys
try:
    sys.stdin.read()
except Exception:
    pass
sys.stdout.write("{}\n")
