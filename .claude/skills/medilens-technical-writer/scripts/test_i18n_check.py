import importlib.util
import json
import pathlib

_p = pathlib.Path(__file__).with_name("i18n_check.py")
_s = importlib.util.spec_from_file_location("i18n_check", _p)
m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m)


def run(tmp_path, vi, en):
    for n, v in (("vi", vi), ("en", en)):
        (tmp_path / f"{n}.json").write_text(json.dumps({"k": v}))
    return m.main(["x", str(tmp_path / "vi.json"), str(tmp_path / "en.json")])


def test_plural_same_arg_passes(tmp_path):
    en = "{n, plural, one {# part is} other {# parts are}} hidden"
    assert run(tmp_path, "{n} phần ẩn", en) == 0


def test_plural_different_arg_fails(tmp_path):
    assert run(tmp_path, "{n} phần", "{count, plural, one {a} other {b}}") == 1


def test_plain_placeholder_mismatch_fails(tmp_path):
    assert run(tmp_path, "Ca {id}, {date}", "Study {id}") == 1
