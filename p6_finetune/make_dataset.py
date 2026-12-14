"""Project 6(b): build a small train/test set for "diff line in, Project 2 JSON out".

    python -m p6_finetune.make_dataset          # writes data/train.jsonl and data/test.jsonl

Labels for risk come from p2_config_diff/risk.py, the rules the code already owns. Notice what
that means before you spend a GPU hour: if code can produce the label, the model is only being
trained to copy code. The interesting target is the explanation, and that needs human-written examples.
"""
import json
import random
from pathlib import Path

from p2_config_diff.risk import floor_for_line

OUT = Path(__file__).parent / "data"

TEMPLATES = [
    ("+snmp-server community {word} RW", "Adds a read-write SNMPv2c community; anyone who knows it can change the device.", "RFC 3414"),
    ("+snmp-server community {word} RO {acl}", "Adds a read-only SNMPv2c community limited by ACL {acl}.", "RFC 3414"),
    ("+ permit tcp any any eq {port}", "Allows TCP port {port} from any source.", None),
    ("+ permit tcp host {ip} host {ip2} eq {port}", "Allows one host to reach another on TCP port {port}.", None),
    ("- deny   tcp any any eq {port} log", "Removes a logged deny for TCP port {port}.", None),
    ("- neighbor {ip} password 7 {hexw}", "Removes TCP authentication from the BGP session with {ip}.", "RFC 5925"),
    ("+ network {net} mask 255.255.255.0", "Advertises {net}/24 to BGP peers.", "RFC 4271"),
    ("+ntp server {ip}", "Adds {ip} as a time source.", "RFC 5905"),
    ("+ip route {net} 255.255.255.0 Null0", "Adds a discard route for {net}/24.", None),
    ("+ transport input ssh telnet", "Allows cleartext telnet logins on the VTY lines.", "RFC 854"),
    ("+ description {word} uplink", "Changes an interface description.", None),
]


def sample(rng: random.Random) -> dict:
    tpl, expl, rfc = rng.choice(TEMPLATES)
    vals = dict(word=rng.choice(["public", "n0c-ro", "mon1tor", "lab"]), acl=rng.choice([10, 20, 99]),
                port=rng.choice([22, 23, 443, 3389, 8443]), ip=f"198.51.100.{rng.randint(2, 250)}",
                ip2=f"10.12.{rng.randint(0, 9)}.{rng.randint(2, 250)}", hexw="".join(rng.choice("0123456789ABCDEF") for _ in range(12)),
                net=f"172.16.{rng.randint(0, 255)}.0")
    line = tpl.format(**vals)
    risk, _ = floor_for_line(line)
    target = {"diff_line": line, "explanation": expl.format(**vals), "risk": risk, "rfc": rfc}
    return {"messages": [{"role": "user", "content": f"Explain this config diff line as JSON: {line}"},
                         {"role": "assistant", "content": json.dumps(target)}]}


def main(n_train: int = 400, n_test: int = 60, seed: int = 7) -> None:
    rng = random.Random(seed)
    OUT.mkdir(exist_ok=True)
    rows = [sample(rng) for _ in range(n_train + n_test)]
    (OUT / "train.jsonl").write_text("\n".join(json.dumps(r) for r in rows[:n_train]) + "\n")
    (OUT / "test.jsonl").write_text("\n".join(json.dumps(r) for r in rows[n_train:]) + "\n")
    print(f"wrote {n_train} train and {n_test} test examples to {OUT}")


if __name__ == "__main__":
    main()
