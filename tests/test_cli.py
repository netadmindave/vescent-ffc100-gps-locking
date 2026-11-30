"""Command-line tool smoke test (simulator)."""


def test_cli_roles_scan_get(tmp_path, capsys):
    from vescentcomb.cli import main
    s = str(tmp_path / "s.json")
    assert main(["--sim", "--settings", s, "scan", "--save"]) == 0
    assert main(["--sim", "--settings", s, "roles"]) == 0
    assert "ffc" in capsys.readouterr().out
    assert main(["--sim", "--settings", s, "--json", "info", "ffc"]) == 0
    assert '"identity"' in capsys.readouterr().out


def test_opl1_target_refresh(world):
    """Target +8 Hz and back, as the bench fix; the sequence does it before every OPL #1 lock."""
    from vescentcomb import discovery
    res = discovery.assign_roles(discovery.scan_all(), {})
    opl = discovery.open_found(res.assignments["opl1"])
    sent = []
    model = world.models.get("opl1") or next(m for m in world.models.values() if hasattr(m, "p") and "BNTGT" in m.p)
    orig = model.handle
    model.handle = lambda c: (sent.append(c), orig(c))[1]
    t = opl.refresh_target(8.0, 0.0)
    assert [c for c in sent if c.startswith("BNTGT ")] == [f"BNTGT {t + 8e-6}", f"BNTGT {t}"]
    assert abs(opl.get_target_beatnote() - t) < 1e-9
    opl.close()
