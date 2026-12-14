"""Consumo por tarea. Uso: python3 scripts/consumo.py dueño/repo [cantidad]"""
import json
import subprocess
import sys
import tempfile

from informe import corridas_de, tabla


def main(repo, cantidad="20"):
    runs = json.loads(subprocess.check_output(
        ["gh", "run", "list", "--repo", repo, "--workflow", "stork.yml", "--limit", cantidad,
         "--json", "databaseId,displayTitle,conclusion,createdAt"]))
    for r in runs:
        if r["conclusion"] == "skipped":
            continue
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["gh", "run", "download", str(r["databaseId"]),
                            "--repo", repo, "--dir", d], capture_output=True)
            corridas = corridas_de(d)
        print(f"\n### {r['createdAt'][:10]} · {r['displayTitle']} ({r['conclusion']})\n")
        print(tabla(corridas) if corridas else "Sin artefactos.")


if __name__ == "__main__":
    main(*sys.argv[1:])
