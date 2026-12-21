import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))

class MusicCatalog(unittest.TestCase):
    def setUp(self):
        global common, music_catalog
        import common, music_catalog
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        patcher=patch.object(common,"STATE",pathlib.Path(self.temp.name))
        patcher.start();self.addCleanup(patcher.stop)

    def test_spotify_catalog_and_saved(self):
        response={"tracks":{"items":[{"uri":"spotify:track:abc123","name":"Forest &amp; Rain",
                                      "artists":[{"name":"Artist"}]}]}}
        with patch.object(music_catalog,"token",return_value="test-token"), patch.object(music_catalog,"request",return_value=(json.dumps(response).encode(),"","")) as req:
            row=music_catalog.catalog("search","soloist","forest")
            self.assertEqual(row,"spotify:track:abc123\tForest & Rain\tArtist")
            url=req.call_args.args[0]
            self.assertEqual(parse_qs(urlsplit(url).query)["q"],["forest"])
            self.assertEqual(req.call_args.kwargs["token"],"test-token")
        music_catalog.catalog("save","soloist",row)
        self.assertEqual(music_catalog.catalog("saved","soloist"),row)
        self.assertEqual(music_catalog.catalog("save","soloist",row),"Already saved.")
        music_catalog.catalog("remove","soloist","spotify:track:abc123")
        self.assertEqual(music_catalog.catalog("saved","soloist"),"No tracks found.")

    def test_youtube_search(self):
        music_catalog.catalog("key","youtube","test_key_12345678901234567890")
        response={"items":[{"id":{"videoId":"abcdefghijk"},"snippet":{"title":"Pine song","channelTitle":"Channel"}}]}
        with patch.object(music_catalog,"request",return_value=(json.dumps(response).encode(),"","")) as req:
            row=music_catalog.catalog("search","youtube","pine")
            self.assertEqual(row,"abcdefghijk\tPine song\tChannel")
            params=parse_qs(urlsplit(req.call_args.args[0]).query)
            self.assertEqual(params["videoEmbeddable"],["true"])
            self.assertEqual(params["videoCategoryId"],["10"])
        music_catalog.catalog("save","youtube",row)
        self.assertEqual(music_catalog.catalog("saved","youtube"),row)
        self.assertEqual(music_catalog.catalog("saved","soloist"),"No tracks found.")

    def test_reject_wrong_provider_or_identifier(self):
        with self.assertRaises(ValueError):music_catalog.catalog("search","unknown","music")
        with self.assertRaises(ValueError):music_catalog.catalog("save","youtube","bad\tTitle\tArtist")
