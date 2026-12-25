"""Command-line entry point: open the dashboard, or close a running one safely."""
from __future__ import annotations

import argparse
import sys
import traceback
from datetime import datetime
from pathlib import Path

from dashboard import __version__


def write_report(data_dir: Path, error: BaseException) -> Path | None:
    """Save technical details of a failure to a file the person can choose to share."""
    try:
        reports = data_dir / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        path = reports / f"report-{datetime.now():%Y%m%d-%H%M%S}.txt"
        details = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        path.write_text(f"Dashboard Plus {__version__}\n\n{details}", encoding="utf-8")
        return path
    except OSError:
        return None


def keep_printing() -> None:
    """Never let a letter the console cannot show stop the program. A Windows console on a Western code page, or output
    sent to a file, cannot print every letter of a folder or record name; it prints a ? there instead of failing."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run; failures are explained in plain words."""
    parser = argparse.ArgumentParser(prog="dashboard", description="Dashboard Plus")
    parser.add_argument("--data", help="the data folder (default: ./data; in the Mac app, this account's "
                        "Application Support folder)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    parser.add_argument("--close", action="store_true", help="close a running dashboard safely")
    parser.add_argument("--modules", help="the modules folder (default: the one shipped with the program)")
    parser.add_argument("--no-extra-backup", action="store_true",
                        help="keep backups in the data folder only, not also on this computer")
    parser.add_argument("--version", action="store_true", help="print the version and stop")
    args = parser.parse_args(argv)
    keep_printing()

    if args.version:
        print(f"Dashboard Plus {__version__}")
        return 0

    from dashboard import data_location

    chosen = args.data is not None
    data_dir = Path(args.data if chosen else data_location.default_data_dir()).resolve()
    try:
        data_location.check_not_in_bundle(data_dir)
    except data_location.DataFolderError as error:
        print(str(error))  # no report file: it would be written inside the app
        return 1
    try:
        from dashboard import server

        if args.close:
            if server.close_running(data_dir):
                print("Saved and closed. You can unplug the drive now.")
            else:
                print("Dashboard is not running, so there is nothing to close.")
            return 0
        if not chosen:
            data_location.prepare(data_dir)
        modules_dir = Path(args.modules).resolve() if args.modules else None
        from dashboard.core.backups import default_extra_dir

        from dashboard.core.encryption import default_keys_dir

        extra = None if args.no_extra_backup else default_extra_dir()
        server.serve(data_dir, open_browser=not args.no_browser, modules_dir=modules_dir, extra_backup_dir=extra,
                     keys_dir=default_keys_dir())
        return 0
    except KeyboardInterrupt:
        return 0
    except Exception as error:  # noqa: BLE001 - every failure gets a plain message
        from dashboard.errors import PlainError

        report = write_report(data_dir, error)
        print("Sorry, Dashboard Plus could not start or stop properly.")
        if isinstance(error, PlainError):
            print(str(error))
        print("None of your records were deleted.")
        if report:
            print(f"A report with the details was saved to: {report}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
