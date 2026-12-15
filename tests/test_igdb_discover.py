import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from igdb_discover import IGDB


class Reply(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *_): pass


class DiscoverTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.env = patch.dict(os.environ, {'NEBULAH_IGDB_CLIENT_ID': 'public-id',
                                            'NEBULAH_IGDB_CLIENT_SECRET': 'private-secret'})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = IGDB(self.open)

    def open(self, req, timeout):
        self.assertEqual(timeout, 10)
        body = req.data.decode('utf-8')
        self.calls.append((req.full_url, body))
        if 'oauth2/token' in req.full_url:
            return Reply(json.dumps({'access_token': 'bearer-token', 'expires_in': 3600}).encode())
        if req.full_url.endswith('/genres'):
            return Reply(b'[{"id": 5, "name": "Shooter"}]')
        if req.full_url.endswith('/themes'):
            return Reply(b'[{"id": 17, "name": "War"}]')
        if req.full_url.endswith('/game_modes'):
            return Reply(b'[{"id": 2, "name": "Multiplayer"}]')
        if req.full_url.endswith('/age_rating_categories'):
            return Reply(b'[{"id": 44, "rating": "M", "organization": {"name": "ESRB"}}]')
        if req.full_url.endswith('/collections'):
            return Reply(b'[{"id": 81, "name": "Call of Duty"}]')
        if req.full_url.endswith('/companies'):
            return Reply(b'[{"id": 91, "name": "Infinity Ward"}]')
        if 'where id =' in body:
            return Reply(b'[{"id": 7, "name": "COD4", "themes": [{"name": "War"}], "game_modes": [{"name": "Multiplayer"}], "collections": [{"name": "Call of Duty"}], "age_ratings": [{"organization": {"name": "ESRB"}, "rating_category": {"rating": "M"}}], "multiplayer_modes": [{"platform": 12, "onlinecoop": true}, {"platform": 6, "offlinecoop": true}], "involved_companies": [{"developer": true, "company": {"name": "Studio"}}]}]')
        return Reply(b'[{"id": 7, "name": "COD4", "cover": {"image_id": "coabc"}, "genres": [{"name": "Shooter"}]}]')

    def test_browse_filter_and_detail_use_xbox_360_only(self):
        self.assertEqual(self.client.status({}), {'configured': True, 'source': 'IGDB'})
        facets=self.client.filters({})
        self.assertEqual(facets['genres'][0]['name'], 'Shooter')
        self.assertEqual(facets['game_modes'][0]['name'], 'Multiplayer')
        self.assertEqual(facets['age_rating_categories'][0]['name'], 'ESRB M')
        self.assertEqual(self.client.suggest({'kind':'series','query':'Call of Duty'})['items'][0]['id'],81)
        self.assertEqual(self.client.suggest({'kind':'developer','query':'Infinity'})['items'][0]['id'],91)
        result = self.client.search({'query': 'Call of Duty', 'genre': 5, 'theme': 17, 'mode': 2,
                                     'age': 44, 'series':81, 'developer':91,
                                     'online_coop': True, 'local_coop': True,
                                     'year_from': 2007, 'year_to': 2008, 'rating': 70, 'offset': 0})
        self.assertEqual(result['items'][0]['cover_id'], 'coabc')
        detail = self.client.detail({'id': 7})
        self.assertEqual(detail['developers'], ['Studio'])
        self.assertEqual(detail['game_modes'], ['Multiplayer'])
        self.assertEqual(detail['series'], ['Call of Duty'])
        self.assertEqual(detail['age_ratings'], ['ESRB M'])
        self.assertEqual(detail['coop'], {'online': True, 'local': False})
        self.assertTrue(any('platforms = (12) & game_type = (0,8,9,10,11) & genres = (5) & themes = (17) & game_modes = (2)' in body for _, body in self.calls))
        self.assertTrue(any('first_release_date >=' in body and 'total_rating >= 70' in body for _, body in self.calls))
        self.assertTrue(any('age_ratings.rating_category = (44)' in body and 'multiplayer_modes.onlinecoop = true' in body
                            and 'multiplayer_modes.offlinecoop = true' in body for _, body in self.calls))
        self.assertTrue(any('collections = (81)' in body and 'involved_companies.company = (91)' in body
                            and 'involved_companies.developer = true' in body for _, body in self.calls))
        self.assertTrue(any('games.platforms = (12)' in body and 'name ~ *"Call of Duty"*' in body for _, body in self.calls))
        self.assertTrue(any('id = 7 & platforms = (12)' in body for _, body in self.calls))
        self.assertEqual(sum('oauth2/token' in url for url, _ in self.calls), 1)
        self.assertNotIn('private-secret', str(result) + str(detail))

    def test_rejects_query_injection_and_unsupported_filters(self):
        base={'query':'COD4','genre':0,'theme':0,'mode':0,'age':0,'series':0,'developer':0,
              'online_coop':False,'local_coop':False,
              'year_from':0,'year_to':0,'rating':0,'offset':0}
        for data in ({**base, 'query': 'COD4"; fields *;'},
                     {**base, 'genre': -1}, {**base, 'age': -1}, {**base, 'series': -1},
                     {**base, 'online_coop': 1}, {**base, 'offset': 501},
                     {**base, 'year_from': 2010, 'year_to': 2007}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.client.search(data)
        self.assertEqual(self.calls, [])
        for data in ({'kind':'series','query':'a"; fields *'}, {'kind':'unknown','query':'COD4'},
                     {'kind':'developer','query':'x'}):
            with self.assertRaises(ValueError):self.client.suggest(data)
        self.assertEqual(self.calls, [])

    def test_missing_credentials_disables_network_request(self):
        with patch.dict(os.environ, {'NEBULAH_IGDB_CLIENT_ID': '', 'NEBULAH_IGDB_CLIENT_SECRET': ''}):
            self.assertFalse(self.client.status({})['configured'])
            with self.assertRaisesRegex(ValueError, 'Set NEBULAH'):
                self.client.search({'query': 'COD4', 'genre': 0, 'theme': 0, 'mode': 0, 'age': 0,
                                    'series':0,'developer':0,
                                    'online_coop': False, 'local_coop': False,
                                    'year_from': 0, 'year_to': 0, 'rating': 0, 'offset': 0})
        self.assertEqual(self.calls, [])

