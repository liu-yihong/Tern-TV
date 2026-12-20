# SPDX-License-Identifier: GPL-3.0-or-later
"""Radio acceptance-corpus regression tests (uiux32 radio-mode follow-up).

Local-only: reads the curated corpus and playlist fixtures from this checkout and
drives the real data parser through the off-device Lua harness.  No network or
device access is needed or performed.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, _data_parser  # noqa: E402

M3U_PATH = PROJECT / "radio-acceptance.m3u"
JSON_PATH = PROJECT / "radio-acceptance.json"
FIXTURE_DIR = HERE / "fixtures" / "radio"

# The corpus contract: 23 entries across 9 format/wrapper groups.
EXPECTED_GROUPS = [
    "验收·MP3",
    "验收·AAC-LC",
    "验收·AAC+",
    "验收·Ogg Vorbis",
    "验收·Opus",
    "验收·FLAC",
    "验收·HLS-AAC-LC",
    "验收·HLS-HE-AAC",
    "验收·包装-M3U-PLS",
]
EXPECTED_GROUP_COUNTS = {
    "验收·MP3": 3,
    "验收·AAC-LC": 2,
    "验收·AAC+": 2,
    "验收·Ogg Vorbis": 3,
    "验收·Opus": 2,
    "验收·FLAC": 2,
    "验收·HLS-AAC-LC": 4,
    "验收·HLS-HE-AAC": 3,
    "验收·包装-M3U-PLS": 2,
}
# Device-probe codec reported for each group (probe.codec).
EXPECTED_GROUP_CODECS = {
    "验收·MP3": "mp3",
    "验收·AAC-LC": "aac",
    "验收·AAC+": "aac",
    "验收·Ogg Vorbis": "vorbis",
    "验收·Opus": "opus",
    "验收·FLAC": "flac",
    "验收·HLS-AAC-LC": "aac",
    "验收·HLS-HE-AAC": "aac",
    "验收·包装-M3U-PLS": "mp3",
}
# Chinese/CJK names that prove the corpus preserves non-ASCII labels through the parser.
EXPECTED_CJK_NAMES = (
    "REPLAY NEWS 中文 · MP3",
    "AsiaFM HD 音樂臺 · AAC+ (HE-AAC)",
    "Laza Rádió · Ogg Vorbis",
    "CNR-1 中国之声 · HLS / AAC-LC",
    "CNR-3 音乐之声 · HLS / AAC-LC",
    "河南新闻广播 · HLS / HE-AACv2",
    "香港电台第一台 · M3U → MP3",
)

# Playlist fixtures that are actually copied into tests/fixtures/radio.
EXPECTED_FIXTURE_FILES = {
    "radio-browser-m3u-limit3.m3u",
    "radio-browser-pls-limit3.pls",
    "radio-browser-xspf-limit3.xspf",
    "radio-browser-json-limit3.json",
    "alondrilich-hk.m3u",
    "alondrilich-cn.m3u",
    "alondrilich-hk-radio_pls.txt",
    "plain-text-radio-browser-limit3.txt",
}
# capture-metadata documents these two reference-only sources but they must not be copied.
REFERENCE_ONLY_FILES = {"raadio7.asx", "hi5-rpyradio-stations.txt"}
AUDIO_SUFFIXES = {".mp3", ".aac", ".ogg", ".opus", ".flac", ".m4a", ".wav", ".weba", ".ts", ".m3u8"}


def _m3u_text():
    return M3U_PATH.read_text(encoding="utf-8")


def _acceptance_json():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def _channels(h):
    """Run the real app data parser (data.lua parsePlaylist) over radio-acceptance.m3u."""
    return lua_to_py(_data_parser(h, "parsePlaylist")(_m3u_text()))


def _comment_ids():
    """IDs from the corpus's '# <fmt> | <id> | source: ...' comments, in order."""
    return re.findall(r"^# [^|\r\n]+ \| ([a-z0-9][a-z0-9-]*) \|", _m3u_text(), re.M)


class TestRadioAcceptanceM3U(AuditTestCase):
    def test_parses_to_23_channels_9_groups_with_expected_counts_and_allowed_urls(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        channels = _channels(h)
        self.assertIsInstance(channels, list)
        self.assertEqual(len(channels), 23, "radio-acceptance.m3u must parse to exactly 23 channels")

        names = [c.get("name", "") for c in channels]
        groups = [c.get("group", "") for c in channels]
        urls = [c.get("url", "") for c in channels]
        self.assertTrue(all(names), "every parsed channel must have a name")
        self.assertTrue(all(groups), "every parsed channel must have a group")
        self.assertEqual(len(set(names)), 23, "channel names should be unique")
        self.assertEqual(len(set(urls)), 23, "channel URLs must be unique")
        self.assertEqual(len(urls), 23, "parser must not drop entries")

        self.assertEqual(len(set(groups)), 9, "exactly 9 groups expected")
        self.assertEqual(Counter(groups), Counter(EXPECTED_GROUP_COUNTS))
        self.assertEqual(list(dict.fromkeys(groups)), EXPECTED_GROUPS,
                         "groups must appear in the curated order")
        for name in EXPECTED_CJK_NAMES:
            self.assertIn(name, names, "Chinese name lost or changed: %r" % (name,))
        self.assertTrue(all(" · " in n for n in names), "names carry the ' · <fmt>' suffix")

        # The parser is the real app parser: every URL must pass its allowlist and be http(s).
        allowed = _data_parser(h, "isAllowedURL")
        for url in urls:
            self.assertTrue(url.startswith(("http://", "https://")), url)
            self.assertTrue(allowed(url), "isAllowedURL rejected acceptance URL %r" % (url,))

        # Independent count of the source lines proves nothing was silently dropped.
        text = _m3u_text()
        extinf = [ln for ln in text.splitlines() if ln.startswith("#EXTINF")]
        url_lines = [ln.strip() for ln in text.splitlines()
                     if ln.strip().startswith(("http://", "https://"))]
        self.assertEqual(len(extinf), 23)
        self.assertEqual(len(url_lines), 23)
        self.assertEqual(urls, url_lines)

        # SomaFM's legacy ICE endpoints reject the app's default Mozilla/5.0 UA;
        # the corpus carries an explicit per-entry UA override for those two.
        ua = {c.get("name"): c.get("ua", "") for c in channels if c.get("ua")}
        self.assertEqual(set(ua), {"SomaFM Groove Salad · MP3", "SomaFM Groove Salad PLS · PLS → MP3"})
        self.assertTrue(all(v == "TernTV/1.0" for v in ua.values()))

        # Radio source naming convention (the radio-mode tests cover the state wiring).
        is_radio = h.eval("require('util').is_radio_source")
        self.assertTrue(bool(is_radio(M3U_PATH.name)), "radio-acceptance.m3u must be a radio source name")
        self.assertFalse(bool(is_radio("main.m3u")), "normal m3u names must not become radio sources")


class TestRadioAcceptanceJSON(AuditTestCase):
    def test_schema_entries_groups_and_device_probes(self):
        doc = _acceptance_json()
        self.assertEqual(doc.get("schema"), 1)
        self.assertEqual(doc.get("list_file"), M3U_PATH.name)
        self.assertEqual(doc.get("expected_groups"), EXPECTED_GROUPS)
        entries = doc.get("entries")
        self.assertIsInstance(entries, list)
        self.assertEqual(len(entries), 23)
        self.assertEqual(doc.get("device"), "NGP45HT handheld")
        self.assertIn("Device probe", str(doc.get("probe_method", "")))
        self.assertIn("every listed URL", str(doc.get("probe_method", "")))

        ids = [e.get("id") for e in entries]
        urls = [e.get("url") for e in entries]
        self.assertEqual(len(set(ids)), 23, "entry IDs must be unique")
        self.assertEqual(len(set(urls)), 23, "entry URLs must be unique")
        for e in entries:
            self.assertRegex(e["id"], r"^[a-z0-9][a-z0-9-]*$")
            self.assertTrue(str(e.get("name", "")).strip())
            self.assertTrue(str(e.get("fmt", "")).strip())
            self.assertIn(e["group"], EXPECTED_GROUPS)
            self.assertTrue(e["url"].startswith(("http://", "https://")))
            self.assertTrue(str(e.get("src", "")).strip())
            # No per-entry PASS flag exists in this schema; the device probe (codec info)
            # is the evidence for each curated entry.  If a status field is ever added it
            # must say PASS.
            if "status" in e:
                self.assertIn("PASS", str(e["status"]).upper())
            probe = e.get("probe")
            self.assertIsInstance(probe, dict, "entry %s has no device probe" % e["id"])
            for key in ("format", "codec", "profile", "rate", "ch", "br"):
                self.assertIn(key, probe, "entry %s probe lacks %s" % (e["id"], key))
            self.assertTrue(str(probe["codec"]).strip(), "entry %s probe has no codec" % e["id"])
            self.assertEqual(probe["codec"], EXPECTED_GROUP_CODECS[e["group"]],
                             "unexpected probe codec for %s" % e["id"])
            self.assertTrue(str(probe["format"]).strip())
            self.assertTrue(str(probe["rate"]).isdigit(), "bad probe rate for %s" % e["id"])
            self.assertIn(int(probe["ch"]), (1, 2))

        self.assertEqual(Counter(e["group"] for e in entries), Counter(EXPECTED_GROUP_COUNTS))
        self.assertEqual(list(dict.fromkeys(e["group"] for e in entries)), EXPECTED_GROUPS)

    def test_json_ids_names_urls_groups_match_m3u_in_order(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        channels = _channels(h)
        entries = _acceptance_json()["entries"]
        comment_ids = _comment_ids()
        self.assertEqual(len(comment_ids), 23)
        self.assertEqual(comment_ids, [e["id"] for e in entries],
                         "JSON ids must match the corpus comment ids in order")
        self.assertEqual(len(channels), len(entries))
        for i, (channel, entry) in enumerate(zip(channels, entries)):
            with self.subTest(index=i, id=entry["id"]):
                self.assertEqual(channel["url"], entry["url"])
                self.assertEqual(channel["group"], entry["group"])
                self.assertEqual(channel["name"], entry["name"] + " · " + entry["fmt"],
                                 "M3U name should be JSON name + ' · ' + fmt")
        self.assertEqual([c["url"] for c in channels], [e["url"] for e in entries])

    def test_excluded_qingting_entries_and_backups(self):
        doc = _acceptance_json()
        entries = doc["entries"]
        entry_ids = {e["id"] for e in entries}
        excluded = {e["id"]: e for e in doc.get("excluded", [])}
        for eid in ("cnr1-mp3", "gdmusic-mp3"):
            self.assertIn(eid, excluded, "qingting failure %s must be documented as excluded" % eid)
            e = excluded[eid]
            self.assertIn("qingting", e["name"].lower())
            self.assertIn("qtfm.cn", e["url"])
            reason = str(e.get("reason", "")).lower()
            self.assertTrue(reason)
            self.assertIn("tls", reason, "exclusion reason should mention the TLS failure")
            self.assertTrue("timeout" in reason or "stall" in reason)
            self.assertNotIn(eid, entry_ids)
        # No excluded qingting URL may remain in the curated 23.
        self.assertFalse([e for e in entries if "qtfm.cn" in e["url"]])
        # Every excluded row carries a reason.
        for e in doc.get("excluded", []):
            self.assertTrue(str(e.get("reason", "")).strip(), e.get("id"))

        backups = doc.get("backups", [])
        self.assertEqual(len(backups), 8, "8 PASS backups expected")
        self.assertEqual(len({b["id"] for b in backups}), 8)
        for b in backups:
            self.assertTrue(str(b.get("id", "")).strip())
            self.assertTrue(str(b.get("name", "")).strip())
            self.assertTrue(b.get("url", "").startswith(("http://", "https://")))
            self.assertTrue(str(b.get("probe", "")).strip(), "backup %s lacks probe info" % b.get("id"))
            self.assertIn("PASS", str(b.get("status", "")).upper())
            self.assertNotIn(b["id"], entry_ids)
            self.assertNotIn(b["id"], excluded)

    def test_no_stream_audio_is_copied_into_repo(self):
        # Radio acceptance is link-only: no audio payload exists beside the corpus/fixtures.
        fixtures = list(FIXTURE_DIR.rglob("*"))
        self.assertFalse([p.name for p in fixtures if p.is_file() and p.suffix.lower() in AUDIO_SUFFIXES])
        root_radio = [p.name for p in PROJECT.iterdir()
                      if p.is_file() and p.name.lower().startswith("radio")
                      and p.suffix.lower() in AUDIO_SUFFIXES]
        self.assertEqual(root_radio, [])
        # Also assert the manifest's fixture references are playlist/text only.
        doc = _acceptance_json()
        for f in doc["playlist_formats"]["fixtures"]:
            self.assertNotIn(str(f.get("file", "")).rsplit(".", 1)[-1].lower(), {"mp3", "aac", "ogg", "opus", "flac"})


class TestRadioAcceptanceFixtures(unittest.TestCase):
    def test_fixture_files_exist_and_capture_metadata_hashes_match(self):
        self.assertTrue(FIXTURE_DIR.is_dir())
        self.assertTrue((FIXTURE_DIR / "README.md").is_file())
        readme_text = (FIXTURE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("capture-metadata.json", readme_text)

        meta_path = FIXTURE_DIR / "capture-metadata.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        entries = meta["entries"]
        self.assertIsInstance(entries, list)
        self.assertTrue(entries)

        present = {p.name for p in FIXTURE_DIR.iterdir() if p.is_file()}
        self.assertTrue(EXPECTED_FIXTURE_FILES <= present)
        self.assertEqual(present, EXPECTED_FIXTURE_FILES | {"README.md", "capture-metadata.json"})
        self.assertIn(hashlib.sha256(meta_path.read_bytes()).hexdigest(), readme_text,
                      "README must record capture-metadata.json's hash")

        listed = {e["file"] for e in entries}
        self.assertEqual(listed - present, REFERENCE_ONLY_FILES,
                         "only the two documented reference-only files may be absent")
        missing = [e["file"] for e in entries if not (FIXTURE_DIR / e["file"]).is_file()]
        self.assertEqual(set(missing), REFERENCE_ONLY_FILES)

        checked = 0
        for e in entries:
            name = e["file"]
            path = FIXTURE_DIR / name
            if name in REFERENCE_ONLY_FILES:
                self.assertFalse(path.exists(), "reference-only file must not be copied: " + name)
                continue
            self.assertTrue(path.is_file(), "fixture missing: " + name)
            data = path.read_bytes()
            self.assertEqual(len(data), e["bytes"], "byte count mismatch for " + name)
            self.assertEqual(hashlib.sha256(data).hexdigest(), e["sha256"], "sha256 mismatch for " + name)
            self.assertIn(e["sha256"], readme_text, "README lacks the hash for " + name)
            checked += 1
        self.assertEqual(checked, 8, "8 captured playlist fixtures should be hash-checked")

    def test_no_raadio7_asx_hi5_gao_or_other_reference_files_were_copied(self):
        files = [p for p in FIXTURE_DIR.rglob("*") if p.is_file()]
        names = [p.name.lower() for p in files]
        for needle in ("raadio7", "hi5", "rpyradio", "gaotianliuyun", "gao-radio", "gao_radio"):
            self.assertFalse([n for n in names if needle in n],
                             "reference-only material must not be copied: %s" % needle)
        self.assertEqual([p.name for p in files if p.suffix.lower() == ".asx"], [])
        # The real README's "Not copied" section documents these omissions.
        readme = (FIXTURE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("Not copied", readme)
        for needle in ("raadio7.asx", "hi5/RPyRadio", "gaotianliuyun/gao"):
            self.assertIn(needle, readme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
