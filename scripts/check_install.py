"""Run the install commands from the guides with local assets in place of public downloads."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from release import ROOT, version

CHECKS = {
    "python": ("python3 -m venv env && source env/bin/activate", "python3 -c 'from uniscript import Client'"),
    "node": ("npm init -y", """node --input-type=module -e 'import { Uniscript } from "@uniscript/sender"'"""),
    "go": ("go mod init example.com/consumer", 'go build "$module"'),
    "php": ("echo '{}' > composer.json", r"""php -r 'require "vendor/autoload.php"; exit(class_exists(Uniscript\Sender\Client::class) ? 0 : 1);'"""),
    "dotnet": ('export NUGET_PACKAGES="$PWD/packages"; dotnet new console --no-restore',
               """echo 'Console.WriteLine(typeof(Uniscript.Sender.SenderClient));' > Program.cs
dotnet build --no-restore"""),
    "ruby": ('export GEM_HOME="$PWD/gems"', """ruby -runiscript -e 'abort unless Uniscript::VERSION == ARGV.first' "$v" """),
    "java": ('export MAVEN_OPTS="-Dmaven.repo.local=$PWD/m2"',
             """javap -classpath "m2/com/uniloop/uniscript-sender/$v/uniscript-sender-$v.jar" com.uniloop.uniscript.SenderClient"""),
}


def check(tag):
    v = version(tag)
    assets = ROOT / "build/release" / tag
    for lang, (setup, verify) in CHECKS.items():
        guide = (ROOT / "sdks" / lang / "README.md").read_text()
        snippet = guide.split("```sh\n", 1)[1].split("```", 1)[0]
        downloads = re.findall(r'^curl -fsSLO "\$base/([^"/]+)"$', snippet, re.M)
        if not downloads:
            raise ValueError(f"No release downloads for {lang}")
        install = snippet.rsplit('curl -fsSLO ', 1)[1].split("\n", 1)[1]
        print(f"Checking {lang}", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            for pattern in downloads:
                name = pattern.replace("$v", v)
                (Path(tmp) / name).write_bytes((assets / name).read_bytes())
            subprocess.run(["bash", "-euc", f"v={v}\n{setup}\n{install}\n{verify}"], cwd=tmp, check=True)


if __name__ == "__main__":
    check(sys.argv[1])
