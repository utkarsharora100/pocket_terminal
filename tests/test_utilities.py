import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
import weather,news,lm_discovery,common

class UtilityTests(unittest.TestCase):
    def test_weather_places_and_forecast(self):
        result={"results":[{"name":"Durg","admin1":"Chhattisgarh","country":"India","latitude":21.19,"longitude":81.29}]}
        with patch.object(weather,"fetch",return_value=result):
            self.assertEqual(weather.places("Durg"),"21.19,81.29\tDurg, Chhattisgarh, India")
        forecast={"current":{"temperature_2m":23,"relative_humidity_2m":60,"wind_speed_10m":8,"weather_code":2,"time":"2026-12-22T11:00"},
                  "daily":{"temperature_2m_min":[18,17],"temperature_2m_max":[25,24],"precipitation_probability_max":[10,20]}}
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)),patch.object(weather,"fetch",return_value=forecast):
            self.assertIn("23 C  Partly cloudy",weather.forecast("21.19,81.29\tDurg"))
            self.assertIn("Tomorrow: 17-24 C",weather.forecast(""))
            self.assertEqual(common.read_json("weather-location.json",{})["value"],"21.19,81.29\tDurg")
            with self.assertRaises(ValueError):weather.forecast("99,81\tInvalid")
    def test_news_links_and_xml_safety(self):
        xml=b"<rss><channel><item><title>Example headline</title><link>https://www.bbc.com/news/a</link></item><item><title>Bad</title><link>https://evil.example/</link></item></channel></rss>"
        with patch.object(news,"request",return_value=(xml,"","")):
            self.assertEqual(news.headlines("tech"),"https://www.bbc.com/news/a\tExample headline")
        with patch.object(news,"request",return_value=(b'<!DOCTYPE rss><rss/>',"","")):
            with self.assertRaises(ValueError):news.headlines("world")
    def test_lan_scope(self):
        route=json.dumps([{"dev":"wlan0"}])
        address=json.dumps([{"addr_info":[{"family":"inet","scope":"global","local":"192.168.1.2","prefixlen":16}]}])
        with patch.object(lm_discovery.subprocess,"check_output",side_effect=[route,address]):
            hosts=lm_discovery.addresses()
        self.assertEqual(len(hosts),253)
        self.assertNotIn("192.168.1.2",hosts)
        self.assertTrue(all(x.startswith("192.168.1.") for x in hosts))
