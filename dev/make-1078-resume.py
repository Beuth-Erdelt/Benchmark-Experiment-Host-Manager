"""
Cut a test-docs script down to the experiments from a given log onwards (#1078 resume).

Usage: python dev/make-1078-resume.py <script> <first log name> <output script>

Keeps the header up to and including `source ./scripts/testfunctions.sh`, then every
line from the comment block in front of the experiment that writes <first log name>
to the end (report_total, clean_logs).
"""
import sys

script, first_log, output = sys.argv[1:4]
lines = open(script, encoding="utf-8").read().split("\n")

source = next(i for i, l in enumerate(lines) if l.startswith("source ./scripts/testfunctions.sh"))
target = [i for i, l in enumerate(lines) if f"$LOG_DIR/{first_log}.log" in l and "run &>" in l]
assert len(target) == 1, (first_log, target)
# back to the start of the bexhoma command
start = target[0]
while not lines[start].startswith("bexhoma "):
    start -= 1
# and back over the comment block that documents it
while start > 0 and lines[start - 1].startswith("#"):
    start -= 1

header = lines[:source + 1] + ["", f"# Resumed from {first_log} (#1078), cut by make-1078-resume.py", ""]
out = header + lines[start:]
open(output, "w", encoding="utf-8", newline="\n").write("\n".join(out))
logs = [l.split("$LOG_DIR/")[1].split(".log")[0] for l in lines[start:] if "run &>$LOG_DIR/" in l]
print(f"{output}: {len(logs)} experiments: {', '.join(logs)}")
