import hashlib
import unittest

from server import bdecode, parse_torrent


def bencode(value):
    if isinstance(value, int):
        return b"i" + str(value).encode("ascii") + b"e"
    if isinstance(value, bytes):
        return str(len(value)).encode("ascii") + b":" + value
    if isinstance(value, list):
        return b"l" + b"".join(bencode(item) for item in value) + b"e"
    if isinstance(value, dict):
        parts = []
        for key in sorted(value):
            parts.extend((bencode(key), bencode(value[key])))
        return b"d" + b"".join(parts) + b"e"
    raise TypeError(type(value))


class TorrentParserTests(unittest.TestCase):
    def test_bdecode_rejects_trailing_bytes(self):
        with self.assertRaises(ValueError):
            bdecode(b"i12eextra")

    def test_single_file_metadata(self):
        info = {
            b"name": b"movie.mkv",
            b"length": 123456,
            b"piece length": 16384,
            b"pieces": b"x" * 20,
        }
        raw = bencode({b"announce": b"https://tracker.example/announce", b"info": info})
        parsed = parse_torrent(raw)
        self.assertEqual(parsed["name"], "movie.mkv")
        self.assertFalse(parsed["is_multi"])
        self.assertEqual(parsed["total_size"], 123456)
        self.assertEqual(parsed["files"][0]["index"], 1)
        self.assertTrue(parsed["files"][0]["is_video"])
        self.assertEqual(parsed["info_hash"], hashlib.sha1(bencode(info)).hexdigest())

    def test_multi_file_metadata_preserves_indexes(self):
        info = {
            b"name": b"Film Collection",
            b"piece length": 16384,
            b"pieces": b"x" * 40,
            b"files": [
                {b"length": 1200, b"path": [b"Film 1.mkv"]},
                {b"length": 300, b"path": [b"Subtitles", b"vi.srt"]},
                {b"length": 900, b"path": [b"Film 2.mp4"]},
            ],
        }
        parsed = parse_torrent(bencode({b"info": info}))
        self.assertTrue(parsed["is_multi"])
        self.assertEqual([f["index"] for f in parsed["files"]], [1, 2, 3])
        self.assertEqual(parsed["video_count"], 2)
        self.assertEqual(parsed["files"][2]["path"], "Film Collection/Film 2.mp4")

    def test_rejects_path_traversal(self):
        info = {
            b"name": b"Bad Torrent",
            b"piece length": 16384,
            b"pieces": b"x" * 20,
            b"files": [{b"length": 1, b"path": [b"..", b"outside.exe"]}],
        }
        with self.assertRaises(ValueError):
            parse_torrent(bencode({b"info": info}))

    def test_rejects_non_torrent_data(self):
        with self.assertRaises(ValueError):
            parse_torrent(b"not a torrent")

    def test_rejects_oversized_metadata(self):
        with self.assertRaises(ValueError):
            bdecode(b"x" * (64 * 1024 * 1024 + 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
