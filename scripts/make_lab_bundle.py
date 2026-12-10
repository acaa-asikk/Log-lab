"""Buat bundle konfigurasi lab di folder privat DI LUAR Git (jalankan di host, bukan di VM).

Isi bundle (semua nilai dibuat acak; tidak ada yang berasal dari repo):
  ca.crt                      CA lab (publik); private key CA dibuang setelah menandatangani
  source/source.env           env Source (token + pseudonym key)
  source/tls.crt, tls.key     sertifikat Source (SAN sesuai profil)
  source/test-accounts.json   akun fiktif demo-user-01/02
  monitor/monitor.env         env Monitor (token yang SAMA, hash password operator)
  monitor/tls.crt, tls.key    sertifikat Monitor (SAN sesuai profil)
  KREDENSIAL-PRIVAT.txt       password operator dan akun demo (satu-satunya tempat password asli)

Mode default (`--profile vmware-host-only`) memakai IP kontrak 172.16.202.21/.22.
Mode `--profile dev-remote` mengizinkan komunikasi lintas laptop via Nginx / Port Forwarding / VPN
dengan tetap mewajibkan HTTPS, verifikasi CA, SAN yang valid, dan secret terpisah.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loglab.contract import (ContractError, check_ca_pair, load_contract, parse_env,  # noqa: E402
                             render_env, validate_pair)
from loglab.security import hash_password  # noqa: E402

CA_DAYS = 365
CERT_DAYS = 365


def _openssl(*args: str, cwd: Path | None = None) -> None:
    subprocess.run(["openssl", *args], check=True, capture_output=True, cwd=cwd)


def _format_san_item(raw: str) -> str:
    item = raw.strip()
    if item.startswith(("IP:", "DNS:")):
        return item
    try:
        ipaddress.ip_address(item)
        return f"IP:{item}"
    except ValueError:
        return f"DNS:{item}"


def _dedupe_san(items: list[str]) -> str:
    seen: list[str] = []
    for raw in items:
        if not raw:
            continue
        formatted = _format_san_item(raw)
        if formatted not in seen:
            seen.append(formatted)
    return ",".join(seen)


def _make_ca(out: Path) -> Path:
    key = out / "ca.key"
    _openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(key))
    _openssl("req", "-x509", "-new", "-key", str(key), "-sha256", "-days", str(CA_DAYS),
             "-subj", "/CN=LogLab Lab CA", "-addext", "basicConstraints=critical,CA:TRUE",
             "-addext", "keyUsage=critical,keyCertSign,cRLSign",
             "-addext", "subjectKeyIdentifier=hash", "-out", str(out / "ca.crt"))
    return key


def _make_leaf(directory: Path, ca_dir: Path, ca_key: Path, common_name: str, sans: list[str]) -> None:
    key, csr, crt, ext = (directory / "tls.key", directory / "tls.csr", directory / "tls.crt", directory / "ext.cnf")
    san_line = _dedupe_san(sans)
    if not san_line:
        raise ValueError(f"SAN kosong untuk {common_name}")
    _openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(key))
    _openssl("req", "-new", "-key", str(key), "-subj", f"/CN={common_name}", "-out", str(csr))
    ext.write_text(
        f"subjectAltName={san_line}\nbasicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n"
        "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n",
        encoding="utf-8",
    )
    _openssl("x509", "-req", "-in", str(csr), "-CA", str(ca_dir / "ca.crt"), "-CAkey", str(ca_key),
             "-CAcreateserial", "-days", str(CERT_DAYS), "-sha256", "-extfile", str(ext), "-out", str(crt),
             cwd=directory)
    for leftover in (csr, ext, directory / "ca.srl"):
        leftover.unlink(missing_ok=True)
    _openssl("verify", "-CAfile", str(ca_dir / "ca.crt"), str(crt))


def _fill(template: str, extra_top: list[str] | None = None, **values: str) -> str:
    lines = []
    for line in template.splitlines():
        key, sep, _ = line.partition("=")
        lines.append(f"{key}={values[key]}" if sep and key in values else line)
    if extra_top:
        header = [ln for ln in lines if ln.startswith("#")]
        body = [ln for ln in lines if not ln.startswith("#")]
        lines = header + extra_top + body
    return "\n".join(lines) + "\n"


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def build(
    out: Path,
    *,
    profile: str = "vmware-host-only",
    source_bind: str | None = None,
    monitor_bind: str | None = None,
    monitor_url: str | None = None,
    port: int | None = None,
    source_sans: list[str] | None = None,
    monitor_sans: list[str] | None = None,
) -> list[str]:
    if shutil.which("openssl") is None:
        raise SystemExit("openssl tidak ditemukan")
    contract = load_contract()
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"GAGAL: {out} tidak kosong; tidak menimpa bundle yang ada.")
    out.mkdir(parents=True, exist_ok=True)
    os.chmod(out, 0o700)
    os.umask(0o077)

    roles = contract["roles"]
    resolved_port = port or contract["network"]["https_port"]
    if profile == "vmware-host-only":
        src_bind = source_bind or roles["source"]["ip"]
        mon_bind = monitor_bind or roles["monitor"]["ip"]
        mon_url = monitor_url or contract["api"]["monitor_origin"]
        src_san_list = [src_bind, *(source_sans or [])]
        mon_san_list = [mon_bind, *(monitor_sans or [])]
        extra_env: list[str] = []
    else:
        src_bind = source_bind or "0.0.0.0"
        mon_bind = monitor_bind or "0.0.0.0"
        mon_url = monitor_url or f"https://loglab-monitor.internal:{resolved_port}"
        parsed_mon = urlsplit(mon_url)
        mon_host = parsed_mon.hostname or ""
        src_san_list = [
            *([] if src_bind in ("0.0.0.0", "::") else [src_bind]),
            roles["source"]["ip"],
            "127.0.0.1",
            "DNS:loglab-source.internal",
            *(source_sans or []),
        ]
        mon_san_list = [
            *([] if mon_bind in ("0.0.0.0", "::") else [mon_bind]),
            *([] if not mon_host else [mon_host]),
            roles["monitor"]["ip"],
            "127.0.0.1",
            "DNS:loglab-monitor.internal",
            *(monitor_sans or []),
        ]
        extra_env = ["LOGLAB_NETWORK_PROFILE=dev-remote"]

    token, pseudonym_key = secrets.token_hex(32), secrets.token_hex(32)
    operator_password = secrets.token_urlsafe(18)
    demo = {name: secrets.token_urlsafe(18) for name in roles["source"]["demo_usernames"]}

    (out / "source").mkdir()
    (out / "monitor").mkdir()
    with tempfile.TemporaryDirectory() as scratch_name:  # private key CA hanya hidup selama pembuatan
        scratch = Path(scratch_name)
        ca_key = _make_ca(scratch)
        shutil.copy2(scratch / "ca.crt", out / "ca.crt")
        _make_leaf(out / "source", scratch, ca_key, "loglab-source", src_san_list)
        _make_leaf(out / "monitor", scratch, ca_key, "loglab-monitor", mon_san_list)

    (out / "source" / "source.env").write_text(
        _fill(
            render_env(contract, "source"),
            extra_top=extra_env,
            LOGLAB_PORT=str(resolved_port),
            LOGLAB_BIND_HOST=src_bind,
            LOGLAB_MONITOR_URL=mon_url,
            LOGLAB_SOURCE_TOKEN=token,
            LOGLAB_PSEUDONYM_KEY=pseudonym_key,
        ),
        encoding="utf-8",
    )
    (out / "monitor" / "monitor.env").write_text(
        _fill(
            render_env(contract, "monitor"),
            extra_top=extra_env,
            LOGLAB_PORT=str(resolved_port),
            LOGLAB_BIND_HOST=mon_bind,
            LOGLAB_SOURCE_TOKEN=token,
            LOGLAB_OPERATOR_PASSWORD_HASH=hash_password(operator_password),
        ),
        encoding="utf-8",
    )
    (out / "source" / "test-accounts.json").write_text(json.dumps(demo, indent=2) + "\n", encoding="utf-8")
    (out / "KREDENSIAL-PRIVAT.txt").write_text(
        "PRIVAT. Jangan masuk Git, chat, atau laporan.\n"
        f"profile: {profile}\n"
        f"monitor_url (untuk Source): {mon_url}\n"
        f"operator ({mon_bind}:{resolved_port}): {contract_operator(contract)} / {operator_password}\n"
        + "".join(f"{name}: {password}\n" for name, password in demo.items()),
        encoding="utf-8",
    )

    for path in out.rglob("*"):
        os.chmod(path, 0o700 if path.is_dir() else 0o600)

    # Pemeriksaan sebelum bundle diserahkan: env pasangan cocok dan CA identik.
    validate_pair(contract, parse_env(out / "source" / "source.env"), parse_env(out / "monitor" / "monitor.env"))
    check_ca_pair(out / "ca.crt", out / "ca.crt")
    return sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())


def contract_operator(contract: dict) -> str:
    values = contract["roles"]["monitor"].get("operator_username")
    if isinstance(values, str):
        return values
    return "operator"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="folder tujuan (harus kosong/belum ada, di luar repo)")
    parser.add_argument("--profile", choices=["vmware-host-only", "dev-remote"], default="vmware-host-only",
                        help="profil jaringan (default: vmware-host-only untuk staging/production)")
    parser.add_argument("--source-bind", help="bind host untuk Source (mis. 0.0.0.0 atau IP VM)")
    parser.add_argument("--monitor-bind", help="bind host untuk Monitor (mis. 0.0.0.0 atau IP VM)")
    parser.add_argument("--monitor-url", help="origin HTTPS Monitor/Nginx yang dituju Source (mis. https://192.168.1.50:8443)")
    parser.add_argument("--port", type=int, help="port HTTPS (default 8443)")
    parser.add_argument("--source-san", help="daftar SAN tambahan untuk Source dipisah koma (mis. IP:192.168.1.20,DNS:source.local)")
    parser.add_argument("--monitor-san", help="daftar SAN tambahan untuk Monitor/Nginx dipisah koma (mis. IP:192.168.1.50,DNS:monitor.local)")
    args = parser.parse_args(argv)
    out = args.out.expanduser().resolve()
    repo = Path(__file__).resolve().parents[1]
    if out == repo or repo in out.parents:
        print("GAGAL: bundle harus berada di luar repo Git.", file=sys.stderr)
        return 2
    try:
        files = build(
            out,
            profile=args.profile,
            source_bind=args.source_bind,
            monitor_bind=args.monitor_bind,
            monitor_url=args.monitor_url,
            port=args.port,
            source_sans=_split_csv(args.source_san),
            monitor_sans=_split_csv(args.monitor_san),
        )
    except (ContractError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"GAGAL: {type(exc).__name__}: {exc}" if isinstance(exc, (ContractError, ValueError)) else f"GAGAL: {type(exc).__name__}", file=sys.stderr)
        return 1
    print(f"Bundle dibuat di {out} ({len(files)} berkas, profile={args.profile}):")
    for name in files:
        print("  " + name)
    print("Password asli hanya ada di KREDENSIAL-PRIVAT.txt. Salin source/ dan ca.crt ke VM A, monitor/ dan ca.crt ke VM B.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
