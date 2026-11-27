import json
import subprocess

from pathlib import Path


class SkillsProvider:

    PYTHON = (
        Path.home()
        / ".venvs/ovos312/bin/python"
    )

    SCRIPT = """
import json
from importlib.metadata import entry_points

items = []

for plugin in sorted(
    entry_points(group="ovos.plugin.skill"),
    key=lambda p: p.name
):

    dist = plugin.dist

    items.append({
        "id": plugin.name,
        "class": plugin.value,
        "package": (
            dist.metadata["Name"]
            if dist else None
        ),
        "version": (
            dist.version if dist else None
        )
    })

print(json.dumps(items, ensure_ascii=False))
"""

    DESCRIPTIONS = {
        "lumi-identity.lumi": {
            "name": "LUMI Identity",
            "description": "Identidade da assistente"
        },
        "lumi-fallback.lumi": {
            "name": "LUMI Fallback",
            "description": "Inteligência artificial local"
        }
    }

    def core_running(self):

        try:

            result = subprocess.run(
                [
                    "/usr/bin/systemctl",
                    "is-active",
                    "lumi-core.service"
                ],
                capture_output=True,
                text=True,
                timeout=2
            )

            return (
                result.returncode == 0
                and result.stdout.strip() == "active"
            )

        except (
            OSError,
            subprocess.SubprocessError
        ):
            return None

    def skills(self):

        result = subprocess.check_output(
            [
                str(self.PYTHON),
                "-c",
                self.SCRIPT
            ],
            text=True,
            timeout=5,
            stderr=subprocess.PIPE
        )

        items = json.loads(result)

        for item in items:

            metadata = self.DESCRIPTIONS.get(
                item["id"], {}
            )

            item["name"] = metadata.get(
                "name",
                item["id"]
            )

            item["description"] = metadata.get(
                "description",
                "Skill OpenVoiceOS"
            )

        return items

    def snapshot(self):

        result = {
            "available": False,
            "core_running": self.core_running(),
            "total": 0,
            "skills": [],
            "error": None
        }

        try:

            items = self.skills()

            result.update({
                "available": True,
                "total": len(items),
                "skills": items
            })

        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            subprocess.SubprocessError
        ) as exc:

            result["error"] = str(exc)

        return result
