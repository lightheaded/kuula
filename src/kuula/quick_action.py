"""Generate and install the "Transcribe with kuula" Finder Quick Action.

An Automator Quick Action is a .workflow bundle: Contents/Info.plist declares
the Services-menu entry, Contents/document.wflow holds a single Run Shell
Script action. Generating it here avoids shipping an opaque binary bundle in
the repo.
"""

from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path

SERVICES_DIR = Path("~/Library/Services").expanduser()
WORKFLOW_NAME = "Transcribe with kuula.workflow"

SHELL_SCRIPT = """\
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
LOG="$HOME/Library/Logs/kuula-quick-action.log"
for f in "$@"; do
  name="$(basename "$f")"
  osascript -e "display notification \\"$name\\" with title \\"kuula: transcribing...\\"" || true
  if kuula transcribe "$f" >>"$LOG" 2>&1; then
    osascript -e "display notification \\"Transcript saved next to the file\\" with title \\"kuula: done\\" subtitle \\"$name\\"" || true
  else
    osascript -e "display notification \\"See ~/Library/Logs/kuula-quick-action.log\\" with title \\"kuula: failed\\" subtitle \\"$name\\"" || true
  fi
done
"""

INFO_PLIST = {
    "NSServices": [
        {
            "NSBackgroundColorName": "background",
            "NSIconName": "NSActionTemplate",
            "NSMenuItem": {"default": "Transcribe with kuula"},
            "NSMessage": "runWorkflowAsService",
            "NSSendFileTypes": ["public.audio", "public.movie"],
        }
    ]
}


def _document_wflow() -> dict:
    action_uuid = "8A11A2C6-0000-4000-8000-000000000001"
    input_uuid = "8A11A2C6-0000-4000-8000-000000000002"
    output_uuid = "8A11A2C6-0000-4000-8000-000000000003"
    return {
        "AMApplicationBuild": "528",
        "AMApplicationVersion": "2.10",
        "AMDocumentVersion": "2",
        "actions": [
            {
                "action": {
                    "AMAccepts": {
                        "Container": "List",
                        "Optional": True,
                        "Types": ["com.apple.cocoa.string"],
                    },
                    "AMActionVersion": "2.0.3",
                    "AMApplication": ["Automator"],
                    "AMParameterProperties": {
                        "COMMAND_STRING": {},
                        "CheckedForUserDefaultShell": {},
                        "inputMethod": {},
                        "shell": {},
                        "source": {},
                    },
                    "AMProvides": {
                        "Container": "List",
                        "Types": ["com.apple.cocoa.string"],
                    },
                    "ActionBundlePath": "/System/Library/Automator/Run Shell Script.action",
                    "ActionName": "Run Shell Script",
                    "ActionParameters": {
                        "COMMAND_STRING": SHELL_SCRIPT,
                        "CheckedForUserDefaultShell": True,
                        "inputMethod": 1,
                        "shell": "/bin/zsh",
                        "source": "",
                    },
                    "BundleIdentifier": "com.apple.RunShellScript",
                    "CFBundleVersion": "2.0.3",
                    "CanShowSelectedItemsWhenRun": False,
                    "CanShowWhenRun": True,
                    "Category": ["AMCategoryUtilities"],
                    "Class Name": "RunShellScriptAction",
                    "InputUUID": input_uuid,
                    "Keywords": ["Shell", "Script", "Command", "Run", "Unix"],
                    "OutputUUID": output_uuid,
                    "UUID": action_uuid,
                    "UnlocalizedApplications": ["Automator"],
                    "arguments": {
                        "0": {
                            "default value": 0,
                            "name": "inputMethod",
                            "required": "0",
                            "type": "0",
                            "uuid": "0",
                        }
                    },
                    "isViewVisible": 1,
                    "location": "309.000000:253.000000",
                    "nibPath": "/System/Library/Automator/Run Shell Script.action/Contents/Resources/Base.lproj/main.nib",
                },
                "isViewVisible": 1,
            }
        ],
        "connectors": {},
        "workflowMetaData": {
            "applicationBundleIDsByPath": {},
            "applicationPaths": [],
            "inputTypeIdentifier": "com.apple.Automator.fileSystemObject",
            "outputTypeIdentifier": "com.apple.Automator.nothing",
            "presentationMode": 11,
            "processesInput": False,
            "serviceInputTypeIdentifier": "com.apple.Automator.fileSystemObject",
            "serviceOutputTypeIdentifier": "com.apple.Automator.nothing",
            "serviceProcessesInput": False,
            "systemImageName": "NSActionTemplate",
            "useAutomaticInputType": False,
            "workflowTypeIdentifier": "com.apple.Automator.servicesMenu",
        },
    }


def quick_action_path() -> Path:
    return SERVICES_DIR / WORKFLOW_NAME


def quick_action_installed() -> bool:
    return quick_action_path().exists()


def install_quick_action() -> Path:
    bundle = quick_action_path()
    contents = bundle / "Contents"
    contents.mkdir(parents=True, exist_ok=True)
    with open(contents / "Info.plist", "wb") as fp:
        plistlib.dump(INFO_PLIST, fp)
    with open(contents / "document.wflow", "wb") as fp:
        plistlib.dump(_document_wflow(), fp)
    # Nudge the Services registry so the entry appears without a logout
    subprocess.run(
        ["/System/Library/CoreServices/pbs", "-update"],
        capture_output=True,
        check=False,
    )
    return bundle


def uninstall_quick_action() -> bool:
    import shutil

    bundle = quick_action_path()
    if bundle.exists():
        shutil.rmtree(bundle)
        return True
    return False
