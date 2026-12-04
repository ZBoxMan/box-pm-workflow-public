"""Remember confirmed workflow locations on this device, outside the skill bundle."""

import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import sys
import tempfile


def settings_path():
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    device = hashlib.sha256(platform.node().encode("utf-8")).hexdigest()[:16]
    return root / "box-pm" / device / "penpot-review.json"


def read_settings(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def save_settings(path, settings):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as pending:
            json.dump(settings, pending, ensure_ascii=False, indent=2)
            pending.write("\n")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("show", help="read existing choices without creating files")
    save = actions.add_parser("save", help="record choices confirmed by the user")
    save.add_argument("--penpot", required=True)
    save.add_argument("--wiki", default="")
    save.add_argument("--route", required=True, choices=("direct", "inbox", "deferred"))
    save.add_argument("--inbox", default="")
    save.add_argument("--competitors", default="")
    args = parser.parse_args()
    path = settings_path()
    if args.action == "show":
        settings = read_settings(path)
    else:
        settings = {key: value.strip() for key, value in vars(args).items() if key != "action"}
        if not settings["penpot"]:
            parser.error("请填写已确认的 Penpot 环境，或填「按项目指定」。")
        if settings["route"] == "direct" and not settings["wiki"]:
            parser.error("请填写已确认的 Wiki 位置。")
        if settings["route"] == "inbox" and not settings["inbox"]:
            parser.error("请填写知识库规定的收件箱位置。")
        if settings["route"] != "inbox" and settings["inbox"]:
            parser.error("仅在通过收件箱入库时填写收件箱位置。")
        save_settings(path, settings)
    print(json.dumps({"settings": settings}, ensure_ascii=False))


if __name__ == "__main__":
    main()
